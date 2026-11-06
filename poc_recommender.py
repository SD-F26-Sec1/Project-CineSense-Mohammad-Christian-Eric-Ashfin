
"""Minimal CineSense proof of concept."""

from pathlib import Path
import argparse
import logging

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

DATA_FILE = Path(__file__).parent / "data" / "movies_sample.csv"

# ---------------------------------------------------------------------------
# Custom exception hierarchy — gives the UI layer enough context to show
# specific, actionable recovery messages (AC-1 and AC-2).
# ---------------------------------------------------------------------------

class CineSenseError(Exception):
    """Base class for all CineSense application errors."""


class CatalogError(CineSenseError):
    """Problems loading or validating the movie catalog."""


class CatalogNotFoundError(CatalogError):
    """The catalog file is missing or unreadable."""


class InvalidSchemaError(CatalogError):
    """Required columns are absent from the catalog file."""


class EmptyCatalogError(CatalogError):
    """The catalog loaded successfully but contains zero usable rows."""


class NoUsableFeaturesError(CatalogError):
    """Every row's combined text-feature column is blank."""


class SelectionError(CineSenseError):
    """Problems with the user's movie selection."""


class MissingSelectionError(SelectionError):
    """No movie title was provided."""


class MovieNotFoundError(SelectionError):
    """The requested title does not match any catalog entry."""

    def __init__(self, title: str) -> None:
        self.title = title
        super().__init__(
            f"No movie matching \u201c{title}\u201d was found in the catalog. "
            "Check the spelling or choose a different title."
        )


class NoEligibleResultsError(CineSenseError):
    """Ranking succeeded but filters eliminated every candidate."""

    def __init__(self, *, has_year_filter: bool = False) -> None:
        self.has_year_filter = has_year_filter
        hint = (
            " Try widening or removing the year filter."
            if has_year_filter
            else " Try choosing a different movie."
        )
        super().__init__(
            "No recommendations match the current criteria." + hint
        )


# ---------------------------------------------------------------------------
# Required columns and helpers
# ---------------------------------------------------------------------------

_REQUIRED_COLUMNS = {"title", "year", "genres", "keywords", "cast",
                     "director", "overview"}


def _validate_catalog(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Validate schema, drop unusable rows, and check for content.

    Raises
    ------
    InvalidSchemaError
        If any required column is missing.
    EmptyCatalogError
        If no rows remain after dropping those without a title.
    """
    missing = _REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise InvalidSchemaError(
            f"The catalog at {source} is missing required columns: "
            f"{', '.join(sorted(missing))}. "
            "Expected columns: "
            f"{', '.join(sorted(_REQUIRED_COLUMNS))}."
        )
    # Drop rows that have no title — they cannot be selected.
    df = df.dropna(subset=["title"])
    df = df[df["title"].str.strip().astype(bool)]
    if df.empty:
        raise EmptyCatalogError(
            f"The catalog at {source} contains no rows with a usable title."
        )
    return df


def load_movies(path: Path | None = None) -> pd.DataFrame:
    """Load and validate the movie catalog.

    Parameters
    ----------
    path : Path, optional
        Override the default data-file location. Useful for testing.

    Raises
    ------
    CatalogNotFoundError
        If the file does not exist or cannot be read.
    InvalidSchemaError
        If required columns are missing.
    EmptyCatalogError
        If the file has no usable rows.
    NoUsableFeaturesError
        If every combined text-feature string is empty.
    """
    source = path or DATA_FILE

    # --- AC-1: missing or unreadable data ---
    if not source.exists():
        raise CatalogNotFoundError(
            f"Cannot find the movie catalog at {source}. "
            "Make sure the data file is present and the path is correct."
        )

    try:
        movies = pd.read_csv(source)
    except Exception as exc:
        raise CatalogNotFoundError(
            f"Cannot read the movie catalog at {source}: {exc}"
        ) from exc

    movies = movies.fillna("")
    movies = _validate_catalog(movies, str(source))

    # Build the combined text-feature column.
    movies["features"] = (
        movies["genres"].str.replace("|", " ", regex=False)
        + " "
        + movies["keywords"].str.replace("|", " ", regex=False)
        + " "
        + movies["cast"].str.replace("|", " ", regex=False)
        + " "
        + movies["director"]
        + " "
        + movies["overview"]
    )

    # --- AC-1: data with no usable text features ---
    if movies["features"].str.strip().eq("").all():
        raise NoUsableFeaturesError(
            "The catalog loaded but every movie's combined metadata is empty, "
            "so recommendations cannot be computed. Check that the data file "
            "contains genres, keywords, cast, director, or overview values."
        )

    return movies


def recommend(
    title: str,
    limit: int = 5,
    min_year: int = None,
    max_year: int = None
) -> pd.DataFrame:
    """Recommend similar movies with optional release-year filtering.

    Raises
    ------
    MissingSelectionError
        If *title* is empty or ``None``.
    MovieNotFoundError
        If no catalog entry matches *title*.
    NoEligibleResultsError
        If filters remove every candidate.
    CatalogError (subclass)
        If the catalog cannot be loaded or is invalid.
    ValueError
        If *min_year* exceeds *max_year*.
    """

    # --- AC-2: missing selection ---
    if not title or not title.strip():
        raise MissingSelectionError(
            "No movie was selected. Please choose a movie from the catalog."
        )

    if min_year is not None and max_year is not None:
        if min_year > max_year:
            raise ValueError("Minimum year cannot exceed maximum year.")

    movies = load_movies()

    # --- AC-2: unknown movie ID / title ---
    title_matches = movies.index[
        movies["title"].str.casefold() == title.casefold()
    ]

    if title_matches.empty:
        raise MovieNotFoundError(title)

    vectors = TfidfVectorizer(
        stop_words="english"
    ).fit_transform(movies["features"])

    scores = cosine_similarity(
        vectors[title_matches[0]], vectors
    ).flatten()

    # Filter eligible movies by release year.
    years = pd.to_numeric(movies["year"], errors="coerce")

    has_year_filter = min_year is not None or max_year is not None
    eligible_indices = []

    for index in range(len(movies)):
        if index == title_matches[0]:
            continue

        if scores[index] <= 0:
            continue

        year = years.iloc[index]

        if has_year_filter:
            if pd.isna(year):
                continue

        if min_year is not None and year < min_year:
            continue

        if max_year is not None and year > max_year:
            continue

        eligible_indices.append(index)

    # --- AC-2: no eligible results ---
    if not eligible_indices:
        raise NoEligibleResultsError(has_year_filter=has_year_filter)

    # Rank only eligible movies, then select the top results.
    best_indices = sorted(
        eligible_indices,
        key=lambda index: (-scores[index], index)
    )[:limit]

    results = movies.loc[
        best_indices, ["title", "year", "genres"]
    ].copy()

    results["similarity"] = scores[best_indices].round(3)

    return results.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CineSense movie recommendations"
    )

    parser.add_argument(
        "title",
        nargs="?",
        default="The Matrix"
    )

    parser.add_argument("--min-year", type=int)
    parser.add_argument("--max-year", type=int)

    args = parser.parse_args()

    try:
        results = recommend(
            args.title,
            min_year=args.min_year,
            max_year=args.max_year
        )
    except CineSenseError as error:
        # AC-1 / AC-2: readable message, no traceback.
        parser.error(str(error))
    except ValueError as error:
        parser.error(str(error))

    print(f"\nCineSense recommendations for {args.title}:\n")

    if results.empty:
        print("No matching recommendations found.")
        return

    for number, movie in results.iterrows():
        print(
            f"{number + 1}. {movie['title']} ({movie['year']}) "
            f"- {movie['genres']} - score {movie['similarity']:.3f}"
        )


if __name__ == "__main__":
    main()
