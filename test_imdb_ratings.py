"""Exact-ID matching, daily caching, and optional IMDb lookup recovery."""

from io import BytesIO
import json
from unittest.mock import patch
from urllib.error import URLError

import pytest

import imdb_ratings as ratings


@pytest.fixture(autouse=True)
def clear_cache():
    ratings.get_imdb_rating.clear()
    yield
    ratings.get_imdb_rating.clear()


def response(**overrides):
    data = {"Response": "True", "imdbID": "tt0133093", "Type": "movie",
            "imdbRating": "8.7", "imdbVotes": "2,100,000"}
    data.update(overrides)
    return BytesIO(json.dumps(data).encode())


def test_exact_id_and_cache():
    with patch.object(ratings, "urlopen", return_value=response()) as request:
        for _ in range(2):
            assert ratings.get_imdb_rating("tt0133093", "example-key") == (8.7, 2100000)
        assert request.call_count == 1
        url = request.call_args.args[0].full_url
        assert url.startswith("https://www.omdbapi.com/")
        assert "i=tt0133093" in url and "type=movie" in url
        assert "t=" not in url


@pytest.mark.parametrize("payload", [
    {"imdbRating": "N/A"}, {"imdbVotes": "N/A"}, {"imdbVotes": "0"},
    {"Response": "False", "Error": "Movie not found!"},
])
def test_missing_rating(payload):
    with patch.object(ratings, "urlopen", return_value=response(**payload)):
        assert ratings.get_imdb_rating("tt0133093", "key") is None


@pytest.mark.parametrize("payload", [
    {"imdbID": "tt3896198"}, {"Type": "series"}, {"imdbRating": "nan"},
    {"imdbRating": "11"}, {"imdbVotes": "invalid"},
    {"Response": "False", "Error": "Request limit reached!"},
    {"Response": "False", "Error": "Invalid API key!"},
])
def test_bad_response_or_quota_fails_safely(payload):
    with patch.object(ratings, "urlopen", return_value=response(**payload)):
        with pytest.raises(ratings.IMDbRatingError):
            ratings.get_imdb_rating("tt0133093", "private-key")


def test_network_errors_hide_key_and_allow_retry():
    with patch.object(ratings, "urlopen", side_effect=URLError("private-key")) as request:
        for _ in range(2):
            with pytest.raises(ratings.IMDbRatingError) as caught:
                ratings.get_imdb_rating("tt0133093", "private-key")
            assert "private-key" not in str(caught.value)
        assert request.call_count == 2


def test_missing_key_or_invalid_id_makes_no_request():
    with patch.object(ratings, "urlopen") as request:
        for imdb_id, key in [("tt0133093", ""), ("../secret", "key")]:
            with pytest.raises(ratings.IMDbRatingError):
                ratings.get_imdb_rating(imdb_id, key)
        assert ratings.imdb_rating_labels(["tmdb:603"]) == {"tmdb:603": "Unavailable"}
        assert ratings.imdb_rating_labels([]) == {}
        request.assert_not_called()


def test_tmdb_id_maps_to_imdb_id_with_no_title_guessing():
    with patch.object(ratings, "get_movie_details", return_value={"imdb_id": "tt0133093"}), \
            patch.object(ratings, "urlopen", return_value=response()) as request:
        assert ratings.imdb_rating_labels(["tmdb:603", "tmdb:603"], "omdb", "tmdb") == {
            "tmdb:603": "8.7/10 (2,100,000 votes)"}
        assert request.call_count == 1


def test_missing_imdb_id_does_not_spend_omdb_quota():
    with patch.object(ratings, "get_movie_details", return_value={"imdb_id": None}), \
            patch.object(ratings, "urlopen") as request:
        assert ratings.imdb_rating_labels(["tmdb:603"], "omdb", "tmdb") == {
            "tmdb:603": "Not available"}
        request.assert_not_called()


def test_quota_failure_preserves_other_results():
    def details(movie_id, *args):
        return {"imdb_id": "tt0133093" if movie_id == "tmdb:603" else "tt3896198"}
    def fetch(imdb_id, key):
        if imdb_id == "tt3896198":
            raise ratings.IMDbRatingError("quota")
        return 8.7, 2100000
    with patch.object(ratings, "get_movie_details", side_effect=details), \
            patch.object(ratings, "get_imdb_rating", side_effect=fetch):
        assert ratings.imdb_rating_labels(["tmdb:603", "tmdb:604"], "omdb", "tmdb") == {
            "tmdb:603": "8.7/10 (2,100,000 votes)", "tmdb:604": "Temporarily unavailable"}
