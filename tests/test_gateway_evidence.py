"""Fictional single-report A-17 comparisons, including the published baseline."""
import copy
import unittest

from main import ROOT, run
from src.decision_engine import decide
from src.validator import InputError

CASES = ROOT / "data/gateway_a17.json"
DEV = ROOT / "policy/gateway-dev.json"


class GatewayEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.results, cls.policy = run(CASES, DEV)

    def setUp(self):
        self.case = copy.deepcopy(self.cases[2])
        self.evidence = self.case["firmware_evidence"]

    def assert_open(self, result):
        self.assertEqual(result["triage_tier"], "ASSESS_APPLICABILITY")
        self.assertEqual(result["candidate_action"], "GATHER_EVIDENCE_AND_ESCALATE")
        self.assertIn("verify vulnerable component, version and asset applicability",
                      result["missing_evidence"])
        self.assertFalse(result["operational_action_performed"])

    def test_published_baseline_still_cannot_distinguish_noon_reports(self):
        _, results, _ = run(CASES, ROOT / "policy/v0.2.1.json")
        self.assert_open(results[1])
        self.assertEqual(dict(results[1], case_id="same"), dict(results[2], case_id="same"))

    def test_other_gateways_report_leaves_gw01_open_for_verification(self):
        morning, other, _ = self.results
        self.assert_open(morning)
        self.assert_open(other)
        self.assertEqual(other["asset_id"], "GW-01")
        self.assertIn("REPORT_ASSET_MISMATCH", other["reason_codes"])
        self.assertEqual(other["firmware_review"]["supporting_records"], [])

    def test_matching_report_resolves_gw01_applicability(self):
        result = self.results[2]
        self.assertEqual(result["triage_tier"], "OUTSIDE_NOTICE_SCOPE")
        self.assertEqual(result["candidate_action"], "REVIEW_SCOPE_FINDING")
        self.assertNotIn("VULNERABILITY_APPLICABILITY_UNCONFIRMED", result["reason_codes"])
        self.assertEqual(result["firmware_review"]["supporting_records"], ["R3", "R4"])
        self.assertFalse(result["operational_action_performed"])

    def test_late_report_has_no_influence_on_original_decision(self):
        morning = copy.deepcopy(self.cases[0])
        morning["firmware_evidence"]["report"] = self.evidence["report"]
        self.assertEqual(decide(morning, self.policy), self.results[0])

    def test_receipt_controls_cutoff_even_after_observation(self):
        self.case["recorded_at"] = "2026-11-25T12:59:59+01:00"
        self.assert_open(decide(self.case, self.policy))
        self.case["recorded_at"] = "2026-11-25T13:00:00+01:00"
        self.assertEqual(decide(self.case, self.policy)["triage_tier"], "OUTSIDE_NOTICE_SCOPE")

    def test_incomplete_or_mismatched_evidence_cannot_exclude(self):
        for section, field, value in (
            ("report", "model", "unknown"), ("report", "model", "SIM-Y"),
            ("report", "verified", False), ("report", "installed_version", "4.2"),
            ("notice", "exhaustive", False), ("notice", "vuln_id", "B-99"),
            ("notice", "model", "SIM-Y"), ("notice", "received_at", "2026-11-25T12:01:00Z"),
        ):
            with self.subTest(section=section, field=field, value=value):
                case = copy.deepcopy(self.case)
                case["firmware_evidence"][section][field] = value
                self.assert_open(decide(case, self.policy))

    def test_conflicting_analyst_assessment_requires_review(self):
        self.case["applicability"] = "confirmed"
        self.case["kev"] = True
        result = decide(self.case, self.policy)
        self.assert_open(result)
        self.assertIn("URGENT_EXPERT_TRIAGE_FLAG_DESPITE_UNRESOLVED_CASE", result["reason_codes"])

    def test_malformed_reports_are_rejected(self):
        for field, value in (("verified", 1), ("record_id", "R3"), ("installed_version", "unknown"),
                             ("observed_at", "2026-11-25T12:01:00Z"),
                             ("received_at", "2026-11-25T12:00:00")):
            with self.subTest(field=field):
                case = copy.deepcopy(self.case)
                case["firmware_evidence"]["report"][field] = value
                with self.assertRaises(InputError):
                    decide(case, self.policy)

    def test_unknown_model_cannot_match_itself(self):
        self.evidence["asset_model"] = "unknown"
        self.evidence["notice"]["model"] = self.evidence["report"]["model"] = "unknown"
        self.assert_open(decide(self.case, self.policy))

    def test_scope_finding_does_not_propose_changes_even_when_ready(self):
        for key in self.policy["patch_readiness_fields"]:
            self.case[key] = True
        self.case["change_authorised"] = True
        result = decide(self.case, self.policy)
        self.assertEqual(result["candidate_action"], "REVIEW_SCOPE_FINDING")
        self.assertFalse(result["operational_action_performed"])

    def test_original_gw02_case_with_unspecified_model(self):
        case = copy.deepcopy(self.cases[1])
        case["firmware_evidence"]["report"]["model"] = "unknown"
        self.assert_open(decide(case, self.policy))
