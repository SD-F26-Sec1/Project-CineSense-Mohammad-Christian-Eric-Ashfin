"""Rating identity, score validation, caching and graceful network failures."""

from io import BytesIO
import json
from unittest.mock import patch
from urllib.error import URLError

import pytest

import movie_ratings as ratings
import watch_providers as providers


@pytest.fixture(autouse=True)
def clear_ratings():
    cached_rating = ratings.get_movie_rating
    ratings.get_movie_details.clear()
    cached_rating.clear()
    ratings.get_movie_details.clear()
    yield
    cached_rating.clear()


def response(payload):
    return BytesIO(json.dumps(payload).encode())


def test_details_match_movie_and_are_cached():
    payload = {"id": 603, "vote_average": 8.234, "vote_count": 12345}
    with patch.object(providers, "urlopen", return_value=response(payload)) as request:
        assert ratings.get_movie_rating("tmdb:603", "test-key", "") == (8.234, 12345)
        assert ratings.rating_labels(["tmdb:603"], "test-key") == {
            "tmdb:603": "8.2/10 (12,345 votes)"}
        assert request.call_count == 1
        assert request.call_args.args[0].full_url.endswith("movie/603?api_key=test-key")


def test_token_auth_and_unrated_movie():
    with patch.object(providers, "urlopen", return_value=response(
            {"id": 603, "vote_average": 0, "vote_count": 0})) as request:
        assert ratings.rating_labels(["tmdb:603"], access_token="test-token") == {
            "tmdb:603": "Not rated"}
        assert request.call_args.args[0].get_header("Authorization") == "Bearer test-token"


@pytest.mark.parametrize("data", [
    {}, {"id": 604, "vote_average": 8, "vote_count": 1},
    {"id": 603, "vote_average": 11, "vote_count": 1},
    {"id": 603, "vote_average": float("nan"), "vote_count": 1},
    {"id": 603, "vote_average": True, "vote_count": 1},
    {"id": 603, "vote_average": 8, "vote_count": -1},
    {"id": 603, "vote_average": 8, "vote_count": True},
])
def test_malformed_ratings_do_not_break_recommendations(data):
    with patch.object(providers, "urlopen", return_value=response(data)):
        assert ratings.rating_labels(["tmdb:603"], "test-key") == {
            "tmdb:603": "Temporarily unavailable"}


def test_network_failure_is_not_cached_and_hides_secret():
    with patch.object(providers, "urlopen", side_effect=URLError("private-token")) as request:
        for _ in range(2):
            assert ratings.rating_labels(["tmdb:603"], "private-token") == {
                "tmdb:603": "Temporarily unavailable"}
        assert request.call_count == 2


def test_no_credential_or_bad_id_makes_no_network_request():
    with patch.object(providers, "urlopen") as request:
        assert ratings.rating_labels(["tmdb:603"]) == {"tmdb:603": "Unavailable"}
        assert ratings.rating_labels(["../secret"], "test-key") == {
            "../secret": "Temporarily unavailable"}
        assert ratings.rating_labels([], "test-key") == {}
        request.assert_not_called()


def test_one_failure_does_not_hide_another_rating():
    def fetch(movie_id, *args):
        if movie_id == "tmdb:604":
            raise providers.AvailabilityError("unavailable")
        return 7, 100
    with patch.object(ratings, "get_movie_rating", side_effect=fetch) as request:
        assert ratings.rating_labels(["tmdb:603", "tmdb:604", "tmdb:603"], "key") == {
            "tmdb:603": "7.0/10 (100 votes)", "tmdb:604": "Temporarily unavailable"}
        assert request.call_count == 2


@pytest.mark.parametrize("available", [True, False])
def test_streamlit_keeps_results_and_watchlist_when_ratings_fail(monkeypatch, available):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import movie_picker
    import imdb_ratings

    monkeypatch.setattr(movie_picker, "movie_picker", lambda movies, **kwargs: "tmdb:603")
    monkeypatch.setenv("TMDB_API_KEY", "test-key")
    monkeypatch.setenv("CLASSROOM_MODE", "false")
    monkeypatch.setattr(imdb_ratings, "imdb_rating_labels", lambda ids, *args: {
        movie_id: "8.0/10 (1,000 votes)" if available else "Temporarily unavailable"
        for movie_id in ids})
    def fetch(*args):
        if not available:
            raise providers.AvailabilityError("network unavailable")
        return 7.5, 1234
    monkeypatch.setattr(ratings, "get_movie_rating", fetch)
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    next(button for button in app.button if button.label == "Get Recommendations").click().run()
    assert not app.exception
    rendered = "\n".join(item.value for item in app.markdown)
    assert "TMDB rating:" in rendered
    assert "IMDb rating (via OMDb):" in rendered
    assert ("8.0/10 (1,000 votes)" if available else "Temporarily unavailable") in rendered
    assert ("7.5/10 (1,234 votes)" if available else "Temporarily unavailable") in rendered
    next(button for button in app.button if "Add to watchlist" in button.label).click().run()
    assert not app.exception
    assert len(app.session_state["watchlist"]) == 1
