import csv
import io
import unittest

from watchlist import add_movie, remove_movie, to_csv

MATRIX = {"movie_id": "tmdb:603", "title": "The Matrix", "year": "1999",
          "genres": "Action|Science Fiction"}
INCEPTION = {"movie_id": "tmdb:27205", "title": "Inception", "year": "2010",
             "genres": "Action|Thriller"}


class WatchlistTests(unittest.TestCase):

    def test_add_movie_starts_with_empty_note(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        self.assertEqual(len(watchlist), 1)
        self.assertEqual(watchlist[0]["note"], "")

    def test_add_movie_skips_duplicates(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        add_movie(watchlist, MATRIX)
        self.assertEqual(len(watchlist), 1)

    def test_add_movie_copies_instead_of_changing_original(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        watchlist[0]["note"] = "rewatch"
        self.assertNotIn("note", MATRIX)

    def test_add_movie_rejects_missing_keys(self):
        with self.assertRaises(ValueError):
            add_movie([], {"title": "No ID"})

    def test_remove_movie_removes_only_that_movie(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        add_movie(watchlist, INCEPTION)
        remove_movie(watchlist, "tmdb:603")
        self.assertEqual([m["title"] for m in watchlist], ["Inception"])

    def test_remove_missing_movie_does_nothing(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        remove_movie(watchlist, "tmdb:999")
        self.assertEqual(len(watchlist), 1)

    def test_to_csv_has_header_and_notes(self):
        watchlist = []
        add_movie(watchlist, MATRIX)
        watchlist[0]["note"] = "classic, rewatch"
        rows = list(csv.reader(io.StringIO(to_csv(watchlist))))
        self.assertEqual(rows[0], ["title", "year", "genres", "note"])
        self.assertEqual(rows[1], ["The Matrix", "1999", "Action|Science Fiction", "classic, rewatch"])

    def test_to_csv_empty_watchlist_is_header_only(self):
        rows = list(csv.reader(io.StringIO(to_csv([]))))
        self.assertEqual(rows, [["title", "year", "genres", "note"]])


if __name__ == "__main__":
    unittest.main()