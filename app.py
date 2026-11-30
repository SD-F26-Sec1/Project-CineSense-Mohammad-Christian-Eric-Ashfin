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

import os
from pathlib import Path

import streamlit as st
from movie_picker import movie_picker
from posters import poster_source
from movie_ratings import rating_labels
from imdb_ratings import imdb_rating_labels
from classroom import classroom_ids

from watch_providers import AvailabilityError, country_offers, get_movie_providers, get_regions

from watchlist import add_movie, remove_movie, to_csv

from poc_recommender import (
    DATA_FILE,
    KAGGLE_CATALOG,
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

@st.cache_data(ttl=3600, show_spinner=False)
def cached_regions(api_key, access_token):
    """Cache the supported country list for one hour."""
    return get_regions(api_key, access_token)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_providers(movie_id, api_key, access_token):
    """Cache provider responses to avoid repeat requests on reruns."""
    return get_movie_providers(movie_id, api_key, access_token)


def show_watch_options(movie_id, country, country_name, api_key, access_token):
    """Show provider names without interrupting movie recommendations."""
    st.markdown(f"**Where to watch in {country_name}**")
    try:
        results = cached_providers(movie_id, api_key, access_token)
        offers, link = country_offers(results, country)
    except AvailabilityError as exc:
        st.info(str(exc))
        return
    if not offers:
        st.caption("No availability listed for this movie in this country.")
    for category, names in offers.items():
        st.write(f"{category} — {', '.join(names)}")
    if link:
        st.link_button("Check viewing options on TMDB", link)
    st.caption("Availability data from JustWatch via TMDB. Listings may change. Confirm with the provider before subscribing.")


st.set_page_config(page_title="CineSense", page_icon="🎬")
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []
if "last_results" not in st.session_state:
    st.session_state.last_results = None

st.title("🎬 CineSense")
st.markdown(
    "Choose a movie you like, then press **Get Recommendations** "
    "to see five similar films ranked by content similarity."
)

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

st.subheader("Select a Movie", anchor="select-movie")

classroom_mode = os.environ.get("CLASSROOM_MODE", "false").strip().lower() not in {"false", "0", "off"}
poster_safety = os.environ.get("POSTER_SAFETY_MODE", "true").strip().lower() not in {"false", "0", "off"}
allowed_ids = classroom_ids() if classroom_mode else None
if classroom_mode:
    movies = movies.loc[movies["movie_id"].isin(allowed_ids)]
    st.info(f"Classroom mode: {len(movies):,} checked G, PG or PG-13 movies. Unverified titles and external posters are hidden.")
    if movies.empty:
        st.warning("The classroom catalog is unavailable. Please contact the app owner.")
        st.stop()
    # Drop old results, selections and watchlist entries before they can render.
    old = st.session_state.last_results
    if old is not None and (old["movie_id"] not in allowed_ids or
            not old["results"]["movie_id"].isin(allowed_ids).all()):
        st.session_state.last_results = None
    picker_state = st.session_state.get("poster_picker_state")
    if picker_state and picker_state.get("selected") and picker_state["selected"].get("id") not in allowed_ids:
        del st.session_state["poster_picker_state"]
    st.session_state.watchlist = [item for item in st.session_state.watchlist if item["movie_id"] in allowed_ids]
elif poster_safety:
    st.caption("Poster safety is on: reviewed posters are shown; other posters use a placeholder. All movies remain available.")

catalog_name = "Kaggle TMDB"
st.caption(f"Catalog: {len(movies):,} movies ({catalog_name}).")
st.caption("Source: [TMDB Movies on Kaggle](https://www.kaggle.com/datasets/asaniczka/tmdb-movies-dataset-2023-930k-movies).")
st.caption("Data by asaniczka / TMDB, available under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/). This product uses the TMDB API but is not endorsed or certified by TMDB.")

movie_id = movie_picker(movies, show_posters=not classroom_mode, reviewed_only=poster_safety)
selected = movies.loc[movies["movie_id"] == movie_id, ["title", "year"]]
labels = {}
if movie_id is not None and not selected.empty:
    selected_movie = selected.iloc[0]
    labels[movie_id] = f"{selected_movie['title']} ({selected_movie['year'] or 'year unknown'})"
else:
    movie_id = None
feature_description = "genres, keywords, and plot text"

with st.expander("Filter recommendations (optional)", expanded=False):
    selected_genres = st.multiselect(
        "Genres", options=sorted({g for value in movies["genres"] for g in value.split("|") if g}), default=[], placeholder="Any genre",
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

api_key = os.environ.get("TMDB_API_KEY", "")
access_token = os.environ.get("TMDB_ACCESS_TOKEN", "")
omdb_api_key = os.environ.get("OMDB_API_KEY", "")
try:
    api_key = st.secrets.get("TMDB_API_KEY", api_key)
    access_token = st.secrets.get("TMDB_ACCESS_TOKEN", access_token)
    omdb_api_key = st.secrets.get("OMDB_API_KEY", omdb_api_key)
except FileNotFoundError:
    pass

watch_enabled = False
country = None
regions = {}
with st.expander("Where to watch settings", expanded=False):
    show_streaming = st.checkbox(
        "Show streaming availability (optional)",
        value=False,
        key="show_streaming_availability",
        help="Enable to choose a country and request streaming options with recommendations.",
    )

    if not show_streaming:
        st.caption("Streaming lookups are off. Check the box above to choose a country.")
    elif not (api_key or access_token):
        st.info("Add a TMDB API credential to enable streaming availability.")
    else:
        try:
            regions = cached_regions(api_key, access_token)
            codes = list(regions)
            if codes:
                country = st.selectbox(
                    "Viewing country",
                    options=codes,
                    index=codes.index("US") if "US" in codes else 0,
                    format_func=regions.get,
                    help="Choose a country to check streaming availability.",
                )
                watch_enabled = country is not None
            else:
                st.info("TMDB returned no viewing countries.")
        except AvailabilityError as exc:
            st.info(str(exc))

get_recs = st.button("Get Recommendations", type="primary")

# We use a flag so that stale results from a prior successful run are
# never displayed alongside or after a new error message.
if get_recs:
    # AC-2: missing selection
    st.session_state.last_results = None
    if movie_id is None:
        st.warning(
            "**No movie selected.** "
            "Please click a matching title in the search box above, "
            "then press **Get Recommendations** again."
        )
        st.stop()


    try:
        results = recommend(
            movie_id=movie_id,
            min_year=int(min_year) if min_year is not None else None,
            max_year=int(max_year) if max_year is not None else None,
            genres=selected_genres or None,
            allowed_movie_ids=allowed_ids,
        )
    except MovieNotFoundError as exc:
        # but can happen if the catalog changes between page loads.
        st.error(
            f"**Movie not found:** {exc.title}\n\n"
            "The catalog may have changed. "
            "Please reload the page and choose another movie."
        )
        st.stop()
    except NoEligibleResultsError as exc:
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
    st.session_state.last_results = {
        "results": results,
        "movie_id": movie_id,
        "label": labels[movie_id],
    }

    # AC-5: text-based scores and headings; readable at 200 % zoom.
if st.session_state.last_results is not None:
    saved = st.session_state.last_results
    results, movie_id, selected_label = saved["results"], saved["movie_id"], saved["label"]
    st.divider()
    st.subheader("Recommendations", anchor="recommendations")
    result_count = len(results)
    st.markdown(
        f"Showing **{result_count}** recommendation{'s' if result_count != 1 else ''} "
        f"based on **{selected_label}**:"
    )

    if watch_enabled:
        st.markdown("**Your selected movie**")
        show_watch_options(movie_id, country, regions[country], api_key, access_token)

    seed = movies[movies["movie_id"] == movie_id].iloc[0]
    ratings = rating_labels(results["movie_id"].tolist(), api_key, access_token)
    imdb_ratings = imdb_rating_labels(results["movie_id"].tolist(), omdb_api_key, api_key, access_token)
    if not (api_key or access_token):
        st.caption("TMDB ratings need the TMDB credential in this app's Secrets.")
    if not omdb_api_key:
        st.caption("IMDb ratings need OMDB_API_KEY in this app's Secrets.")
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
            st.image(poster_source("" if classroom_mode else movie["poster_path"], reviewed_only=poster_safety), width=120,
                     caption=f"Poster for {movie['title']}")
            st.markdown(f"**TMDB rating:** {ratings[movie['movie_id']]}")
            st.markdown(f"**IMDb rating (via OMDb):** {imdb_ratings[movie['movie_id']]}")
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

            st.button(
                "➕ Add to watchlist",
                key=f"add_{movie['movie_id']}",
                on_click=add_movie,
                args=(st.session_state.watchlist,
                      movie[["movie_id", "title", "year", "genres"]].to_dict()),
            )

            if watch_enabled:
                show_watch_options(movie["movie_id"], country, regions[country], api_key, access_token)

    if result_count < 5:
        st.info(
            f"Only {result_count} recommendation{'s' if result_count != 1 else ''} "
            "met the current criteria. "
            "Try changing or removing genre and year filters or choosing a different movie "
            "to see more results."
        )

st.divider()
with st.expander("About CineSense", expanded=False):
    st.image(str(Path(__file__).parent / "assets" / "tmdb-logo.svg"), width=120)
    st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")
    st.caption("Streaming availability data provided by JustWatch via TMDB.")
    st.caption("IMDb ratings supplied by OMDb, an independent service not affiliated with IMDb. Cached for one day.")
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
        "Recommendations use local metadata. TMDB audience ratings (out of 10) and vote counts are separate from similarity scores and IMDb ratings. Rating lookups use this app's TMDB credential and are cached for one hour. Optional streaming lookups use TMDB with availability supplied by JustWatch, and are cached for one hour.\n\n"
        "**Keyboard navigation:**  \n"
        "All controls — the movie selector, genre and year filters, the "
        "recommendation button, and detail expanders — are reachable "
        "with **Tab** / **Shift + Tab** and operable with **Enter** or "
        "**Space**."
    )
# Watchlist sidebar
with st.sidebar:
    st.header("📋 My watchlist")
    watchlist = st.session_state.watchlist
    if not watchlist:
        st.caption("Add movies from your recommendations to build a list.")
    for item in watchlist:
        st.markdown(f"**{item['title']}** ({item['year'] or 'year unknown'})")
        item["note"] = st.text_input(
            f"Note for {item['title']}",
            value=item["note"],
            key=f"note_{item['movie_id']}",
            placeholder="Why you want to watch it…",
        )
        st.button(
            "Remove",
            key=f"remove_{item['movie_id']}",
            on_click=remove_movie,
            args=(watchlist, item["movie_id"]),
        )
    st.download_button(
        "⬇️ Download watchlist (CSV)",
        data=to_csv(watchlist),
        file_name="cinesense_watchlist.csv",
        mime="text/csv",
        disabled=not watchlist,
    )
