# OT-RRDE 0.3.0-gateway-dev.3 synthetic firmware comparison

**Research-only demonstration.** Inputs are fictional; severity is a 0–10 proxy, not official CVSS; the policy has not been externally calibrated. Higher triage urgency is **not** a command to patch.

| Severity-only rank | Case | Synthetic severity | OT-aware triage | Candidate action |
| ---: | --- | ---: | --- | --- |
| 1 | A17-early-replacement | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |
| 2 | A17-noon | 5.0 | OUTSIDE_NOTICE_SCOPE | REVIEW_SCOPE_FINDING |
| 3 | A17-reissued | 5.0 | OUTSIDE_NOTICE_SCOPE | REVIEW_SCOPE_FINDING |
| 4 | A17-revised | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |
| 5 | A17-unchanged | 5.0 | OUTSIDE_NOTICE_SCOPE | REVIEW_SCOPE_FINDING |

## Case-by-case decision explanations

### A17-noon: OUTSIDE_NOTICE_SCOPE

Verified version falls outside this notice. Review the finding. No change is proposed.

- Candidate: `REVIEW_SCOPE_FINDING`
- Reasons: VERSION_OUTSIDE_NOTICE_SCOPE, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: none flagged

Firmware check: VERSION_OUTSIDE_NOTICE_SCOPE. Analyst input: unknown.

Age of latest matching observation: 0h 10m 0s.

Records R3, R4 support the scope finding for GW-01 (SIM-G, firmware 4.3). Report observed at 2026-11-25T11:50:00Z and received at 2026-11-25T12:00:00Z.

### A17-unchanged: OUTSIDE_NOTICE_SCOPE

Verified version falls outside this notice. Review the finding. No change is proposed.

- Candidate: `REVIEW_SCOPE_FINDING`
- Reasons: VERSION_OUTSIDE_NOTICE_SCOPE, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: none flagged

Firmware check: VERSION_OUTSIDE_NOTICE_SCOPE. Analyst input: unknown.

Age of latest matching observation: 2h 10m 0s.

Records R3, R4 support the scope finding for GW-01 (SIM-G, firmware 4.3). Report observed at 2026-11-25T11:50:00Z and received at 2026-11-25T12:00:00Z.

### A17-reissued: OUTSIDE_NOTICE_SCOPE

Verified version falls outside this notice. Review the finding. No change is proposed.

- Candidate: `REVIEW_SCOPE_FINDING`
- Reasons: VERSION_OUTSIDE_NOTICE_SCOPE, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: none flagged

Firmware check: VERSION_OUTSIDE_NOTICE_SCOPE. Analyst input: unknown.

Age of latest matching observation: 2h 10m 0s.

Records R6, R4 support the scope finding for GW-01 (SIM-G, firmware 4.3). Report observed at 2026-11-25T11:50:00Z and received at 2026-11-25T12:00:00Z.

### A17-revised: ASSESS_APPLICABILITY

The notice lists the last verified firmware version. Check the current installation and confirm applicability before planning a change.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: VERSION_LISTED_IN_NOTICE, VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

Firmware check: VERSION_LISTED_IN_NOTICE. Analyst input: unknown.

Age of latest matching observation: 2h 10m 0s.

Records R6, R4 support the scope finding for GW-01 (SIM-G, firmware 4.3). Report observed at 2026-11-25T11:50:00Z and received at 2026-11-25T12:00:00Z.

### A17-early-replacement: ASSESS_APPLICABILITY

Affected component not confirmed; verify applicability before operational remediation planning.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: NOTICE_UNAVAILABLE, VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

Firmware check: NOTICE_UNAVAILABLE. Analyst input: unknown.

## Methodological cautions

- This baseline merely sorts synthetic severity proxies; it does not model full CVSS or operational constraints.
- No improvement in safety, incident outcomes or real-world remediation effectiveness has been demonstrated.
- No live infrastructure, industrial devices or network scanners are connected.
- Peer review and expert-labelled scenarios are required before any claim of practical validity.
