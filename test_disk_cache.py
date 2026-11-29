import pytest
import pandas as pd
from unittest.mock import patch
import poc_recommender as pr


@pytest.fixture
def cache_setup(tmp_path, monkeypatch):
    catalog = tmp_path / "movies.csv.gz"
    cache_dir = tmp_path / ".cache"

    movies = pd.DataFrame({
        "title": ["Movie A", "Movie B", "Movie C"],
        "year": ["2020", "2021", "2022"],
        "genres": ["Action", "Action", "Action"],
        "keywords": ["hero", "hero", "hero"],
        "cast": ["Actor", "Actor", "Actor"],
        "director": ["Director", "Director", "Director"],
        "overview": ["Action hero"] * 3
    })

    movies.to_csv(catalog, index=False)

    monkeypatch.setattr(pr, "DATA_FILE", catalog)
    monkeypatch.setattr(pr, "KAGGLE_CATALOG", catalog)
    monkeypatch.setattr(pr, "CACHE_DIR", cache_dir)

    pr._catalog_and_vectors.cache_clear()

    yield catalog, cache_dir

    pr._catalog_and_vectors.cache_clear()


def test_cache_creation(cache_setup):
    _, cache_dir = cache_setup

    pr._catalog_and_vectors()

    assert len(list(cache_dir.glob("*.joblib"))) == 1


def test_cache_reuse(cache_setup):
    pr._catalog_and_vectors()
    pr._catalog_and_vectors.cache_clear()

    with patch.object(pr, "_fit_vectors") as fit:
        pr._catalog_and_vectors()
        fit.assert_not_called()


def test_cache_invalidation(cache_setup):
    catalog, cache_dir = cache_setup

    pr._catalog_and_vectors()
    pr._catalog_and_vectors.cache_clear()

    movies = pd.read_csv(catalog)
    movies.loc[0, "title"] = "Updated Movie Title"
    movies.to_csv(catalog, index=False)

    result, _ = pr._catalog_and_vectors()

    assert result.iloc[0]["title"] == "Updated Movie Title"
    assert len(list(cache_dir.glob("*.joblib"))) == 2


def test_corrupted_cache_recovery(cache_setup):
    _, cache_dir = cache_setup

    pr._catalog_and_vectors()
    pr._catalog_and_vectors.cache_clear()

    cache_file = next(cache_dir.glob("*.joblib"))
    cache_file.write_bytes(b"corrupted cache")

    movies, vectors = pr._catalog_and_vectors()

    assert len(movies) == 3
    assert vectors.shape[0] == 3


def test_cached_results_match(cache_setup):
    fresh = pr.recommend(movie_id="sample:0")

    pr._catalog_and_vectors.cache_clear()

    cached = pr.recommend(movie_id="sample:0")

    pd.testing.assert_frame_equal(fresh, cached)