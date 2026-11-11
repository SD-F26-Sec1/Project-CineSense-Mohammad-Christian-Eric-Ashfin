import unittest
import csv
import tempfile
from pathlib import Path
from unittest.mock import patch

import poc_recommender
from poc_recommender import _catalog_and_vectors, recommend, NoEligibleResultsError

COLUMNS = ["title", "year", "genres", "keywords", "cast", "director", "overview"]

class RecommendTests(unittest.TestCase):
    def test_returns_five_results_by_default(self):
        results = recommend("The Matrix")
        self.assertEqual(len(results), 5)

    def test_excludes_selected_movie(self):
        results = recommend("The Matrix")
        self.assertNotIn("The Matrix", results["title"].tolist())

    def test_results_are_sorted_highest_score_first(self):
        scores = recommend("The Matrix")["similarity"].tolist()
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_title_match_ignores_capitalization(self):
        self.assertTrue(recommend("the matrix").equals(recommend("The Matrix")))

    def test_unknown_title_raises_error(self):
        with self.assertRaises(ValueError):
            recommend("Not A Real Movie")

    def test_min_year_greater_than_max_year_raises_error(self):
        with self.assertRaises(ValueError):
            recommend("The Matrix", min_year=2020, max_year=2010)

    def test_year_filter_keeps_results_in_range(self):
        results = recommend("The Matrix", min_year=2014, max_year=2015)
        for year in results["year"]:
            self.assertTrue(2014 <= int(year) <= 2015)

    def test_repeated_requests_do_not_refit(self):
        _catalog_and_vectors.cache_clear()
        recommend("The Matrix")
        recommend("Inception")
        self.assertEqual(_catalog_and_vectors.cache_info().misses, 1)

    def test_cached_results_match_fresh_results(self):
        cached = recommend("Inception")
        _catalog_and_vectors.cache_clear()
        fresh = recommend("Inception")
        self.assertTrue(cached.equals(fresh))

class EdgeCaseTests(unittest.TestCase):

    def use_catalog(self, rows):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "catalog.csv"
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            writer.writerows(rows)
        patcher = patch.object(poc_recommender, "DATA_FILE", path)
        patcher.start()
        self.addCleanup(patcher.stop)
        _catalog_and_vectors.cache_clear()
        self.addCleanup(_catalog_and_vectors.cache_clear)

    def test_tied_scores_keep_catalog_order(self):
        self.use_catalog([
            ["Seed",   "2000", "Space", "robot", "", "", "robot space"],
            ["Twin A", "2001", "Space", "robot", "", "", "robot space"],
            ["Twin B", "2002", "Space", "robot", "", "", "robot space"],
        ])
        results = recommend("Seed")
        self.assertEqual(results["title"].tolist(), ["Twin A", "Twin B"])

    def test_small_catalog_returns_fewer_than_five(self):
        self.use_catalog([
            ["Seed",  "2000", "Space", "robot", "", "", "robot"],
            ["Other", "2001", "Space", "alien", "", "", "alien"],
            ["Third", "2002", "Drama", "robot", "", "", "robot"],
        ])
        self.assertEqual(len(recommend("Seed")), 2)

    def test_no_positive_matches_raises_error(self):
        self.use_catalog([
            ["Seed",  "2000", "Western", "cowboy", "", "", "cowboy"],
            ["Other", "2001", "Space",   "alien",  "", "", "alien"],
        ])
        with self.assertRaises(NoEligibleResultsError):
            recommend("Seed")


if __name__ == "__main__":
    unittest.main()
