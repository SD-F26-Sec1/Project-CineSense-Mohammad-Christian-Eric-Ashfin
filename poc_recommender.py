
"""CineSense movie recommendation engine with data validation."""

from pathlib import Path
import argparse

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


DATA_FILE = Path(__file__).parent / "data" / "movies_sample.csv"

REQUIRED_COLUMNS = {
    "title", "year", "genres", "keywords",
    "cast", "director", "overview"
}


def load_movies() -> pd.DataFrame:
    """Load and validate the movie catalog."""

    if not DATA_FILE.is_file():
        raise FileNotFoundError(
            "Movie catalog is missing. Restore movies_sample.csv."
        )

    try:
        movies = pd.read_csv(DATA_FILE)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ValueError(
            "Movie catalog is unreadable or empty."
        ) from error

    missing = REQUIRED_COLUMNS - set(movies.columns)

    if missing:
        raise ValueError(
            "Movie catalog is missing required columns: "
            + ", ".join(sorted(missing))
        )

    if movies.empty:
        raise ValueError(
            "Movie catalog contains no movies."
        )

    movies = movies.fillna("")

    text_columns = [
        "genres", "keywords", "cast",
        "director", "overview"
    ]

    for column in text_columns:
        movies[column] = movies[column].astype(str)

    movies["title"] = movies["title"].astype(str).str.strip()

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
    ).str.strip()

    if not movies["title"].any():
        raise ValueError(
            "Movie catalog contains no valid titles."
        )

    if not movies["features"].any():
        raise ValueError(
            "Movie catalog has no usable text features."
        )

    return movies


def recommend(
    title: str,
    limit: int = 5,
    min_year: int = None,
    max_year: int = None
) -> pd.DataFrame:
    """Recommend similar movies with optional year filtering."""

    if not isinstance(title, str) or not title.strip():
        raise ValueError(
            "Please select a movie before requesting recommendations."
        )

    if limit < 1:
        raise ValueError(
            "Recommendation limit must be at least 1."
        )

    if min_year is not None and max_year is not None:
        if min_year > max_year:
            raise ValueError(
                "Minimum year cannot exceed maximum year."
            )

    movies = load_movies()

    title_matches = movies.index[
        movies["title"].str.casefold() == title.strip().casefold()
    ]

    if title_matches.empty:
        raise ValueError(
            f"Movie '{title}' was not found. Choose another movie."
        )

    try:
        vectors = TfidfVectorizer(
            stop_words="english"
        ).fit_transform(movies["features"])
    except ValueError as error:
        raise ValueError(
            "The catalog has no usable text features for recommendations."
        ) from error

    scores = cosine_similarity(
        vectors[title_matches[0]], vectors
    ).flatten()

    years = pd.to_numeric(movies["year"], errors="coerce")

    eligible_indices = []

    for index in range(len(movies)):
        if index == title_matches[0]:
            continue

        if scores[index] <= 0:
            continue

        year = years.iloc[index]

        if min_year is not None or max_year is not None:
            if pd.isna(year):
                continue

        if min_year is not None and year < min_year:
            continue

        if max_year is not None and year > max_year:
            continue

        eligible_indices.append(index)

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
    except (ValueError, FileNotFoundError, OSError) as error:
        parser.error(str(error))

    print(f"\nCineSense recommendations for {args.title}:\n")

    if results.empty:
        print(
            "No matching recommendations found. "
            "Try another movie or reset your year filters."
        )
        return

    for number, movie in results.iterrows():
        print(
            f"{number + 1}. {movie['title']} ({movie['year']}) "
            f"- {movie['genres']} - score {movie['similarity']:.3f}"
        )


if __name__ == "__main__":
    main()
