"""Poster metadata is optional and does not change recommendation scores."""

import csv
import io
import zipfile

import pandas as pd
import pytest

import poc_recommender as core
from posters import PLACEHOLDER, poster_source
from scripts.import_kaggle_catalog import import_catalog


@pytest.mark.parametrize("path", ["", None, float("nan"), "https://other.example/poster.jpg", "/../poster.jpg", '/bad\"path.jpg'])
def test_invalid_or_missing_posters_use_placeholder(path):
    assert poster_source(path) == str(PLACEHOLDER)
    assert PLACEHOLDER.exists()


def test_tmdb_poster_url():
    assert poster_source(" /Movie123.jpg ") == "https://image.tmdb.org/t/p/w185/Movie123.jpg"


def test_import_preserves_optional_poster_path(tmp_path):
    csv_text = io.StringIO()
    writer = csv.writer(csv_text)
    writer.writerow(["id", "title", "release_date", "genres", "keywords", "overview", "poster_path"])
    writer.writerow(["1", "Example", "2020-01-01", "Action", "robot", "Robot story", "/Example.jpg"])
    archive = tmp_path / "source.zip"
    with zipfile.ZipFile(archive, "w") as target:
        target.writestr("movies.csv", csv_text.getvalue())
    output = tmp_path / "movies.csv.gz"
    import_catalog(archive, output=output)
    assert pd.read_csv(output).iloc[0]["poster_path"] == "/Example.jpg"


def test_old_catalogs_work_without_poster_column(monkeypatch):
    movies, vectors = core._catalog_and_vectors()
    legacy = core._validate_catalog(movies.drop(columns="poster_path"), "test")
    assert legacy["poster_path"].eq("").all()
    with monkeypatch.context() as patch:
        patch.setattr(core, "_catalog_and_vectors", lambda: (legacy, vectors))
        assert core.recommend("The Matrix")["poster_path"].eq("").all()


def test_poster_metadata_does_not_affect_ranking(monkeypatch):
    movies, vectors = core._catalog_and_vectors()
    before = core.recommend("The Matrix")
    with_posters = movies.assign(poster_path="/Example.jpg")
    with monkeypatch.context() as patch:
        patch.setattr(core, "_catalog_and_vectors", lambda: (with_posters, vectors))
        after = core.recommend("The Matrix")
    assert after.drop(columns="poster_path").equals(before.drop(columns="poster_path"))
    assert after["poster_path"].eq("/Example.jpg").all()


def test_catalog_contains_posters():
    movies = core.load_movies()
    matrix = movies.loc[movies["movie_id"] == "tmdb:603"].iloc[0]
    assert poster_source(matrix["poster_path"]).startswith("https://image.tmdb.org/")
    results = core.recommend(movie_id="tmdb:603")
    assert results["poster_path"].str.startswith("/").all()


def test_picker_preserves_search_order_ids_and_safe_labels():
    from movie_picker import picker_options
    movies = pd.DataFrame({
        "movie_id": ["tmdb:1", "tmdb:2", "tmdb:3"],
        "title": ["The <Matrix>", "The <Matrix>", "Other"],
        "year": ["1999", "1999", ""],
        "poster_path": ["/Example.jpg", "https://other.example/image.jpg", ""],
    })
    options = picker_options("<matrix>", movies)
    assert [item["id"] for item in options] == ["tmdb:1", "tmdb:2"]
    assert options[0]["label"] == "The <Matrix> (1999)"
    assert options[0]["poster"] == "https://image.tmdb.org/t/p/w185/Example.jpg"
    assert options[1]["poster"] == ""
    assert picker_options("no match", movies) == []
    assert picker_options("", movies) == []
