"""Deterministic, human-reviewed OT remediation decision-support policy."""
from .validator import InputError, evidence_time, firmware_reports, notices_as_of, validate_case

READY_FIELDS = ("patch_available", "vendor_approved", "patch_tested", "maintenance_window_approved", "rollback_tested")
FIELD_REASON = {
    "patch_available": "PATCH_NOT_CONFIRMED_AVAILABLE",
    "vendor_approved": "VENDOR_APPROVAL_MISSING",
    "patch_tested": "NO_PATCH_TEST",
    "maintenance_window_approved": "NO_MAINTENANCE_WINDOW",
    "rollback_tested": "NO_TESTED_ROLLBACK",
}


def _availability_assurance(case, policy):
    """Additional v0.2 assurance gates; disabled for v0.1 policy reproduction."""
    if not policy.get("availability_gate_enabled", False):
        return [], [], [], True
    if case["availability_consequence"] not in policy["availability_review_categories"]:
        return [], [], [], True

    gates = ["OPERATIONAL_AVAILABILITY_REVIEW_REQUIRED"]
    reasons = ["HIGH_AVAILABILITY_CONSEQUENCE"]
    missing = []
    impact_review = case.get("availability_impact_review_approved", "unknown")
    if impact_review is True:
        reasons.append("AVAILABILITY_IMPACT_REVIEW_RECORDED")
    else:
        reasons.append("AVAILABILITY_IMPACT_REVIEW_PENDING")
        missing.append("record authorised operational availability-impact review")

    redundancy = case["redundancy_verified"]
    if redundancy is True:
        reasons.append("REDUNDANCY_VERIFIED_IN_SYNTHETIC_INPUT")
        redundancy_ready = True
    elif redundancy is False:
        gates.append("NON_REDUNDANT_SERVICE_CONTINGENCY_REQUIRED")
        reasons.append("NON_REDUNDANT_SERVICE")
        if case.get("downtime_contingency_approved", "unknown") is True:
            reasons.append("DOWNTIME_CONTINGENCY_APPROVED_IN_SYNTHETIC_INPUT")
            redundancy_ready = True
        else:
            reasons.append("DOWNTIME_CONTINGENCY_NOT_APPROVED")
            missing.append("approve documented downtime contingency for nonredundant service")
            redundancy_ready = False
    else:
        gates.append("REDUNDANCY_STATUS_VERIFICATION_REQUIRED")
        reasons.append("REDUNDANCY_STATUS_UNVERIFIED")
        missing.append("verify redundancy status and contingency requirements")
        redundancy_ready = False

    # An approved contingency supports a known nonredundant design, but cannot
    # substitute for verifying an UNKNOWN redundancy state.
    return gates, reasons, missing, impact_review is True and redundancy_ready


def _review_controls(case, policy):
    """Examine synthetic evidence assertions; never infer real-world efficacy."""
    if not policy.get("control_evidence_enabled", False):
        return None
    from datetime import date, datetime

    recorded = datetime.fromisoformat(case["recorded_at"].replace("Z", "+00:00")).date()
    credited, uncredited = [], []
    max_age = policy["control_evidence_max_age_days"]
    for control in case["compensating_controls"]:
        reason = None
        if control["effectiveness"] != "verified":
            reason = "CONTROL_EFFECTIVENESS_NOT_VERIFIED"
        elif control.get("attack_path_relevance") != "relevant":
            reason = "CONTROL_ATTACK_PATH_RELEVANCE_NOT_ESTABLISHED"
        elif control.get("control_type") not in ("network_isolation", "access_control", "monitoring", "other"):
            reason = "CONTROL_TYPE_UNSPECIFIED"
        elif not control.get("verification_as_of"):
            reason = "CONTROL_EVIDENCE_DATE_MISSING"
        else:
            verified_at = date.fromisoformat(control["verification_as_of"])
            age = (recorded - verified_at).days
            if age < 0:
                reason = "CONTROL_EVIDENCE_FUTURE_DATED"
            elif age > max_age:
                reason = "CONTROL_EVIDENCE_STALE_RESEARCH_HEURISTIC"
        item = {"name": control["name"], "control_type": control.get("control_type", "unknown")}
        if reason:
            uncredited.append({**item, "reason": reason})
        else:
            credited.append(item)
    return {
        "credited": credited,
        "not_credited": uncredited,
        "isolation_record_supported": any(c["control_type"] == "network_isolation" for c in credited),
        "caveat": "Credits only consistent assertions in synthetic inputs, not independently validated real controls.",
    }


def _review_firmware(case):
    """Compare exact versions available for this asset at the decision time."""
    evidence = case["firmware_evidence"]
    cutoff = evidence_time(case["recorded_at"])
    review = {"supporting_records": [], "as_of": case["recorded_at"]}
    if "notices" in evidence:
        history = notices_as_of(evidence, cutoff)
        review["notice_history"] = [
            {key: n[key] for key in ("record_id", "received_at", "supersedes") if key in n}
            for n in history
        ]
        notice = history[-1] if history else None
    else:
        notice = evidence["notice"]
    notice_available = notice is not None and evidence_time(notice["received_at"]) <= cutoff
    model = evidence["asset_model"]
    reports = [r for r in firmware_reports(evidence) if evidence_time(r["received_at"]) <= cutoff]
    same_asset = [r for r in reports if r["asset_id"] == case["asset_id"]]
    same_model = [r for r in same_asset if r["model"] == model]
    verified = sorted((r for r in same_model if r["verified"]), key=lambda r: r["record_id"])
    known_asset = case["asset_id"].lower() != "unknown"
    known_model = model.lower() != "unknown"
    # Conflicting observations are grounds for review independently of notice scope.
    if known_asset and known_model and len(verified) > 1:
        review.update(model=model, reports=[r.copy() for r in verified])
        if notice_available and notice["vuln_id"] == case["vuln_id"] and notice["model"] == model:
            review["notice_record_id"] = notice["record_id"]
        if len({r["installed_version"] for r in verified}) > 1:
            return review, "FIRMWARE_REPORT_CONFLICT"
    if not notice_available:
        return review, "NOTICE_UNAVAILABLE"
    if not reports:
        return review, "FIRMWARE_REPORT_UNAVAILABLE"
    if not known_asset or not same_asset:
        return review, "REPORT_ASSET_MISMATCH"
    if case["vuln_id"].lower() == "unknown" or notice["vuln_id"] != case["vuln_id"]:
        return review, "NOTICE_ID_MISMATCH"
    if not known_model or model != notice["model"] or not same_model:
        return review, "MODEL_MATCH_UNCONFIRMED"
    if not verified:
        return review, "FIRMWARE_REPORT_UNVERIFIED"
    version = verified[0]["installed_version"]
    listed = version in notice["affected_versions"]
    if not listed:
        if not notice["exhaustive"]:
            return review, "NOTICE_SCOPE_INCOMPLETE"
        if case["applicability"] != "unknown":
            return review, "ANALYST_ASSESSMENT_CONFLICT"
    review.update(supporting_records=[notice["record_id"]] + [r["record_id"] for r in verified],
                  model=model, installed_version=version)
    latest = max(verified, key=lambda r: evidence_time(r["observed_at"]))
    review["observation_age_seconds"] = int((cutoff - evidence_time(latest["observed_at"])).total_seconds())
    confirmation = evidence.get("confirmation")
    if listed and case["applicability"] == "confirmed" and confirmation:
        received = evidence_time(confirmation["received_at"])
        if (notice["record_id"] == confirmation["notice_record_id"]
                and evidence_time(notice["received_at"]) <= received <= cutoff
                and any(r["record_id"] == confirmation["report_record_id"]
                        and evidence_time(r["received_at"]) <= received for r in verified)):
            review["confirmation_record_id"] = confirmation["record_id"]
            review["confirmation"] = confirmation.copy()
    if len(verified) == 1:
        review.update(observed_at=verified[0]["observed_at"], received_at=verified[0]["received_at"])
    return review, "VERSION_LISTED_IN_NOTICE" if listed else "VERSION_OUTSIDE_NOTICE_SCOPE"


def decide(case, policy):
    warnings = validate_case(case)
    reasons, missing, gates = [], [], []
    control_review = _review_controls(case, policy)
    critical_safety = case["safety_consequence"] in policy["critical_safety_categories"]
    if critical_safety:
        gates.append("ENGINEERING_SAFETY_REVIEW_REQUIRED")
        reasons.append("HIGH_SAFETY_CONSEQUENCE")
    availability_gates, availability_reasons, availability_missing, availability_ready = _availability_assurance(case, policy)
    gates.extend(availability_gates)
    reasons.extend(availability_reasons)
    missing.extend(availability_missing)
    if control_review:
        for item in control_review["not_credited"]:
            reasons.append(item["reason"])
        if control_review["not_credited"]:
            missing.append("check compensating-control scope, supporting tests, and verification dates")
        if control_review["credited"]:
            reasons.append("CONTROL_EVIDENCE_ASSERTION_PASSES_SYNTHETIC_CHECKS")
        # Credited controls are never used to decrease triage urgency.
    isolated_claim_unsubstantiated = bool(
        control_review is not None
        and case["reachability"] == "isolated_verified"
        and not control_review["isolation_record_supported"]
    )
    if isolated_claim_unsubstantiated:
        reasons.append("ISOLATION_ASSERTION_UNSUPPORTED_BY_CONTROL_EVIDENCE")
        missing.append("substantiate network isolation for the stated attack path")
    exploited = case["kev"] is True or case["active_exploitation_reported"] is True
    reachable = case["reachability"] in policy["known_reachable_paths"]
    context_missing = (case["safety_consequence"] == "unknown" or
                       case["availability_consequence"] == "unknown" or
                       case["reachability"] == "unknown" or
                       not case["reachability_verified"] or
                       isolated_claim_unsubstantiated)
    firmware_review = finding = None
    if policy.get("firmware_review_enabled"):
        if "firmware_evidence" in case:
            firmware_review, finding = _review_firmware(case)
        else:
            finding = "FIRMWARE_EVIDENCE_MISSING"
            firmware_review = {"supporting_records": [], "as_of": case["recorded_at"]}
            missing.append("provide a supplier notice and verified firmware report")
        reasons.append(finding)
        firmware_review.update(scope=finding, analyst_applicability=case["applicability"])
        if (finding == "VERSION_LISTED_IN_NOTICE" and case["applicability"] == "confirmed"
                and "confirmation_record_id" not in firmware_review):
            reasons.append("FIRMWARE_CONFIRMATION_REQUIRED")
            missing.append("link the analyst confirmation to the active notice and a verified report")
    elif "confirmation" in case.get("firmware_evidence", {}):
        raise InputError("firmware confirmation requires a policy with firmware review enabled")
    elif "notices" in case.get("firmware_evidence", {}):
        raise InputError("notice histories require a policy with firmware review enabled")
    elif "reports" in case.get("firmware_evidence", {}):
        raise InputError("firmware reports require a policy with firmware review enabled")
    if finding == "FIRMWARE_REPORT_CONFLICT":
        gates.append("MANUAL_FIRMWARE_VERIFICATION_REQUIRED")
        missing.append("ask an OT engineer to verify the installed version and reconcile the reports")
    if finding == "VERSION_OUTSIDE_NOTICE_SCOPE":
        tier = "OUTSIDE_NOTICE_SCOPE"
    elif case["applicability"] != "confirmed" or (
            firmware_review is not None and "confirmation_record_id" not in firmware_review):
        tier = "ASSESS_APPLICABILITY"
        reasons.append("VULNERABILITY_APPLICABILITY_UNCONFIRMED")
        missing.append("verify vulnerable component, version and asset applicability")
    elif context_missing:
        tier = "NEEDS_CONTEXT_REVIEW"
        reasons.append("CRITICAL_OPERATIONAL_CONTEXT_INCOMPLETE")
    elif exploited and reachable:
        tier = "P1"
        reasons.append("EXPLOITED_VULNERABILITY_WITH_VERIFIED_PATH")
    elif (case["severity_proxy_0_10"] >= policy["synthetic_severity_p1"] and
          case["epss_probability"] is not None and
          case["epss_probability"] >= policy["epss_threshold"] and
          case["reachability"] in ("internet", "enterprise_path")):
        tier = "P1"
        reasons.append("SEVERE_EXPOSED_HIGH_EPSS_PROXY")
    elif (exploited and case["reachability"] == "isolated_verified"):
        tier = "P2"
        reasons.append("EXPLOITED_BUT_VERIFIED_ISOLATION")
    elif (case["epss_probability"] is not None and
          case["epss_probability"] >= policy["epss_threshold"] and reachable):
        tier = "P2"
        reasons.append("EPSS_THRESHOLD_AND_REACHABLE")
    elif (case["severity_proxy_0_10"] >= policy["synthetic_severity_p2"] and critical_safety):
        tier = "P2"
        reasons.append("HIGH_SYNTHETIC_SEVERITY_SAFETY_CONSEQUENCE")
    elif (case["severity_proxy_0_10"] >= policy["synthetic_severity_p1"] and reachable):
        tier = "P2"
        reasons.append("SEVERE_AND_REACHABLE")
    else:
        tier = "P3"
        reasons.append("COMPLETE_CASE_SCHEDULED_ASSESSMENT")

    if exploited:
        reasons.append("CONFIRMED_EXPLOITATION_INDICATOR_IN_SYNTHETIC_INPUT")
        if tier in ("ASSESS_APPLICABILITY", "NEEDS_CONTEXT_REVIEW"):
            reasons.append("URGENT_EXPERT_TRIAGE_FLAG_DESPITE_UNRESOLVED_CASE")
    if tier != "OUTSIDE_NOTICE_SCOPE":
        if not case["reachability_verified"]:
            missing.append("verify actual network reachability or isolation")
        if case["safety_consequence"] == "unknown":
            missing.append("OT safety consequence assessment")
        if case["availability_consequence"] == "unknown":
            missing.append("OT availability consequence assessment")
        if case["epss_probability"] is None:
            missing.append("dated EPSS source value (if applicable)")
    if tier == "OUTSIDE_NOTICE_SCOPE":
        action = "REVIEW_SCOPE_FINDING"
    elif tier in ("ASSESS_APPLICABILITY", "NEEDS_CONTEXT_REVIEW"):
        action = "GATHER_EVIDENCE_AND_ESCALATE"
        reasons.append("NO_OPERATIONAL_CHANGE_WITH_MISSING_FACTS")
    elif (all(case.get(k) is True for k in READY_FIELDS) and availability_ready
          and (firmware_review is None or case["change_authorised"])):
        action = "PROPOSE_PATCH_IN_APPROVED_WINDOW"
        reasons.append("ALL_PATCH_READINESS_GATES_SUPPORTED_IN_SYNTHETIC_RECORD")
    else:
        action = "PLAN_CONTROLLED_MITIGATION_AND_PATCH_REVIEW"
        if firmware_review is not None and not case["change_authorised"]:
            gates.append("CHANGE_AUTHORISATION_REQUIRED")
            missing.append("obtain recorded change authorisation")
        if not availability_ready:
            reasons.append("AVAILABILITY_ASSURANCE_BLOCKS_PATCH_PROPOSAL")
        for k in READY_FIELDS:
            if case.get(k) is not True:
                reasons.append(FIELD_REASON[k])
                missing.append(f"confirm {k.replace('_', ' ')}")
        reasons.append("MITIGATION_OPTIONS_REQUIRE_ENGINEERING_FEASIBILITY_REVIEW")

    approvals = ["OT asset owner", "change manager"]
    if critical_safety or case["safety_consequence"] == "unknown":
        approvals.insert(1, "safety engineer")
    if availability_gates:
        approvals.insert(1, "OT operations engineer")
    if case["change_authorised"] is True:
        reasons.append("EXISTING_CHANGE_AUTHORISATION_RECORDED_NOT_EXECUTED")
    else:
        reasons.append("CHANGE_NOT_YET_AUTHORISED")
    if control_review is not None and control_review["not_credited"]:
        warnings.append("CONTROL_EVIDENCE_UNCONFIRMED_FOR_STATED_ATTACK_PATH")
    confidence = "limited" if warnings or tier in ("ASSESS_APPLICABILITY", "NEEDS_CONTEXT_REVIEW") else "moderate"
    outcome = {
        "case_id": case["case_id"], "policy_version": policy["policy_version"],
        "triage_tier": tier, "investigation_summary": _summary(tier, finding),
        "candidate_action": action, "gates": gates, "reason_codes": reasons,
        "missing_evidence": missing, "data_quality_warnings": warnings,
        "human_approvals_required": approvals, "confidence": confidence,
        "confidence_meaning": "completeness of fictional inputs, NOT statistical correctness",
        "source_data_classification": "synthetic", "decision_generated_at": "simulation-only",
        "asset_id": case["asset_id"], "vuln_id": case["vuln_id"],
        "input_signals": {"severity_proxy_0_10": case["severity_proxy_0_10"],
                          "epss_probability": case["epss_probability"],
                          "kev": case["kev"], "active_exploitation_reported": case["active_exploitation_reported"],
                          "reachability": case["reachability"], "reachability_verified": case["reachability_verified"],
                          "safety_consequence": case["safety_consequence"],
                          "patch_ready_fields": {k: case[k] for k in READY_FIELDS}},
        "operational_action_performed": False,
    }
    if policy.get("availability_gate_enabled", False):
        outcome["input_signals"].update({
            "availability_consequence": case["availability_consequence"],
            "redundancy_verified": case["redundancy_verified"],
            "availability_impact_review_approved": case.get("availability_impact_review_approved", "unknown"),
            "downtime_contingency_approved": case.get("downtime_contingency_approved", "unknown"),
        })
    if control_review is not None:
        outcome["control_assessment"] = control_review
    if firmware_review:
        outcome["firmware_review"] = firmware_review
    return outcome


def _summary(tier, finding):
    if finding == "FIRMWARE_REPORT_CONFLICT":
        return ("Verified reports disagree on the installed firmware. Keep the case open "
                "for manual verification. No change is proposed.")
    if finding == "VERSION_LISTED_IN_NOTICE" and tier == "ASSESS_APPLICABILITY":
        return ("The notice lists the last verified firmware version. "
                "Check the current installation and confirm applicability before planning a change.")
    if tier == "OUTSIDE_NOTICE_SCOPE":
        return "Verified version falls outside this notice. Review the finding. No change is proposed."
    if tier == "ASSESS_APPLICABILITY":
        return "Affected component not confirmed; verify applicability before operational remediation planning."
    if tier == "NEEDS_CONTEXT_REVIEW":
        return "Critical exposure or operational impact evidence is incomplete; request expert triage."
    if tier == "P1":
        return "Immediate human triage is proposed; this does not authorise an immediate patch."
    if tier == "P2":
        return "Prompt expert assessment is proposed, subject to operational constraints and safety approval."
    return "Scheduled expert assessment is proposed from complete synthetic input signals."
