"""Synthetic Case 04. Check traceability, timing and the limits of the prototype."""
import copy
import unittest
from main import ROOT, run
from src.decision_engine import decide
from src.explanation import markdown_comparison
from src.validator import InputError


class NoticeHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases, _, cls.policy = run(ROOT / "data/gateway_a17_revision.json",
                                   ROOT / "policy/gateway-dev.json")
        cls.by_id = {c["case_id"]: c for c in cases}

    def setUp(self):
        self.case = copy.deepcopy(self.by_id["A17-revised"])
        self.ev = self.case["firmware_evidence"]
        original = copy.deepcopy(self.by_id["A17-noon"]["firmware_evidence"]["notice"])
        revision = dict(self.ev.pop("notice"), supersedes="R3")
        self.notices = self.ev["notices"] = [original, revision]

    def test_single_snapshot_also_cites_both_records(self):
        result = decide(self.by_id["A17-revised"], self.policy)
        self.assertEqual(result["firmware_review"]["supporting_records"], ["R6", "R4"])
        self.assertEqual(result["firmware_review"]["observed_at"], "2026-11-25T11:50:00Z")

    def test_decision_boundary_in_both_orders(self):
        for reverse in (False, True):
            if reverse:
                self.notices.reverse()
            for time, current, tier in [
                    ("12:00:00Z", "R3", "OUTSIDE_NOTICE_SCOPE"),
                    ("13:59:59Z", "R3", "OUTSIDE_NOTICE_SCOPE"),
                    ("14:00:00Z", "R6", "ASSESS_APPLICABILITY"),
                    ("15:00:00+01:00", "R6", "ASSESS_APPLICABILITY")]:
                with self.subTest(time=time, reverse=reverse):
                    self.case["recorded_at"] = "2026-11-25T" + time
                    result = decide(self.case, self.policy)
                    review = result["firmware_review"]
                    self.assertEqual(review["supporting_records"], [current, "R4"])
                    self.assertEqual(result["triage_tier"], tier)
                    self.assertEqual([n["record_id"] for n in review["notice_history"]],
                                     ["R3"] if current == "R3" else ["R3", "R6"])
                    self.assertFalse(result["operational_action_performed"])
                    self.assertIn("CHANGE_NOT_YET_AUTHORISED", result["reason_codes"])

    def test_replay_ignores_later_content_and_does_not_mutate_inputs(self):
        self.case["recorded_at"] = "2026-11-25T12:00:00Z"
        before = copy.deepcopy(self.case)
        noon = decide(self.case, self.policy)
        decide(dict(self.case, recorded_at="2026-11-25T14:00:00Z"), self.policy)
        self.assertEqual(self.case, before)
        self.notices[1].update(affected_versions=["9.9"], supersedes="X", model="Y")
        self.assertEqual(noon, decide(self.case, self.policy))
        self.notices.pop()
        self.assertEqual(noon, decide(self.case, self.policy))
        self.assertNotIn("R6", markdown_comparison([self.case], [noon]))

    def test_no_eligible_notice(self):
        self.case["recorded_at"] = "2026-11-25T09:59:59Z"
        result = decide(self.case, self.policy)
        self.assertIn("NOTICE_UNAVAILABLE", result["reason_codes"])
        self.assertEqual(result["firmware_review"]["notice_history"], [])

    def test_invalid_histories_fail_closed(self):
        a, b = self.notices
        for records in ([], None, [b], [a, a], [a, dict(b, record_id="R4")],
                        [a, dict(b, supersedes="X")], [a, dict(b, supersedes="")],
                        [a, dict(b, received_at=a["received_at"])],
                        [a, dict(b, model="SIM-Y")], [a, dict(b, vuln_id="A-19")],
                        [a, dict(b, received_at="2026-11-25T13:00:00")],
                        [a, b, dict(b, record_id="R7", received_at="2026-11-25T14:01:00Z")]):
            with self.subTest(records=records), self.assertRaises(InputError):
                self.case["recorded_at"] = "2026-11-25T15:00:00Z"
                self.ev["notices"] = records
                decide(self.case, self.policy)

    def test_no_mixed_format_or_legacy_fallback(self):
        with self.assertRaises(InputError):
            decide(self.case, dict(self.policy, firmware_review_enabled=False))
        self.ev["notice"] = self.notices[0]
        with self.assertRaises(InputError):
            decide(self.case, self.policy)

    def test_markdown_distinguishes_scope_from_approval(self):
        result = decide(self.case, self.policy)
        text = markdown_comparison([self.case], [result])
        for fragment in ("R6, R4", "11:50:00Z", "supersedes R3", "14:00:00Z",
                         "VERSION_LISTED_IN_NOTICE", "CHANGE_NOT_YET_AUTHORISED"):
            self.assertIn(fragment, text)
        self.assertEqual(result["candidate_action"], "GATHER_EVIDENCE_AND_ESCALATE")

    def test_conflicting_reports_do_not_support_a_match(self):
        report = self.ev.pop("report")
        self.ev["reports"] = [report, dict(report, record_id="R5", installed_version="4.4")]
        result = decide(self.case, self.policy)
        self.assertIn("FIRMWARE_REPORT_CONFLICT", result["reason_codes"])
        self.assertEqual(result["firmware_review"]["supporting_records"], [])

    def test_third_revision_reverts_scope(self):
        self.case["recorded_at"] = "2026-11-25T14:30:00Z"
        self.notices.insert(0, dict(self.notices[0], record_id="R7", supersedes="R6",
                                    received_at=self.case["recorded_at"]))
        result = decide(self.case, self.policy)
        self.assertEqual(result["firmware_review"]["supporting_records"], ["R7", "R4"])
        self.assertEqual(result["triage_tier"], "OUTSIDE_NOTICE_SCOPE")
