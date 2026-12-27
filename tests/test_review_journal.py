import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from main import ROOT, run
from review_journal import append_review
from src.decision_engine import decide
from src.validator import InputError


class JournalTest(unittest.TestCase):
    def setUp(self):
        cases, _, self.policy = run(ROOT / "data/gateway_notice_history.json",
                                    ROOT / "policy/gateway-dev.json")
        self.noon, _, self.later = cases
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "reviews.db"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        append_review(self.db, self.noon, self.policy)
        self.first = self.db.execute("SELECT * FROM reviews WHERE id=1").fetchone()

    def test_original_survives_restart_and_replays_without_future_notice(self):
        append_review(self.db, self.later, self.policy)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        original = db.execute("SELECT * FROM reviews WHERE id=1").fetchone()
        self.assertEqual(original, self.first)
        self.assertNotIn("R6", original[6])
        self.assertEqual(decide(json.loads(original[6]),json.loads(original[7])),json.loads(original[8]))
        prev, result = db.execute("SELECT previous_id,result FROM reviews WHERE id=2").fetchone()
        self.assertEqual(prev, 1)
        self.assertEqual(json.loads(result)["firmware_review"]["supporting_records"], ["R6","R4"])

    def test_missing_predecessor_cannot_erase_noon(self):
        self.later["firmware_evidence"]["notices"].pop()
        with self.assertRaises(InputError):
            append_review(self.db, self.later, self.policy)
        self.assertEqual(self.db.execute("SELECT * FROM reviews").fetchall(), [self.first])

    def test_overwrite_and_backdating_rejected(self):
        for t in ("12:00:00Z", "13:00:00+01:00", "11:59:59Z"):
            with self.assertRaises(InputError):
                append_review(self.db, dict(self.noon, recorded_at="2026-11-25T"+t), self.policy)
        self.assertEqual(self.db.execute("SELECT * FROM reviews").fetchall(), [self.first])

    def test_earlier_notice_cannot_be_rewritten_in_place(self):
        bad = copy.deepcopy(self.later)
        bad["firmware_evidence"]["notices"][1]["affected_versions"] = ["4.4"]
        with self.assertRaises(InputError):
            append_review(self.db, bad, self.policy)
        self.assertEqual(append_review(self.db, self.later, self.policy), 2)

    def test_report_with_same_id_cannot_change(self):
        self.later['firmware_evidence']['report']['installed_version'] = '4.1'
        with self.assertRaisesRegex(InputError, 'record ID'):
            append_review(self.db, self.later, self.policy)
        self.assertEqual(self.db.execute("SELECT * FROM reviews").fetchall(), [self.first])

    def test_id_check_survives_a_gap_in_reports(self):
        interim = copy.deepcopy(self.noon)
        interim['recorded_at'] = '2026-11-25T13:00:00Z'
        del interim['firmware_evidence']['report']
        append_review(self.db, interim, self.policy)
        self.later['firmware_evidence']['report']['observed_at'] = '2026-11-25T11:49:59Z'
        with self.assertRaisesRegex(InputError, 'record ID'):
            append_review(self.db, self.later, self.policy)

    def test_new_report_id_is_allowed(self):
        self.later['firmware_evidence']['report'].update(
            record_id='R9', observed_at='2026-11-25T13:55:00Z', received_at='2026-11-25T13:58:00Z')
        self.assertEqual(append_review(self.db, self.later, self.policy), 2)
        self.assertEqual(self.db.execute("SELECT * FROM reviews WHERE id=1").fetchone(), self.first)

    def test_report_id_cannot_be_reused_as_revision_id(self):
        evidence = self.later['firmware_evidence']
        del evidence['report']
        evidence['notices'][0]['record_id'] = 'R4'
        with self.assertRaisesRegex(InputError, 'record ID'):
            append_review(self.db, self.later, self.policy)
