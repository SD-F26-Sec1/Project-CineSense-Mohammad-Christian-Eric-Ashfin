
"""Accessible Streamlit interface for CineSense with clear error recovery.

AC-1: Readable recovery messages for catalog-level failures.
AC-2: Distinct messages for missing selections, unknown movies,
      and no eligible results, with actionable next steps.
AC-3: Stale results are never shown after a failed new request.
AC-4: Keyboard-accessible controls using native Streamlit widgets.
AC-5: Meaningful labels, headings, text-based scores, and
      a layout that remains readable at 200% zoom.

Movie selection:
- Searchable movie dropdown.
- Movie title and release year displayed.
- Stable movie IDs used for selection.
- Duplicate title/year combinations distinguished by ID.
- No automatic movie selection.
"""

from collections import Counter

import pandas as pd
import streamlit as st

from poc_recommender import (
    DATA_FILE,
    LARGE_CATALOG,
    CatalogError,
    CineSenseError,
    MissingSelectionError,
    MovieNotFoundError,
    NoEligibleResultsError,
    load_movies,
    recommend,
)


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="CineSense",
    page_icon="🎬",
)

st.title("🎬 CineSense")

st.markdown(
    "Choose a movie you like, then press **Get Recommendations** "
    "to see five similar films ranked by content similarity."
)


# ---------------------------------------------------------
# LOAD MOVIE CATALOG
# ---------------------------------------------------------

try:
    movies = load_movies()

except CatalogError:
    st.error(
        "**Unable to load the movie catalog.**\n\n"
        "Please make sure the data file is present and correctly "
        "formatted, then reload this page."
    )
    st.stop()


# ---------------------------------------------------------
# MOVIE SELECTION
# ---------------------------------------------------------

st.subheader(
    "Select a Movie",
    anchor="select-movie",
)

using_tmdb = DATA_FILE == LARGE_CATALOG

catalog_name = (
    "TMDB 5000"
    if using_tmdb
    else "sample catalog"
)

st.caption(
    f"Catalog: {len(movies):,} movies ({catalog_name})."
)

if using_tmdb:
    st.caption(
        "Data from [TMDB](https://www.themoviedb.org/). "
        "This product uses the TMDB API but is not endorsed "
        "or certified by TMDB."
    )


# ---------------------------------------------------------
# BUILD UNIQUE MOVIE LABELS
# ---------------------------------------------------------

# Use movie_id as the unique selection value.
# Movie titles are displayed to the user.

labels = {}

for row in movies.itertuples():

    year = (
        row.year
        if pd.notna(row.year) and str(row.year).strip()
        else "year unknown"
    )

    labels[row.movie_id] = (
        f"{row.title} ({year})"
    )


# Count repeated title/year combinations.
label_counts = Counter(labels.values())


# Distinguish movies with identical titles and years.
for movie_id, label in list(labels.items()):

    if label_counts[label] > 1:

        labels[movie_id] = (
            f"{label} — ID: {movie_id}"
        )


# ---------------------------------------------------------
# SEARCHABLE MOVIE DROPDOWN
# ---------------------------------------------------------

movie_id = st.selectbox(
    "Search for a movie",
    options=list(labels.keys()),
    format_func=lambda selected_id: labels[selected_id],
    index=None,
    placeholder="Start typing a movie title...",
    help=(
        "Search by movie title and release year. "
        "Movies with identical titles and years "
        "are distinguished by their unique IDs."
    ),
    key="selected_movie",
)


# ---------------------------------------------------------
# OPTIONAL YEAR FILTER
# ---------------------------------------------------------

with st.expander(
    "🔎 Filter by release year (optional)",
    expanded=False,
):

    col_min, col_max = st.columns(2)

    min_year = col_min.number_input(
        "Earliest release year",
        min_value=1888,
        max_value=2100,
        value=None,
        step=1,
        placeholder="e.g. 1990",
        help=(
            "Include only movies released "
            "in or after this year."
        ),
    )

    max_year = col_max.number_input(
        "Latest release year",
        min_value=1888,
        max_value=2100,
        value=None,
        step=1,
        placeholder="e.g. 2020",
        help=(
            "Include only movies released "
            "in or before this year."
        ),
    )


# ---------------------------------------------------------
# RECOMMENDATION BUTTON
# ---------------------------------------------------------

get_recs = st.button(
    "Get Recommendations",
    type="primary",
)


# ---------------------------------------------------------
# GENERATE RECOMMENDATIONS
# ---------------------------------------------------------

if get_recs:

    # AC-2: Missing movie selection.
    if movie_id is None:

        st.warning(
            "**No movie selected.** "
            "Please choose a movie from the dropdown above, "
            "then press **Get Recommendations** again."
        )

        st.stop()

    st.divider()

    st.subheader(
        "Recommendations",
        anchor="recommendations",
    )

    try:

        # Select recommendations using the unique movie ID,
        # not the movie title.

        results = recommend(
            movie_id=movie_id,
            min_year=(
                int(min_year)
                if min_year is not None
                else None
            ),
            max_year=(
                int(max_year)
                if max_year is not None
                else None
            ),
        )

    except MovieNotFoundError as exc:

        st.error(
            f"**Movie not found:** {exc.title}\n\n"
            "The catalog may have changed. "
            "Please reload the page and choose another movie."
        )

        st.stop()

    except NoEligibleResultsError as exc:

        st.info(
            f"**No results found.** {exc}\n\n"
            "Try widening or removing your year filters, "
            "or selecting a different movie."
        )

        st.stop()

    except CineSenseError as exc:

        st.error(
            "**Something went wrong while generating "
            "recommendations.**\n\n"
            f"{exc}\n\n"
            "Please try again or choose another movie."
        )

        st.stop()

    except ValueError as exc:

        st.error(
            f"**Invalid filter settings.** {exc}\n\n"
            "Please correct the year range and try again."
        )

        st.stop()


    # -----------------------------------------------------
    # DISPLAY RECOMMENDATIONS
    # -----------------------------------------------------

    result_count = len(results)

    st.markdown(
        f"Showing **{result_count}** "
        f"recommendation{'s' if result_count != 1 else ''} "
        f"based on **{labels[movie_id]}**:"
    )

    for rank, (_, movie) in enumerate(
        results.iterrows(),
        start=1,
    ):

        genres_display = str(
            movie["genres"]
        ).replace("|", ", ")

        score_pct = (
            f"{movie['similarity'] * 100:.1f}"
        )

        with st.expander(
            f"#{rank} — {movie['title']} "
            f"({movie['year']}) · "
            f"Similarity: {score_pct} %",
            expanded=(rank <= 3),
        ):

            st.markdown(
                f"**Genres:** {genres_display}  \n"
                f"**Similarity score:** "
                f"{movie['similarity']:.3f} "
                f"({score_pct} %)"
            )

            st.caption(
                "Similarity is based on shared genres, "
                "keywords, cast, director, and plot text. "
                "It is not a quality rating or guarantee "
                "of enjoyment."
            )


    # -----------------------------------------------------
    # FEWER THAN FIVE RESULTS
    # -----------------------------------------------------

    if result_count < 5:

        st.info(
            f"Only {result_count} "
            f"recommendation{'s' if result_count != 1 else ''} "
            "met the current criteria. "
            "Try removing year filters or choosing "
            "a different movie to see more results."
        )


# ---------------------------------------------------------
# ABOUT CINESENSE
# ---------------------------------------------------------

st.divider()

with st.expander(
    "ℹ️ About CineSense",
    expanded=False,
):

    st.markdown(
        "**How it works:**  \n"
        "CineSense combines each movie's genres, keywords, "
        "cast, director, and plot overview into a text profile. "
        "It converts profiles into TF-IDF vectors and ranks "
        "other movies using cosine similarity.\n\n"

        "**Dataset:**  \n"
        f"Currently using the {catalog_name} with "
        f"**{len(movies)}** movies included in the repository. "
        "No API key, external download, or personal viewing "
        "history is used.\n\n"

        "**Movie selection:**  \n"
        "Movies are identified using unique IDs rather than "
        "titles. Movies sharing identical titles and years "
        "are distinguished in the dropdown.\n\n"

        "**Keyboard navigation:**  \n"
        "All controls — the movie selector, year filters, "
        "recommendation button, and detail expanders — "
        "are accessible using **Tab**, **Shift + Tab**, "
        "**Enter**, and **Space**."
    )
