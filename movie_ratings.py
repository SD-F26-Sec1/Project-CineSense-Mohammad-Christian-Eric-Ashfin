"""TMDB audience scores, kept separate from recommendation similarity."""

from concurrent.futures import ThreadPoolExecutor
import math
import re

import streamlit as st

from watch_providers import AvailabilityError, _request


@st.cache_data(ttl=3600, max_entries=2048, show_spinner=False)
def get_movie_details(movie_id: str, api_key: str = "", access_token: str = ""):
    """Share one exact-ID TMDB lookup between rating and IMDb ID lookups."""
    if not isinstance(movie_id, str) or not re.fullmatch(r"tmdb:[1-9]\d*", movie_id):
        raise AvailabilityError("This movie has no valid TMDB ID for rating lookup.")
    expected_id = int(movie_id.split(":")[1])
    data = _request(f"movie/{expected_id}", api_key, access_token)
    if data.get("id") != expected_id:
        raise AvailabilityError("TMDB returned details for an unexpected movie.")
    return data


@st.cache_data(ttl=3600, max_entries=2048, show_spinner=False)
def get_movie_rating(movie_id: str, api_key: str = "", access_token: str = ""):
    """Return (score out of ten, vote count), or None for an unrated movie."""
    data = get_movie_details(movie_id, api_key, access_token)
    score, count = data.get("vote_average"), data.get("vote_count")
    if type(count) is not int or count < 0:
        raise AvailabilityError("TMDB returned unexpected rating data.")
    if count == 0:
        return None
    if (type(score) not in (int, float) or not math.isfinite(score)
            or not 0 <= score <= 10):
        raise AvailabilityError("TMDB returned unexpected rating data.")
    return float(score), count


def rating_labels(movie_ids, api_key: str = "", access_token: str = "") -> dict:
    """Fetch displayed movies in parallel; a rating failure never hides results."""
    ids = list(dict.fromkeys(movie_ids))
    if not ids:
        return {}
    if not (api_key or access_token):
        return {movie_id: "Unavailable" for movie_id in ids}

    def lookup(movie_id):
        try:
            rating = get_movie_rating(movie_id, api_key, access_token)
        except AvailabilityError:
            return movie_id, "Temporarily unavailable"
        if rating is None:
            return movie_id, "Not rated"
        score, count = rating
        return movie_id, f"{score:.1f}/10 ({count:,} votes)"

    with ThreadPoolExecutor(max_workers=min(5, len(ids))) as pool:
        return dict(pool.map(lookup, ids))
