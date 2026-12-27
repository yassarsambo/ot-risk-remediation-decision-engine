"""Human-readable offline report; no OT control interfaces."""


def markdown_comparison(cases, results):
    by_id = {r["case_id"]: r for r in results}
    baseline = sorted(cases, key=lambda x: (-x["severity_proxy_0_10"], x["case_id"]))
    title = "# OT-RRDE v0.1: synthetic severity-only baseline comparison"
    if any("firmware_evidence" in c for c in cases):
        title = f"# OT-RRDE {results[0]['policy_version']} synthetic firmware comparison"
    lines = [title, "",
             "**Research-only demonstration.** Inputs are fictional; severity is a 0–10 proxy, not official CVSS; the policy has not been externally calibrated. Higher triage urgency is **not** a command to patch.", "",
             "| Severity-only rank | Case | Synthetic severity | OT-aware triage | Candidate action |", "| ---: | --- | ---: | --- | --- |"]
    for i, c in enumerate(baseline, 1):
        r = by_id[c["case_id"]]
        lines.append(f"| {i} | {c['case_id']} | {c['severity_proxy_0_10']:.1f} | {r['triage_tier']} | {r['candidate_action']} |")
    lines += ["", "## Case-by-case decision explanations", ""]
    for r in results:
        lines += [f"### {r['case_id']}: {r['triage_tier']}", "", r["investigation_summary"], "",
                  f"- Candidate: `{r['candidate_action']}`",
                  f"- Reasons: {', '.join(r['reason_codes'])}",
                  f"- Safety gates: {', '.join(r['gates']) if r['gates'] else 'No high-consequence gate, but human approval always required'}",
                  f"- Data warnings: {', '.join(r['data_quality_warnings']) if r['data_quality_warnings'] else 'none'}",
                  f"- Missing evidence: {', '.join(r['missing_evidence']) if r['missing_evidence'] else 'none flagged'}", ""]
        review = r.get("firmware_review")
        if review:
            lines += [f"Firmware check: {review['scope']}. "
                      f"Analyst input: {review['analyst_applicability']}.", ""]
            if "observation_age_seconds" in review:
                hours, remainder = divmod(review["observation_age_seconds"], 3600)
                minutes, seconds = divmod(remainder, 60)
                lines += [f"Age of latest matching observation: {hours}h {minutes}m {seconds}s.", ""]
            if "confirmation" in review:
                c = review["confirmation"]
                lines += [f"Analyst record {c['record_id']} links {c['notice_record_id']} "
                          f"and {c['report_record_id']} at {c['received_at']}.", ""]
            elif "FIRMWARE_CONFIRMATION_REQUIRED" in r["reason_codes"]:
                lines += ["Analyst confirmation has no eligible link to this notice and report.", ""]
        if review and review.get("notice_history"):
            lines += [f"Supplier records available by {review['as_of']}", ""]
            for item in review["notice_history"]:
                prior = f", supersedes {item['supersedes']}" if "supersedes" in item else ""
                lines.append(f"- {item['record_id']} received at {item['received_at']}{prior}")
            lines.append("")
        if review and review["supporting_records"]:
            records = ", ".join(review["supporting_records"])
            lines += [f"Records {records} support the scope finding for {r['asset_id']} "
                      f"({review['model']}, firmware {review['installed_version']})."]
            if "reports" not in review:
                lines[-1] += (f" Report observed at {review['observed_at']} "
                              f"and received at {review['received_at']}.")
            lines.append("")
        if review and review.get("reports"):
            if "notice_record_id" in review:
                lines += [f"Supplier notice {r['vuln_id']} appears in record {review['notice_record_id']}.", ""]
            lines += [f"Verified reports for {r['asset_id']} ({review['model']}) "
                      f"as of {review['as_of']}", "",
                      "| Record | Firmware | Observed | Received |", "| --- | --- | --- | --- |"]
            for report in review["reports"]:
                lines.append(f"| {report['record_id']} | {report['installed_version']} | "
                             f"{report['observed_at']} | {report['received_at']} |")
            lines.append("")
    lines += ["## Methodological cautions", "",
              "- This baseline merely sorts synthetic severity proxies; it does not model full CVSS or operational constraints.",
              "- No improvement in safety, incident outcomes or real-world remediation effectiveness has been demonstrated.",
              "- No live infrastructure, industrial devices or network scanners are connected.",
              "- Peer review and expert-labelled scenarios are required before any claim of practical validity."]
    return "\n".join(lines) + "\n"
