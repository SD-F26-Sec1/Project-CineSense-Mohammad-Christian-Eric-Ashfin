"""Live title suggestions with poster thumbnails and stable movie IDs."""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from movie_search import find_movie_matches
from posters import poster_source, is_reviewed_poster_url

_component = components.declare_component(
    "movie_picker", path=str(Path(__file__).parent / "movie_picker_frontend")
)


def picker_options(query, movies, show_posters=True, reviewed_only=False):
    """Keep the existing literal title search and enrich only its first 30 matches."""
    matches = find_movie_matches(query, movies)
    if not matches:
        return []
    rows = movies.loc[movies["movie_id"].isin([mid for _, mid in matches])]
    posters = dict(zip(rows["movie_id"], rows.get("poster_path", [""] * len(rows))))
    return [
        {"label": label, "id": mid,
         "poster": source if show_posters and (source := poster_source(posters[mid], reviewed_only=reviewed_only)).startswith("https://") else ""}
        for label, mid in matches
    ]


def movie_picker(movies, show_posters=True, reviewed_only=False):
    """Render a searchable dropdown; changing the query clears the old selection."""
    state = st.session_state.setdefault(
        "poster_picker_state", {"query": "", "selected": None, "event": None}
    )
    if state["selected"] and (not show_posters or
            (reviewed_only and not is_reviewed_poster_url(state["selected"].get("poster")))):
        state["selected"] = {**state["selected"], "poster": ""}
    options = picker_options(state["query"], movies, show_posters=show_posters, reviewed_only=reviewed_only)
    event = _component(
        query=state["query"], selected=state["selected"], options=options,
        key="poster_movie_picker", default=None,
    )
    if isinstance(event, dict) and event != state["event"]:
        state["event"] = event
        if event.get("type") == "search" and isinstance(event.get("query"), str):
            state["query"] = event["query"]
            state["selected"] = None
            st.rerun()
        if event.get("type") == "select" and event.get("query") == state["query"]:
            chosen = next((item for item in options if item["id"] == event.get("id")), None)
            if chosen:
                state["selected"] = chosen
                st.rerun()
    return state["selected"]["id"] if state["selected"] else None
