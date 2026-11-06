
"""Minimal CineSense proof of concept."""

from pathlib import Path
import argparse
from functools import lru_cache

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


DATA_DIR = Path(__file__).parent / "data"
LARGE_CATALOG = DATA_DIR / "movies_tmdb.csv"
SAMPLE_CATALOG = DATA_DIR / "movies_sample.csv"
DATA_FILE = LARGE_CATALOG if LARGE_CATALOG.exists() else SAMPLE_CATALOG


@lru_cache(maxsize=1)
def _catalog_and_vectors():
    """Load the active catalog and build TF-IDF once per process."""
    movies = pd.read_csv(DATA_FILE, dtype=str).fillna("")
    required = {"title", "year", "genres", "keywords", "cast", "director", "overview"}
    missing = required - set(movies.columns)
    if missing:
        raise ValueError(f"Catalog is missing columns: {', '.join(sorted(missing))}")
    if "movie_id" not in movies.columns:
        movies["movie_id"] = [f"sample:{i}" for i in range(len(movies))]
    if movies["movie_id"].eq("").any() or movies["movie_id"].duplicated().any():
        raise ValueError("Catalog contains missing or duplicate movie IDs.")
    if movies["title"].str.strip().eq("").any():
        raise ValueError("Catalog contains a movie without a title.")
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
    vectors = TfidfVectorizer(stop_words="english").fit_transform(movies["features"])
    return movies, vectors


def load_movies() -> pd.DataFrame:
    """Return a copy of the active movie catalog for the app or callers."""
    return _catalog_and_vectors()[0].copy()


def recommend(
    title: str | None = None,
    limit: int = 5,
    min_year: int | None = None,
    max_year: int | None = None,
    movie_id: str | None = None,
) -> pd.DataFrame:
    """Rank similar movies by stable ID or title, with optional year filtering."""

    if min_year is not None and max_year is not None:
        if min_year > max_year:
            raise ValueError("Minimum year cannot exceed maximum year.")

    movies, vectors = _catalog_and_vectors()
    if movie_id is not None:
        matches = movies.index[movies["movie_id"] == movie_id]
    elif title is not None:
        matches = movies.index[movies["title"].str.casefold() == title.casefold()]
    else:
        raise ValueError("Provide a movie title or movie ID.")
    if matches.empty:
        raise ValueError(f"Movie not found: {movie_id or title}")
    if len(matches) > 1:
        raise ValueError(f"More than one movie is titled {title!r}; select its movie ID.")
    selected_index = matches[0]
    scores = cosine_similarity(vectors[selected_index], vectors).flatten()

    years = pd.to_numeric(movies["year"], errors="coerce")

    eligible_indices = []

    for index in range(len(movies)):
        if index == selected_index:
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
