"""IMDb ratings supplied by OMDb, matched with exact IMDb IDs from TMDB."""

from concurrent.futures import ThreadPoolExecutor
import json
import math
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import streamlit as st

from movie_ratings import get_movie_details
from watch_providers import AvailabilityError


class IMDbRatingError(ValueError):
    """An optional rating lookup failed without exposing its credentials."""


@st.cache_data(ttl=86400, max_entries=4096, show_spinner=False)
def get_imdb_rating(imdb_id: str, omdb_api_key: str):
    """Cache successful exact-ID OMDb lookups for one day."""
    if not isinstance(imdb_id, str) or not re.fullmatch(r"tt\d{7,10}", imdb_id):
        raise IMDbRatingError("No valid IMDb ID is available.")
    if not omdb_api_key:
        raise IMDbRatingError("OMDb has not been configured.")
    url = "https://www.omdbapi.com/?" + urlencode(
        {"apikey": omdb_api_key, "i": imdb_id, "type": "movie"})
    try:
        with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=6) as response:
            data = json.load(response)
    except (HTTPError, URLError, OSError, TimeoutError, ValueError, UnicodeError):
        raise IMDbRatingError("IMDb rating is temporarily unavailable.") from None
    if not isinstance(data, dict):
        raise IMDbRatingError("OMDb returned unexpected rating data.")
    if data.get("Response") == "False":
        if data.get("Error") == "Movie not found!":
            return None
        raise IMDbRatingError("OMDb is unavailable or its daily request limit was reached.")
    if data.get("Response") != "True" or data.get("imdbID") != imdb_id or data.get("Type") != "movie":
        raise IMDbRatingError("OMDb returned an unexpected movie.")
    raw_score, raw_votes = data.get("imdbRating"), data.get("imdbVotes")
    if raw_score == "N/A" or raw_votes == "N/A":
        return None
    try:
        score = float(raw_score)
        if not isinstance(raw_votes, str) or not re.fullmatch(r"\d+(?:,\d{3})*", raw_votes):
            raise ValueError
        votes = int(raw_votes.replace(",", ""))
        if not math.isfinite(score) or not 0 <= score <= 10:
            raise ValueError
    except (ValueError, TypeError):
        raise IMDbRatingError("OMDb returned unexpected rating data.") from None
    return (score, votes) if votes > 0 else None


def imdb_rating_labels(movie_ids, omdb_api_key="", tmdb_api_key="", access_token=""):
    """Fetch only displayed movies, retaining recommendations on any API failure."""
    ids = list(dict.fromkeys(movie_ids))
    if not ids:
        return {}
    if not omdb_api_key or not (tmdb_api_key or access_token):
        return dict.fromkeys(ids, "Unavailable")

    def lookup(movie_id):
        try:
            imdb_id = get_movie_details(movie_id, tmdb_api_key, access_token).get("imdb_id")
            if not isinstance(imdb_id, str) or not re.fullmatch(r"tt\d{7,10}", imdb_id):
                return movie_id, "Not available"
            rating = get_imdb_rating(imdb_id, omdb_api_key)
        except (AvailabilityError, IMDbRatingError):
            return movie_id, "Temporarily unavailable"
        if rating is None:
            return movie_id, "Not rated / not available"
        score, votes = rating
        return movie_id, f"{score:.1f}/10 ({votes:,} votes)"

    with ThreadPoolExecutor(max_workers=min(5, len(ids))) as pool:
        return dict(pool.map(lookup, ids))
