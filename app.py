"""Accessible Streamlit interface for CineSense with clear error recovery.

Addresses the "Provide an accessible interface with clear error recovery"
feature from the product backlog, covering all five acceptance criteria:

AC-1  Readable recovery messages for catalog-level failures.
AC-2  Distinct messages for missing selections, unknown movies, and
      no eligible results, with actionable next steps.
AC-3  Stale results are never shown after a failed new request.
AC-4  All controls are keyboard-accessible via native Streamlit widgets;
      detail expansion uses st.expander (no keyboard traps).
AC-5  Meaningful labels, headings, text-based scores, and a layout that
      remains readable at 200 % zoom.
"""

import streamlit as st
from posters import poster_source

from poc_recommender import (
    DATA_FILE,
    LARGE_CATALOG,
    KAGGLE_CATALOG,
    HOSTED_CATALOG,
    CatalogError,
    CineSenseError,
    MissingSelectionError,
    MovieNotFoundError,
    NoEligibleResultsError,
    available_genres,
    load_movies,
    recommend,
    shared_attributes,
)

# ── Page configuration ────────────────────────────────────────────────
st.set_page_config(page_title="CineSense", page_icon="🎬")

# ── AC-5: Meaningful heading ─────────────────────────────────────────
st.title("🎬 CineSense")
st.markdown(
    "Choose a movie you like, then press **Get Recommendations** "
    "to see five similar films ranked by content similarity."
)

# ── Load catalog with AC-1 error recovery ────────────────────────────
try:
    movies = load_movies()
except CatalogError:
    # AC-1: readable recovery message; no traceback shown to user.
    st.error(
        "**Unable to load the movie catalog.**\n\n"
        "Please make sure the data file is present and correctly formatted, "
        "then reload this page."
    )
    st.stop()

# ── AC-5: labeled input / AC-4: keyboard-accessible selectbox ────────
st.subheader("Select a Movie", anchor="select-movie")

using_kaggle = DATA_FILE in (KAGGLE_CATALOG, HOSTED_CATALOG)
catalog_name = {
    KAGGLE_CATALOG: "Kaggle TMDB",
    HOSTED_CATALOG: "Kaggle TMDB hosted subset",
    LARGE_CATALOG: "TMDB 5000",
}.get(DATA_FILE, "sample catalog")
st.caption(f"Catalog: {len(movies):,} movies ({catalog_name}).")
if using_kaggle:
    st.caption("Source: [TMDB Movies on Kaggle](https://www.kaggle.com/datasets/asaniczka/tmdb-movies-dataset-2023-930k-movies).")
    st.caption("Data by asaniczka / TMDB, available under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/). This product uses the TMDB API but is not endorsed or certified by TMDB.")
    if DATA_FILE == HOSTED_CATALOG:
        st.caption("This hosted subset contains the 25,000 most-voted movies with genres and overviews from the downloaded snapshot; it is not the full Kaggle dataset.")
elif DATA_FILE == LARGE_CATALOG:
    st.caption("Data from [TMDB](https://www.themoviedb.org/).")

feature_description = (
    "genres, keywords, and plot text"
    if using_kaggle
    else "genres, keywords, cast, director, and plot text"
)


def select_movie(selected_id):
    st.session_state["selected_movie_id"] = selected_id
    st.session_state["movie_picker"] = False


def movie_label(movie):
    # Escape catalog text so Markdown punctuation remains part of the title.
    import re
    title = f"{movie['title']} ({movie['year'] or 'year unknown'})"
    title = re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", title)
    source = poster_source(movie["poster_path"])
    if source.startswith("https://"):
        return f"![Poster]({source}) {title}"
    return f"🎬 {title}"


movie_id = st.session_state.get("selected_movie_id")
selected = movies.loc[movies["movie_id"] == movie_id]
if selected.empty:
    movie_id = None
    st.session_state["selected_movie_id"] = None

st.markdown("Movie title")
st.html("""
<style>
.st-key-movie_options button, .st-key-movie_picker > div > button {
    justify-content: flex-start;
}
.st-key-movie_options button p {
    display: flex; align-items: center; gap: 10px; text-align: left;
}
.st-key-movie_options button img {
    height: 32px; max-height: 32px; width: 22px; object-fit: cover;
    border-radius: 3px;
}
</style>
""")
with st.popover(
    movie_label(selected.iloc[0]) if movie_id else "Choose a movie…",
    type="primary" if movie_id else "secondary",
    width="stretch", key="movie_picker", on_change="rerun",
    help="Search and choose a movie. The red highlight marks your selection.",
):
    query = st.text_input(
        "Search movie titles", placeholder="e.g. The Matrix", key="picker_query",
    ).strip()
    matches = movies["title"].str.contains(query, case=False, regex=False)
    options = movies.loc[matches].head(100)
    if options.empty:
        st.info("No matching titles. Try another search.")
    else:
        if matches.sum() > len(options):
            st.caption("Showing the first 100 matches. Type more to narrow your search.")
        with st.container(height=350, border=False, key="movie_options"):
            for _, movie in options.iterrows():
                st.button(
                    movie_label(movie), key=f"pick_{movie['movie_id']}",
                    type="primary" if movie["movie_id"] == movie_id else "secondary",
                    width="stretch", on_click=select_movie, args=(movie["movie_id"],),
                )

# Keep the selected movie's display label available even when a new search
# doesn't include it; searching alone should not replace a deliberate choice.
labels = {} if movie_id is None else {
    movie_id: f"{selected.iloc[0]['title']} ({selected.iloc[0]['year'] or 'year unknown'})"
}

# ── Optional genre and year filters ──────────────────────────────────
with st.expander("🔎 Filter recommendations (optional)", expanded=False):
    selected_genres = st.multiselect(
        "Genres", options=available_genres(), default=[], placeholder="Any genre",
        help="Match any selected genre. Leave empty to include all genres.",
    )
    col_min, col_max = st.columns(2)
    min_year = col_min.number_input(
        "Earliest release year",
        min_value=1888,
        max_value=2100,
        value=None,
        step=1,
        placeholder="e.g. 1990",
        help="Include only movies released in or after this year.",
    )
    max_year = col_max.number_input(
        "Latest release year",
        min_value=1888,
        max_value=2100,
        value=None,
        step=1,
        placeholder="e.g. 2020",
        help="Include only movies released in or before this year.",
    )

# ── Recommendation trigger ────────────────────────────────────────────
get_recs = st.button("Get Recommendations", type="primary")

# ── AC-3: clear any previous results before attempting a new request ──
# We use a flag so that stale results from a prior successful run are
# never displayed alongside or after a new error message.
if get_recs:
    # AC-2: missing selection
    if movie_id is None:
        st.warning(
            "**No movie selected.** "
            "Please choose a movie from the dropdown above, "
            "then press **Get Recommendations** again."
        )
        st.stop()

    # ── Run the recommender ───────────────────────────────────────────
    st.divider()
    st.subheader("Recommendations", anchor="recommendations")

    try:
        results = recommend(
            movie_id=movie_id,
            min_year=int(min_year) if min_year is not None else None,
            max_year=int(max_year) if max_year is not None else None,
            genres=selected_genres or None,
        )
    except MovieNotFoundError as exc:
        # AC-2: unknown movie ID — should be very rare with a selectbox,
        # but can happen if the catalog changes between page loads.
        st.error(
            f"**Movie not found:** {exc.title}\n\n"
            "The catalog may have changed. "
            "Please reload the page and choose another movie."
        )
        st.stop()
    except NoEligibleResultsError as exc:
        # AC-2: no eligible results — actionable hint
        st.info(
            f"**No results found.** {exc}\n\n"
            "You can widen or remove year filters, or change or remove genre filters using the "
            "**Filter recommendations** section above, "
            "or try a different movie."
        )
        st.stop()
    except CineSenseError as exc:
        # AC-1: catch-all for any other CineSense error
        st.error(
            "**Something went wrong while generating recommendations.**\n\n"
            f"{exc}\n\n"
            "Please try again or choose a different movie."
        )
        st.stop()
    except ValueError as exc:
        st.error(
            f"**Invalid filter settings.** {exc}\n\n"
            "Please correct the year range and try again."
        )
        st.stop()

    # ── Display results ───────────────────────────────────────────────
    # AC-5: text-based scores and headings; readable at 200 % zoom.
    result_count = len(results)
    st.markdown(
        f"Showing **{result_count}** recommendation{'s' if result_count != 1 else ''} "
        f"based on **{labels[movie_id]}**:"
    )

    seed = movies[movies["movie_id"] == movie_id].iloc[0]
    field_names = {"genres": "Genres", "keywords": "Keywords",
                      "cast": "Cast", "director": "Director"}
    for rank, (_, movie) in enumerate(results.iterrows(), start=1):
        genres_display = movie["genres"].replace("|", ", ")
        score_pct = f"{movie['similarity'] * 100:.1f}"

        # AC-4: st.expander is keyboard-accessible and has no traps.
        # AC-5: heading uses rank and title; score communicated as text.
        with st.expander(
            f"#{rank} — {movie['title']} ({movie['year']})  ·  "
            f"Similarity: {score_pct} %",
            expanded=(rank <= 3),
        ):
            st.image(poster_source(movie["poster_path"]), width=120,
                     caption=f"Poster for {movie['title']}")
            st.markdown(
                f"**Genres:** {genres_display}  \n"
                f"**Similarity score:** {movie['similarity']:.3f} "
                f"({score_pct} %)"
            )
            st.markdown(f"**Overview:** {movie['overview'] or 'No overview available.'}")
            st.markdown(
                f"**Director:** {movie['director'] or 'Unknown'}  \n"
                f"**Cast:** {movie['cast'].replace('|', ', ') or 'Unknown'}  \n"
            )

            shared = shared_attributes(seed, movie)
            if shared:
                parts = []
                for field, values in shared.items():
                    text = values if isinstance(values, str) else ", ".join(values)
                    parts.append(f"**{field_names[field]} in common:** {text}")
                st.markdown("**Shared attributes with your selected movie:**  \n" + "  \n".join(parts))
            else:
                st.markdown("**Why it matched:** overall content similarity, but no specific genres, keywords, cast, or director in common.")
            st.caption(
                f"Similarity is based on shared {feature_description} — it is not a quality rating or "
                "guarantee of enjoyment."
            )

    # ── Fewer-than-five note ──────────────────────────────────────────
    if result_count < 5:
        st.info(
            f"Only {result_count} recommendation{'s' if result_count != 1 else ''} "
            "met the current criteria. "
            "Try changing or removing genre and year filters or choosing a different movie "
            "to see more results."
        )

# ── Method & dataset information (always visible) ─────────────────────
st.divider()
with st.expander("ℹ️ About CineSense", expanded=False):
    st.markdown(
        "**How it works:**  \n"
        f"CineSense combines each movie's {feature_description} into a text profile, "
        "converts profiles to "
        "[TF-IDF](https://en.wikipedia.org/wiki/Tf%E2%80%93idf) vectors, "
        "and ranks other movies by "
        "[cosine similarity](https://en.wikipedia.org/wiki/Cosine_similarity). "
        "Higher scores mean more overlapping text features — not a "
        "prediction of personal enjoyment.\n\n"
        "**Dataset:**  \n"
        f"Currently using the {catalog_name} with "
        f"**{len(movies):,}** movies. "
        "No API key or personal viewing history "
        "is used.\n\n"
        "**Keyboard navigation:**  \n"
        "All controls — the movie selector, genre and year filters, the "
        "recommendation button, and detail expanders — are reachable "
        "with **Tab** / **Shift + Tab** and operable with **Enter** or "
        "**Space**."
    )
