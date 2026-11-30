"""Classroom exclusions apply before searching, ranking and displaying images."""

import json
from pathlib import Path

import pandas as pd
import pytest

from classroom import acceptable_movie, classroom_ids
import poc_recommender as core
from movie_picker import picker_options


@pytest.mark.parametrize("adult,certificates,expected", [
    (False, ["G"], True), (False, ["PG"], True), (False, ["PG-13"], True),
    (True, ["PG"], False), (None, ["PG"], False), (False, [], False),
    (False, [""], False), (False, ["R"], False), (False, ["NC-17"], False),
    (False, ["NR"], False), (False, ["PG", "R"], False),
])
def test_certifications_fail_closed(adult, certificates, expected):
    dates = {"results": [{"iso_3166_1": "US", "release_dates": [
        {"certification": cert} for cert in certificates]}]}
    assert acceptable_movie({"adult": adult}, dates) is expected


def test_missing_or_invalid_policy_does_not_enable_full_catalog(tmp_path):
    path = tmp_path / "policy.json"
    assert classroom_ids(path) == frozenset()
    path.write_text('{"movies": []}')
    assert classroom_ids(path) == frozenset()
    path.write_text('invalid json')
    assert classroom_ids(path) == frozenset()


def test_policy_rejects_adult_and_unrated_rows(tmp_path):
    path = tmp_path / "policy.json"
    path.write_text(json.dumps({"policy": "US-G-PG-PG13-no-external-posters-v1", "movies": [
        {"movie_id": "tmdb:1", "adult": False, "certifications": ["PG"]},
        {"movie_id": "tmdb:2", "adult": True, "certifications": ["PG"]},
        {"movie_id": "tmdb:3", "adult": False, "certifications": ["R"]},
        {"movie_id": "tmdb:4", "adult": False, "certifications": []},
    ]}))
    assert classroom_ids(path) == frozenset({"tmdb:1"})


def test_ranking_excludes_unapproved_before_selecting_top_results():
    normal = core.recommend(movie_id="tmdb:603")
    permitted = frozenset({"tmdb:603", *normal["movie_id"].tolist()[1:3]})
    filtered = core.recommend(movie_id="tmdb:603", allowed_movie_ids=permitted)
    assert set(filtered.movie_id) == permitted - {"tmdb:603"}
    with pytest.raises(core.MovieNotFoundError):
        core.recommend(movie_id="tmdb:603", allowed_movie_ids=frozenset())


def test_search_never_returns_external_posters_in_classroom():
    movies = pd.DataFrame([{"movie_id": "tmdb:671", "title": "Harry Potter", "year": "2001",
                            "poster_path": "/example.jpg"}])
    assert all(option["poster"] == "" for option in picker_options("Harry", movies, show_posters=False))


def test_classroom_ui_clears_stale_unsafe_results_and_watchlist(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import movie_picker
    import movie_ratings
    import imdb_ratings

    safe_ids = classroom_ids()
    assert "tmdb:671" in safe_ids  # first Harry Potter film
    assert "tmdb:603" not in safe_ids  # The Matrix is rated R
    monkeypatch.setenv("CLASSROOM_MODE", "true")
    def picker(movies, show_posters=True, reviewed_only=False):
        assert show_posters is False
        assert set(movies.movie_id) <= safe_ids
        return "tmdb:671"
    monkeypatch.setattr(movie_picker, "movie_picker", picker)
    for module, name in [(movie_ratings, "rating_labels"), (imdb_ratings, "imdb_rating_labels")]:
        monkeypatch.setattr(module, name, lambda ids, *args: dict.fromkeys(ids, "Unavailable"))
    app = AppTest.from_file(str(Path(__file__).with_name("app.py")))
    app.session_state["last_results"] = {"movie_id": "tmdb:603", "label": "Unsafe stale movie",
        "results": pd.DataFrame([{"movie_id": "tmdb:603"}])}
    app.session_state["watchlist"] = [{"movie_id": "tmdb:603", "title": "Unsafe stale movie"}]
    app.run()
    assert not app.exception
    assert app.session_state["last_results"] is None
    assert app.session_state["watchlist"] == []
    next(button for button in app.button if button.label == "Get Recommendations").click().run()
    assert not app.exception
    results = app.session_state["last_results"]["results"]
    assert len(results) > 0 and set(results.movie_id) <= safe_ids
    assert "Unsafe stale movie" not in "\n".join(item.value for item in app.markdown)
    for image in app.get("imgs"):
        assert "image.tmdb.org" not in str(image.proto)
