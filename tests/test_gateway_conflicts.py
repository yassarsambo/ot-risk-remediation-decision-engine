"""Fictional GW-01 reports available at the decision time."""
import copy
import unittest

from main import ROOT, run
from src.decision_engine import decide
from src.explanation import markdown_comparison
from src.validator import InputError

CONFLICT = ROOT / "data/gateway_a17_conflict.json"
DEV = ROOT / "policy/gateway-dev.json"


class GatewayConflictTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases, results, cls.policy = run(CONFLICT, DEV)
        cls.original, cls.result = cases[0], results[0]

    def setUp(self):
        self.case = copy.deepcopy(self.original)
        self.evidence = self.case["firmware_evidence"]
        self.reports = self.evidence["reports"]

    def assert_conflict(self, result):
        self.assertIn("FIRMWARE_REPORT_CONFLICT", result["reason_codes"])
        self.assertIn("MANUAL_FIRMWARE_VERIFICATION_REQUIRED", result["gates"])
        self.assertEqual(result["triage_tier"], "ASSESS_APPLICABILITY")
        self.assertEqual(result["candidate_action"], "GATHER_EVIDENCE_AND_ESCALATE")
        self.assertFalse(result["operational_action_performed"])
        self.assertNotIn("installed_version", result["firmware_review"])
        self.assertEqual(result["firmware_review"]["supporting_records"], [])

    def test_conflict_retains_evidence_without_selecting_a_version(self):
        self.assert_conflict(self.result)
        review = self.result["firmware_review"]
        self.assertEqual(review["reports"], self.reports)
        self.assertEqual(review["notice_record_id"], "R3")
        rendered = markdown_comparison([self.case], [self.result])
        self.assertIn("manual verification", rendered)
        self.assertIn("| R4 | 4.3 |", rendered)
        self.assertIn("| R5 | 4.2 |", rendered)

    def test_order_does_not_affect_decision_or_audit_trail(self):
        self.reports.reverse()
        self.assertEqual(decide(self.case, self.policy), self.result)
        self.assertEqual(self.reports[0]["record_id"], "R5")

    def test_neither_majority_nor_newer_observation_resolves_disagreement(self):
        self.reports.append(dict(self.reports[0], record_id="R6", observed_at="2026-11-25T11:59:59Z"))
        result = decide(self.case, self.policy)
        self.assert_conflict(result)
        self.assertEqual(len(result["firmware_review"]["reports"]), 3)

    def test_conflict_blocks_change_without_suppressing_urgent_review(self):
        self.case.update(applicability="confirmed", change_authorised=True, kev=True,
                         reachability="enterprise_path", reachability_verified=True,
                         safety_consequence="none", availability_consequence="low")
        for key in self.policy["patch_readiness_fields"]:
            self.case[key] = True
        result = decide(self.case, self.policy)
        self.assert_conflict(result)
        self.assertIn("URGENT_EXPERT_TRIAGE_FLAG_DESPITE_UNRESOLVED_CASE", result["reason_codes"])

    def test_disagreement_matters_even_when_neither_version_is_listed(self):
        self.reports[1]["installed_version"] = "4.4"
        self.assert_conflict(decide(self.case, self.policy))

    def test_conflict_does_not_depend_on_late_notice_contents(self):
        self.case["applicability"] = "confirmed"
        notice = self.evidence["notice"]
        notice["received_at"] = "2026-11-25T12:01:00Z"
        result = decide(self.case, self.policy)
        self.assert_conflict(result)
        self.assertNotIn("notice_record_id", result["firmware_review"])
        notice.update(record_id="R7", model="SIM-X", affected_versions=["4.3"])
        self.assertEqual(decide(self.case, self.policy), result)

    def test_ineligible_reports_cannot_change_matching_result(self):
        single = copy.deepcopy(self.case)
        evidence = single["firmware_evidence"]
        evidence["report"] = evidence.pop("reports")[0]
        expected = decide(single, self.policy)
        self.assertEqual(expected["triage_tier"], "OUTSIDE_NOTICE_SCOPE")
        for field, value in (("asset_id", "GW-02"), ("verified", False), ("model", "SIM-X"),
                             ("received_at", "2026-11-25T13:00:01+01:00")):
            with self.subTest(field=field):
                case = copy.deepcopy(self.case)
                case["firmware_evidence"]["reports"][1][field] = value
                self.assertEqual(decide(case, self.policy), expected)

    def test_conflict_enters_only_at_receipt(self):
        self.reports[0]["received_at"] = "2026-11-25T12:01:00Z"
        earlier = decide(self.case, self.policy)
        self.assertIn("VERSION_LISTED_IN_NOTICE", earlier["reason_codes"])
        self.assertNotIn("reports", earlier["firmware_review"])
        self.case["recorded_at"] = "2026-11-25T13:01:00+01:00"
        self.assert_conflict(decide(self.case, self.policy))

    def test_agreeing_reports_follow_single_version_rules(self):
        self.reports[1]["installed_version"] = "4.3"
        result = decide(self.case, self.policy)
        self.assertEqual(result["candidate_action"], "REVIEW_SCOPE_FINDING")
        self.assertEqual(result["firmware_review"]["supporting_records"], ["R3", "R4", "R5"])
        self.assertIn("| R5 | 4.3 |", markdown_comparison([self.case], [result]))
        self.evidence["notice"]["exhaustive"] = False
        self.assertIn("NOTICE_SCOPE_INCOMPLETE", decide(self.case, self.policy)["reason_codes"])
        for report in self.reports:
            report["installed_version"] = "4.2"
        self.assertIn("VERSION_LISTED_IN_NOTICE", decide(self.case, self.policy)["reason_codes"])

    def test_invalid_lists_and_reused_ids_are_rejected(self):
        for reports in ([], None, {}, [None], [self.reports[0], self.reports[0]],
                        [dict(self.reports[0], record_id="R3")], [dict(self.reports[1], verified=1)]):
            with self.subTest(reports=reports), self.assertRaises(InputError):
                self.evidence["reports"] = reports
                decide(self.case, self.policy)
        self.evidence.update(reports=self.reports, report=self.reports[0])
        with self.assertRaises(InputError):
            decide(self.case, self.policy)

    def test_older_policies_do_not_silently_ignore_a_reports_list(self):
        with self.assertRaisesRegex(InputError, "firmware review enabled"):
            run(CONFLICT, ROOT / "policy/v0.2.1.json")
