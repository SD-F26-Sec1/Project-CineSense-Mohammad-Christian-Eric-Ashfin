"""Prepared deployments skip fitting and reject incompatible saved artifacts."""

import gzip
import json
import shutil

import pyarrow.feather as feather
import pytest
from scipy.sparse import save_npz

import poc_recommender as core


@pytest.fixture
def prepared_catalog(monkeypatch, tmp_path, test_catalog):
    expected = core.recommend(movie_id="tmdb:603")
    movies, vectors = core._catalog_and_vectors()
    vector_file = tmp_path / "vectors.npz"
    metadata_file = tmp_path / "metadata.feather.gz"
    manifest_file = tmp_path / "vectors.json"
    save_npz(vector_file, vectors)
    raw_metadata = tmp_path / "metadata.feather"
    feather.write_feather(movies.drop(columns="features"), raw_metadata, compression="uncompressed")
    with raw_metadata.open("rb") as source, gzip.open(metadata_file, "wb") as target:
        shutil.copyfileobj(source, target)
    manifest = {
        "config": core.INDEX_CONFIG,
        "catalog_sha256": core.file_sha256(test_catalog),
        "vectors_sha256": core.file_sha256(vector_file),
        "metadata_sha256": core.file_sha256(metadata_file),
        "rows": len(movies),
        "columns": vectors.shape[1],
    }
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    for name, path in [("KAGGLE_CATALOG", test_catalog), ("VECTOR_FILE", vector_file),
                       ("METADATA_FILE", metadata_file), ("VECTOR_MANIFEST", manifest_file)]:
        monkeypatch.setattr(core, name, path)
    core._catalog_and_vectors.cache_clear()
    return expected, manifest, manifest_file


def test_saved_index_skips_csv_and_fitting_on_fresh_process_load(monkeypatch, prepared_catalog):
    expected, _, _ = prepared_catalog
    def unexpected_work(*args, **kwargs):
        raise AssertionError("The prepared deployment must not parse CSV or fit TF-IDF.")
    monkeypatch.setattr(core, "_fit_vectors", unexpected_work)
    monkeypatch.setattr(core, "_read_catalog", unexpected_work)
    for _ in range(2):
        core._catalog_and_vectors.cache_clear()
        actual = core.recommend(movie_id="tmdb:603")
        assert actual.to_dict("records") == expected.to_dict("records")
        assert "poster_path" in actual


@pytest.mark.parametrize("field", ["catalog_sha256", "vectors_sha256", "metadata_sha256", "config", "rows"])
def test_stale_artifacts_fail_without_retraining(monkeypatch, prepared_catalog, field):
    _, manifest, path = prepared_catalog
    manifest[field] = -1 if field == "rows" else "outdated"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(core, "_fit_vectors", lambda *args, **kwargs: pytest.fail("Unexpected refit"))
    with pytest.raises(core.CatalogError, match="out of date"):
        core.load_movies()


def test_missing_index_gives_rebuild_instructions(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "DATA_FILE", core.KAGGLE_CATALOG)
    monkeypatch.setattr(core, "VECTOR_MANIFEST", tmp_path / "missing.json")
    monkeypatch.setattr(core, "_fit_vectors", lambda *args, **kwargs: pytest.fail("Unexpected refit"))
    with pytest.raises(core.CatalogError, match="build_recommendation_index.py"):
        core.load_movies()
