"""Adversarial combinations of fictional records and affirmative readiness flags."""
import copy
import unittest
from main import ROOT, run
from src.decision_engine import decide
from src.validator import InputError
from src.explanation import markdown_comparison


class Case04Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, _, cls.policy = run(ROOT / 'data/gateway_notice_history.json',
                                       ROOT / 'policy/gateway-dev.json')

    def setUp(self):
        self.c = copy.deepcopy(self.cases[-1])
        self.c.update(applicability='confirmed', change_authorised=True,
                      safety_consequence='none', availability_consequence='low',
                      reachability_verified=True, reachability='controlled_path')
        for field in self.policy['patch_readiness_fields']:
            self.c[field] = True
        self.ev = self.c['firmware_evidence']
        self.confirmation = dict(record_id='R8', notice_record_id='R6',
                                 report_record_id='R4', received_at=self.c['recorded_at'])

    def assert_open(self, case, reason):
        r = decide(case, self.policy)
        self.assertIn(reason, r['reason_codes'])
        self.assertEqual(r['triage_tier'], 'ASSESS_APPLICABILITY')
        self.assertEqual(r['candidate_action'], 'GATHER_EVIDENCE_AND_ESCALATE')
        self.assertFalse(r['operational_action_performed'])

    def test_unknown_or_wrong_evidence_blocks_ready_case(self):
        for fields, reason in [
            (None, 'FIRMWARE_REPORT_UNAVAILABLE'),
            ({'asset_id':'GW-02'}, 'REPORT_ASSET_MISMATCH'),
            ({'model':'SIM-X'}, 'MODEL_MATCH_UNCONFIRMED'),
            ({'verified':False}, 'FIRMWARE_REPORT_UNVERIFIED'),
            ({'received_at':'2026-11-25T14:00:01Z'}, 'FIRMWARE_REPORT_UNAVAILABLE')]:
            with self.subTest(reason=reason):
                c = copy.deepcopy(self.c)
                e = c['firmware_evidence']
                if fields is None:
                    del e['report']
                else:
                    e['report'].update(fields)
                self.assert_open(c, reason)

    def test_notice_unavailable_and_wrong_advisory_block_ready_case(self):
        self.assert_open(dict(self.c, recorded_at='2026-11-25T09:59:59Z'), 'NOTICE_UNAVAILABLE')
        self.assert_open(dict(self.c, vuln_id='B-20'), 'NOTICE_ID_MISMATCH')

    def test_incomplete_exclusion_is_not_confirmation(self):
        self.ev['report']['installed_version'] = '4.5'
        for n in self.ev['notices']:
            n['exhaustive'] = False
        self.assert_open(self.c, 'NOTICE_SCOPE_INCOMPLETE')

    def test_confirmation_must_cover_current_notice_and_report(self):
        self.assert_open(self.c, 'FIRMWARE_CONFIRMATION_REQUIRED')
        for changes in [dict(notice_record_id='R3'), dict(report_record_id='R9'),
                        dict(received_at='2026-11-25T13:59:59Z'),
                        dict(received_at='2026-11-25T14:00:01Z')]:
            with self.subTest(changes=changes):
                self.ev['confirmation'] = dict(self.confirmation, **changes)
                self.assert_open(self.c, 'FIRMWARE_CONFIRMATION_REQUIRED')

    def test_confirmation_must_follow_report_and_observation(self):
        self.c['recorded_at'] = '2026-11-25T14:30:00Z'
        self.ev['report']['received_at'] = '2026-11-25T14:01:00Z'
        self.ev['confirmation'] = self.confirmation
        self.assert_open(self.c, 'FIRMWARE_CONFIRMATION_REQUIRED')

    def test_confirmed_is_distinct_from_authorised(self):
        self.ev['confirmation'] = self.confirmation
        self.c['change_authorised'] = False
        r = decide(self.c, self.policy)
        self.assertEqual(r['firmware_review']['confirmation_record_id'], 'R8')
        self.assertNotEqual(r['candidate_action'], 'PROPOSE_PATCH_IN_APPROVED_WINDOW')
        self.assertIn('CHANGE_NOT_YET_AUTHORISED', r['reason_codes'])
        self.assertFalse(r['operational_action_performed'])
        self.c['change_authorised'] = True
        r = decide(self.c, self.policy)
        self.assertEqual(r['candidate_action'], 'PROPOSE_PATCH_IN_APPROVED_WINDOW')
        self.assertFalse(r['operational_action_performed'])

    def test_show_age_without_guessing_expiry(self):
        r = decide(self.cases[-1], self.policy)
        review = r['firmware_review']
        self.assertEqual(review['observation_age_seconds'], 7800)
        self.assertEqual(review['scope'], 'VERSION_LISTED_IN_NOTICE')
        self.assertEqual(review['analyst_applicability'], 'unknown')
        rendered = markdown_comparison([self.cases[-1]], [r])
        self.assertIn('2h 10m 0s', rendered)
        self.assertIn('R6, R4', rendered)
        self.assertNotIn('expired', rendered.lower())

    def test_duplicate_confirmation_id_is_invalid(self):
        self.ev['confirmation'] = dict(self.confirmation, record_id='R4')
        with self.assertRaises(InputError):
            decide(self.c, self.policy)

    def test_exploitation_still_escalates(self):
        self.c['kev'] = True
        self.assert_open(self.c, 'URGENT_EXPERT_TRIAGE_FLAG_DESPITE_UNRESOLVED_CASE')

    def test_single_notice_cannot_bypass_missing_report(self):
        self.ev['notice'] = self.ev.pop('notices')[0].copy()
        self.ev['notice'].pop('supersedes')
        del self.ev['report']
        self.assert_open(self.c, 'FIRMWARE_REPORT_UNAVAILABLE')

    def test_entire_evidence_section_missing_overrides_readiness(self):
        del self.c['firmware_evidence']
        self.c['kev'] = True
        self.assert_open(self.c, 'FIRMWARE_EVIDENCE_MISSING')
        self.assert_open(self.c, 'URGENT_EXPERT_TRIAGE_FLAG_DESPITE_UNRESOLVED_CASE')
