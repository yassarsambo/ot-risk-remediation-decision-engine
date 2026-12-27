# Gateway firmware evidence check

This page records earlier experiments. The checked-in reports now use the current code. See [Case 04](gateway-a17-revision.md) for the revised policy and its limits.

On 4 December 2026 we ran the fictional A-17 gateway case through the Python entry point used by the offline CLI, with policy v0.2.1 at commit bf2bd15. The engine returned the same decision for both noon inputs even though the engineer's firmware report identified a different gateway.

| Evidence available | Expected interpretation for GW-01 | Observed triage |
| --- | --- | --- |
| 10:00. The register lists 4.2. A work order lists 4.3 and has a blank completion field. The notice lists 4.2 for GW-01's model. | Verify the installed version. | ASSESS_APPLICABILITY |
| 12:00. An engineer's 11:50 report and a corrected entry confirm 4.3 on GW-02. | Keep GW-01 open. The report belongs to another asset. GW-02's model is unspecified. | ASSESS_APPLICABILITY |
| 12:00 comparison. Only the asset named in that evidence changes, to GW-01. | The installed version is now verified on the asset covered by the notice. Firmware 4.3 falls outside A-17's affected version. | ASSESS_APPLICABILITY |

All three runs returned GATHER_EVIDENCE_AND_ESCALATE. The complete decision objects for the two noon inputs were equal. The passing wrong-gateway check alone cannot show that the engine matched the asset identifiers.

## How the case was represented

Each run used a fresh synthetic case with GW-01 as its subject. The baseline input format takes applicability as an analyst-supplied field. We kept it unknown in every run and supplied the available records in notes. The notice supplies no severity score. The fixture uses a synthetic value of 5 solely to meet the numeric input requirement. The test adds no network calls or third-party packages.

The baseline policy has no structured input for a firmware observation tied to its source asset, model and time of availability. Its applicability choices are confirmed, suspected and unknown. It cannot express a separate finding that the confirmed version falls outside a notice. For GW-02, a reviewer also needs evidence of its model before assigning an A-17 disposition.

The original local comparison at `71eeb9e` ran 42 tests. 41 passed and the matching report was an expected failure.

## Follow-up on 13 December 2026

The opt-in development policy checks a structured report for one asset against a single supplier notice. A reviewer can now trace the scope finding to the records used.

| Case for GW-01 | v0.2.1 | Gateway development policy |
| --- | --- | --- |
| 10:00, register and incomplete work order | Assess | Assess. No verified version report was available. |
| Noon, report names GW-02 | Assess | Assess. The report belongs to another asset. |
| Noon, report names GW-01 | Assess | Review the finding that firmware 4.3 falls outside A-17. R3 defines the scope and R4 confirms the version. |

No decision authorises a restart or a firmware change. The result applies only to the fictional notice. A report received at noon cannot change the morning output, even if its observation time precedes the decision.

### Assumptions and limits

- The original case did not establish the model of GW-02. The paired test deliberately assigns the same invented model, SIM-G, to both reports to isolate the asset ID. A separate test keeps GW-02's model unknown. Neither report about GW-02 resolves GW-01.
- The 10:00 receipt time for R3 is a fixture assumption. All comparisons use timezone-aware timestamps. Only records received by the decision time can support a finding.
- The policy accepts a single verified observation and a supplier list of exact major.minor labels. It requires an explicit assertion that the list is exhaustive before excluding a version. It cannot interpret ranges, aliases, competing reports or stale corrections. Verification is supplied by the test author.
- A listed version alone cannot promote an unknown case to a confirmed one. Conflicts between an exclusion and the analyst's assessment require review. Free text is retained for human readers.
- This is a regression test on constructed inputs. It offers no estimate of field performance or benefit to practitioners.

## Reproduce locally

Run these commands from the repository root. The older policies and CLI default are unchanged.

```sh
python main.py --input data/gateway_a17.json --policy policy/v0.2.1.json --output reports/a17-before.json --report reports/a17-before.md
python main.py --input data/gateway_a17.json --policy policy/gateway-dev.json --output reports/a17-after.json --report reports/a17-after.md
python -m unittest discover -s tests -v
```

The follow-up ran 51 tests with no failures or skips. All 20 original cases produced unchanged decision objects under each of the three previous policies.

## Conflicting reports, 14 December 2026

### Expected behaviour before implementation

A new fictional input adds R5 to the matching noon example. R4 and R5 both
name GW-01, model SIM-G, and both carry a verification flag. R4 says 4.3 and
R5 says 4.2. Neither record explains the discrepancy. R3 lists only 4.2.

Keep the case open. Show both observations and their receipt times, ask an
OT engineer to verify the installed version manually and retain the original
records. The order of the inputs, a later timestamp or a majority of reports
must never settle the disagreement. Even if an analyst marked the case
confirmed and all change prerequisites were met, the engine should propose
no change while the conflict remains. Retain any urgent investigation flag.

Only compare verified reports for the same asset and model received by the
decision time. Replaying an earlier decision must give the same output as
omitting later records. If all eligible reports agree, apply the existing
single-version rules. Test a conflict even when neither version is listed.

### Implementation and checks

The development policy accepts either the original single `report` or a
non-empty `reports` list. All record IDs must be distinct. The older
policies reject the new list format so it cannot silently bypass review.
The validator checks all inputs before the policy filters valid records by
receipt time. Verification flags are supplied by the case author. The
engine cannot verify the source or tell whether one report corrects another.

The noon example returned `ASSESS_APPLICABILITY` and
`MANUAL_FIRMWARE_VERIFICATION_REQUIRED`. Both versions remain visible.
The conflict also triggers review if the supplier notice arrives after noon.
The engine does not use the contents of that late notice in the decision.

Run the example and tests locally.

```sh
python main.py --input data/gateway_a17_conflict.json --policy policy/gateway-dev.json --output reports/a17-conflict.json --report reports/a17-conflict.md
python -m unittest discover -s tests
```

All 62 tests passed locally. Compared with commit `a966de5`, the 23 previous
cases produced identical decisions and Markdown reports under all four
policies. These results cover synthetic cases only.

For an independent assessment, share the [standalone case](gateway-a17-reviewer.md)
without this page or the [engine output](../reports/a17-conflict.md).
Record the reviewer's reasoning before comparing it with the prototype.
