
"""Minimal CineSense proof of concept."""

from pathlib import Path
import argparse

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from functools import lru_cache


DATA_FILE = Path(__file__).parent / "data" / "movies_sample.csv"


def load_movies() -> pd.DataFrame:
    """Load the included demonstration catalog."""
    movies = pd.read_csv(DATA_FILE).fillna("")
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
    return movies

@lru_cache(maxsize=1)
def load_model():
    movies = load_movies()
    vectors = TfidfVectorizer(
        stop_words="english"
    ).fit_transform(movies["features"])
    return movies, vectors

def recommend(
    title: str,
    limit: int = 5,
    min_year: int = None,
    max_year: int = None
) -> pd.DataFrame:
    """Recommend similar movies with optional release-year filtering."""

    if min_year is not None and max_year is not None:
        if min_year > max_year:
            raise ValueError("Minimum year cannot exceed maximum year.")


    movies, vectors = load_model()

    title_matches = movies.index[
        movies["title"].str.casefold() == title.casefold()
    ]

    if title_matches.empty:
        raise ValueError(f"Movie not found: {title}")


    scores = cosine_similarity(
        vectors[title_matches[0]], vectors
    ).flatten()

    # NEW: Filter eligible movies by release year.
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

    # Rank only eligible movies, then select the top five.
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

    if len(results) < 5:
        print(
            f"Only {len(results)} recommendation(s) found "
            f"for {args.title}."
        )

    for number, movie in results.iterrows():
        print(
            f"{number + 1}. {movie['title']} ({movie['year']}) "
            f"- {movie['genres']} - score {movie['similarity']:.3f}"
        )


if __name__ == "__main__":
    main()
