"""Keep the core test suite independent of the locally downloaded catalog."""

import pytest

import poc_recommender


@pytest.fixture(autouse=True)
def use_bundled_catalog(monkeypatch):
    poc_recommender._catalog_and_vectors.cache_clear()
    monkeypatch.setattr(poc_recommender, "DATA_FILE", poc_recommender.LARGE_CATALOG)
    yield
    poc_recommender._catalog_and_vectors.cache_clear()
