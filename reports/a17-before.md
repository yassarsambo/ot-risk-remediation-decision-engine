# OT-RRDE 0.2.1 synthetic firmware comparison

**Research-only demonstration.** Inputs are fictional; severity is a 0–10 proxy, not official CVSS; the policy has not been externally calibrated. Higher triage urgency is **not** a command to patch.

| Severity-only rank | Case | Synthetic severity | OT-aware triage | Candidate action |
| ---: | --- | ---: | --- | --- |
| 1 | gateway-A17-matching | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |
| 2 | gateway-A17-morning | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |
| 3 | gateway-A17-other | 5.0 | ASSESS_APPLICABILITY | GATHER_EVIDENCE_AND_ESCALATE |

## Case-by-case decision explanations

### gateway-A17-morning: ASSESS_APPLICABILITY

Affected component not confirmed; verify applicability before operational remediation planning.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

### gateway-A17-other: ASSESS_APPLICABILITY

Affected component not confirmed; verify applicability before operational remediation planning.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

### gateway-A17-matching: ASSESS_APPLICABILITY

Affected component not confirmed; verify applicability before operational remediation planning.

- Candidate: `GATHER_EVIDENCE_AND_ESCALATE`
- Reasons: VULNERABILITY_APPLICABILITY_UNCONFIRMED, NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS, CHANGE_NOT_YET_AUTHORISED
- Safety gates: No high-consequence gate, but human approval always required
- Data warnings: EPSS_NOT_PROVIDED_OR_UNKNOWN, THREAT_DATA_DATE_MISSING, EXPLOITATION_INTELLIGENCE_INCOMPLETE
- Missing evidence: verify vulnerable component, version and asset applicability, verify actual network reachability or isolation, OT safety consequence assessment, OT availability consequence assessment, dated EPSS source value (if applicable)

## Methodological cautions

- This baseline merely sorts synthetic severity proxies; it does not model full CVSS or operational constraints.
- No improvement in safety, incident outcomes or real-world remediation effectiveness has been demonstrated.
- No live infrastructure, industrial devices or network scanners are connected.
- Peer review and expert-labelled scenarios are required before any claim of practical validity.
