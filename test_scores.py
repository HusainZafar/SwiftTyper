import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from scores import score_message


class ScoreTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "SwiftTyper"

    def test_first_score(self):
        result = score_message(self.folder, 45.8, 97.5)
        self.assertIn("New high score!", result)
        self.assertIn("1. 45 WPM (97%)", result)

    def test_only_three_best_results_persist(self):
        for speed in (40, 80, 30, 60):
            score_message(self.folder, speed, 95)
        result = score_message(self.folder, 20, 100)
        self.assertIn("WPM: 20", result)
        self.assertNotIn("New high score!", result)
        self.assertEqual(result.splitlines()[-3:], [
            "1. 80 WPM (95%)", "2. 60 WPM (95%)", "3. 40 WPM (95%)",
        ])
        with closing(sqlite3.connect(self.folder / "scores.db")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM scores").fetchone(), (3,))

    def test_accuracy_breaks_ties_but_identical_scores_are_not_new_records(self):
        score_message(self.folder, 50, 90)
        self.assertIn("New high score!", score_message(self.folder, 50, 95))
        tied = score_message(self.folder, 50, 95)
        self.assertNotIn("New high score!", tied)
        self.assertIn("matched your high score", tied)

    def test_storage_failure_keeps_current_score_visible(self):
        self.folder.write_text("occupied")
        result = score_message(self.folder, 35, 88)
        self.assertIn("Accuracy: 88%", result)
        self.assertIn("WPM: 35", result)
        self.assertIn("Could not save", result)
        self.assertEqual(self.folder.read_text(), "occupied")

    def test_unreadable_database_is_not_overwritten(self):
        self.folder.mkdir()
        database = self.folder / "scores.db"
        database.write_bytes(b"invalid database contents")
        self.assertIn("Could not save", score_message(self.folder, 35, 88))
        self.assertEqual(database.read_bytes(), b"invalid database contents")
