# Case 04 | What changed when the supplier revised A-17?

**OT-RRDE · Research note · 27 December 2026 · Synthetic data only**

The last observation of GW-01 showed firmware 4.3 at 11:50. Its later state was unverified. The supplier changed the list of affected versions. In this exercise that change was enough to reopen the assessment. It gave no authority to restart the gateway or install an update.

## Decision record

The following notes are an illustrative AI-assisted assessment written with both stages visible. They are separate from the measured Python outputs below. Independent practitioner scoring remains pending.

**25 November 2026, 12:00 GMT.** R3 is the supplier’s complete list for SIM-G, received at 10:00. It names only 4.2. R4, received at noon, confirms that GW-01 was running 4.3 at 11:50. Record GW-01 as outside the scope of this version of A-17 and refer the finding for review. Keep both records. Reassess if the supplier changes the notice or the installed version changes.

**14:00 GMT addendum.** R6 supersedes R3 and adds 4.3. The last verified version on GW-01 now matches the revised list. Reopen the case and retain the noon assessment unchanged. Ask the OT engineer to check whether the installation has changed since 11:50 and review the supplier’s remediation guidance. Ask operations how a display interruption would affect the operator. No severity, exploitation evidence or patch readiness information was provided. No restart or firmware change is proposed. A firmware change requires the asset owner’s approval.

## What the offline prototype returned

All times are GMT on the fictional case date. This is a separate scenario from the conflicting reports exercise. R4 is the only version report here. R6 and the 14:00 receipt time were created for this test. The simulator uses 5 as a required numeric placeholder. The notice gave no severity score.

| Snapshot | Notice supplied | Observed result |
| --- | --- | --- |
| 12:00 original | R3 lists 4.2 | Outside scope. Review the finding. |
| 14:00 time control | R3 still lists 4.2 | Outside scope. Time alone made no difference. |
| 14:00 reissue control | Alternative R6 still lists 4.2 | Outside scope. A new record alone made no difference. |
| 14:00 revised notice | R6 lists 4.2 and 4.3 | Listed version. Gather evidence and escalate for applicability review. |
| 13:59:59 early replacement test | Only R6 supplied, one second before receipt | Notice unavailable. Changing its version list had no effect. |

The reissue control is a separate hypothetical run. It never coexists with the actual revision. The early replacement test deliberately omits R3 to expose what happens if the original is overwritten. In the real chronology of this exercise, R3 was still available at 13:59:59.

The revised input triggered `VERSION_LISTED_IN_NOTICE`. The analyst’s applicability field stayed `unknown` throughout, so the policy returned `ASSESS_APPLICABILITY`. A scope match and an analyst’s confirmation are separate fields. None of the five runs proposed or performed an operational change.

## What changed in the development build

A first version required a person to select one notice per snapshot. The revised output also omitted the source IDs for a listed version. This development build retains both IDs and accepts a history of revisions. The [history fixture](../data/gateway_notice_history.json) supplies R6 and R3 together, in reverse order. At noon and at 13:59:59 the software selects R3 and R4. At 14:00 it selects R6 and R4. The last observation is 2 hours and 10 minutes old. The example gives no expiry threshold.

The gateway policy requires structured firmware evidence. Missing evidence keeps the case open even if readiness flags are positive. A listed version still needs an analyst confirmation that names the active notice and a verified report. The confirmation must arrive by the decision time and no earlier than the linked records. Authorisation remains a separate input. The program cannot authenticate those assertions.

## Reproduce locally

Use Python 3.12 and the repository root. Select a fresh database path for a new run.

```sh
python3 -m unittest discover -s tests
python3 scripts/evaluate_benchmark.py
python3 main.py --input data/gateway_a17_revision.json --policy policy/gateway-dev.json --output reports/a17-revision.json --report reports/a17-revision.md
python3 main.py --input data/gateway_notice_history.json --policy policy/gateway-dev.json --output reports/a17-history.json --report reports/a17-history.md
python3 review_journal.py case04-demo.db data/gateway_notice_history.json policy/gateway-dev.json
```

[Single-notice cases](../data/gateway_a17_revision.json) · [Comparison](../reports/a17-revision.md) · [History report](../reports/a17-history.md) · [Journal tests](../tests/test_review_journal.py)

## Evidence and limits

- The journal links successive decisions for an asset and advisory. Through its append function it rejects backdating, removal of earlier notices and reuse of a record ID for changed evidence in the same series. Corrections need new IDs. Each append commits independently. Direct database edits remain possible.
- A revision must name its immediate predecessor in `supersedes`. Supply one complete chain, with distinct receipt times. Ambiguous or incomplete chains require manual review. Structural checks cover the full packet, including future records. Only eligible records enter the firmware comparison. Supply other fields, including free text, as known at the decision time.
- The policy uses exact major.minor versions. It cannot verify the installed firmware, authenticate changes, evaluate version ranges or infer which conflicting report is correct. These synthetic tests cannot establish operational effectiveness.
- A separate two-stage model exercise used the [reviewer prompts](gateway-a17-revision-reviewer.md). It recognised the change and recommended retaining the earlier note. It described the gateway as affected while acknowledging that the current installation was unverified. One run cannot establish comparative performance.

## Practitioner review

Share only the two prompts, in order. Ask the reviewer to assess each stage before showing the next record. Check whether the response uses only the evidence available at noon, recognises the new scope, keeps the earlier note and separates investigation from change approval. Record disagreements and ask what would justify confirming the current installation.
