# OT-RRDE 0.3.0-gateway-dev.3 synthetic firmware comparison

**Research-only demonstration.** Inputs are fictional; severity is a 0–10 proxy, not official CVSS; the policy has not been externally calibrated. Higher triage urgency is **not** a command to patch.

| Severity-only rank | Case | Synthetic severity | OT-aware triage | Candidate action |
| ---: | --- | ---: | --- | --- |
| 1 | gateway-A17-conflict | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |

## Case-by-case decision explanations

### gateway-A17-conflict: ASSESS_APPLICABILITY

Verified reports disagree on the installed firmware. Keep the case open for manual verification. No change is proposed.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: FIRMWARE_REPORT_CONFLICT, VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: MANUAL_FIRMWARE_VERIFICATION_REQUIRED
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: ask an OT engineer to verify the installed version and reconcile the reports, verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

Firmware check: FIRMWARE_REPORT_CONFLICT. Analyst input: unknown.

Supplier notice A-17 appears in record R3.

Verified reports for GW-01 (SIM-G) as of 2026-11-25T12:00:00Z

| Record | Firmware | Observed | Received |
| --- | --- | --- | --- |
| R4 | 4.3 | 2026-11-25T11:50:00Z | 2026-11-25T12:00:00Z |
| R5 | 4.2 | 2026-11-25T11:50:00Z | 2026-11-25T12:00:00Z |

## Methodological cautions

- This baseline merely sorts synthetic severity proxies; it does not model full CVSS or operational constraints.
- No improvement in safety, incident outcomes or real-world remediation effectiveness has been demonstrated.
- No live infrastructure, industrial devices or network scanners are connected.
- Peer review and expert-labelled scenarios are required before any claim of practical validity.
