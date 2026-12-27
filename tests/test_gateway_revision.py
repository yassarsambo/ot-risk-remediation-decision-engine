"""Offline A-17 snapshots. The fixture supplies the notice for each decision."""
import copy
import unittest

from main import ROOT, run
from src.decision_engine import decide


class GatewayRevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases, results, cls.policy = run(ROOT / "data/gateway_a17_revision.json",
                                         ROOT / "policy/gateway-dev.json")
        cls.inputs = {c["case_id"]: c for c in cases}
        cls.outputs = {r["case_id"]: r for r in results}

    def test_original_scope_and_time_control(self):
        for key in ("A17-noon", "A17-unchanged"):
            row = self.outputs[key]
            self.assertEqual(row["triage_tier"], "OUTSIDE_NOTICE_SCOPE")
            self.assertEqual(row["firmware_review"]["supporting_records"], ["R3", "R4"])

    def test_scope_is_the_only_material_difference(self):
        reissue = copy.deepcopy(self.inputs["A17-reissued"])
        revision = self.inputs["A17-revised"]
        reissue["case_id"] = revision["case_id"]
        reissue["firmware_evidence"]["notice"]["affected_versions"].append("4.3")
        self.assertEqual(reissue, revision)
        self.assertEqual(self.outputs["A17-reissued"]["triage_tier"], "OUTSIDE_NOTICE_SCOPE")
        result = self.outputs["A17-revised"]
        self.assertIn("VERSION_LISTED_IN_NOTICE", result["reason_codes"])
        self.assertEqual(result["triage_tier"], "ASSESS_APPLICABILITY")
        self.assertEqual(result["candidate_action"], "GATHER_EVIDENCE_AND_ESCALATE")

    def test_revision_cannot_be_used_one_second_early(self):
        early = self.inputs["A17-early-replacement"]
        row = self.outputs["A17-early-replacement"]
        self.assertIn("NOTICE_UNAVAILABLE", row["reason_codes"])
        self.assertNotIn("VERSION_LISTED_IN_NOTICE", row["reason_codes"])
        changed = copy.deepcopy(early)
        changed["firmware_evidence"]["notice"]["affected_versions"] = ["4.2"]
        self.assertEqual(decide(changed, self.policy), row)

    def test_replay_from_saved_snapshot_is_repeatable(self):
        original = copy.deepcopy(self.outputs["A17-noon"])
        decide(self.inputs["A17-revised"], self.policy)
        self.assertEqual(decide(self.inputs["A17-noon"], self.policy), original)

    def test_no_change_proposed_or_performed(self):
        for row in self.outputs.values():
            self.assertIn(row["candidate_action"], {"GATHER_EVIDENCE_AND_ESCALATE",
                                                    "REVIEW_SCOPE_FINDING"})
            self.assertIn("CHANGE_NOT_YET_AUTHORISED", row["reason_codes"])
            self.assertFalse(row["operational_action_performed"])
