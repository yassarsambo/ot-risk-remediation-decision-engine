"""Synthetic case validation. No external libraries or network access."""
from datetime import date, datetime
import math
import re

TRISTATE = (True, False, "unknown")
SAFETY = {"none", "moderate", "major", "catastrophic", "unknown"}
AVAILABILITY = {"low", "medium", "high", "critical", "unknown"}
REACHABILITY = {"internet", "enterprise_path", "controlled_path", "isolated_verified", "unknown"}
APPLICABILITY = {"confirmed", "suspected", "unknown"}
ZONES = {"ot_control", "ot_dmz", "enterprise", "unknown"}

REQUIRED_STRINGS = ("case_id", "asset_id", "asset_type", "vuln_id", "data_classification", "notes", "recorded_at")
TRISTATE_FIELDS = ("redundancy_verified", "kev", "active_exploitation_reported", "patch_available", "vendor_approved", "patch_tested", "maintenance_window_approved", "rollback_tested")
OPTIONAL_TRISTATE_FIELDS = ("availability_impact_review_approved", "downtime_contingency_approved")


class InputError(ValueError):
    """Raised when a case cannot be safely interpreted."""


def validate_case(case):
    """Return warnings and required human evidence. Reject malformed types and values."""
    if not isinstance(case, dict):
        raise InputError("case must be a JSON object")
    for field in REQUIRED_STRINGS:
        if not isinstance(case.get(field), str) or not case[field].strip():
            raise InputError(f"{field}: expected nonempty string")
    if case["data_classification"] != "synthetic":
        raise InputError("v0.1 accepts synthetic data only")
    try:
        datetime.fromisoformat(case["recorded_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise InputError("recorded_at: invalid ISO timestamp") from exc
    for name, choices in (("safety_consequence", SAFETY), ("availability_consequence", AVAILABILITY),
                          ("applicability", APPLICABILITY), ("reachability", REACHABILITY), ("zone", ZONES)):
        if case.get(name) not in choices:
            raise InputError(f"{name}: invalid or missing value")
    for name in TRISTATE_FIELDS:
        if case.get(name) not in TRISTATE or (isinstance(case.get(name), int) and not isinstance(case.get(name), bool)):
            raise InputError(f"{name}: expected true, false or 'unknown'")
    for name in OPTIONAL_TRISTATE_FIELDS:
        if name in case and (case[name] not in TRISTATE or
                             (isinstance(case[name], int) and not isinstance(case[name], bool))):
            raise InputError(f"{name}: expected true, false or 'unknown'")
    if type(case.get("reachability_verified")) is not bool:
        raise InputError("reachability_verified: expected boolean")
    if type(case.get("change_authorised")) is not bool:
        raise InputError("change_authorised: expected boolean")
    sev = case.get("severity_proxy_0_10")
    if type(sev) not in (int, float) or not math.isfinite(sev) or not 0 <= sev <= 10:
        raise InputError("severity_proxy_0_10: expected finite number in [0,10]")
    epss = case.get("epss_probability")
    if epss is not None and (type(epss) not in (int, float) or not math.isfinite(epss) or not 0 <= epss <= 1):
        raise InputError("epss_probability: expected null or finite number in [0,1]")
    controls = case.get("compensating_controls")
    if not isinstance(controls, list):
        raise InputError("compensating_controls: expected list")
    for i, control in enumerate(controls):
        if not isinstance(control, dict) or control.get("effectiveness") not in ("verified", "claimed", "unknown"):
            raise InputError(f"compensating_controls[{i}]: invalid effectiveness")
        for field in ("name", "evidence"):
            if not isinstance(control.get(field), str) or not control[field].strip():
                raise InputError(f"compensating_controls[{i}].{field}: expected nonempty string")
        if "attack_path_relevance" in control and control["attack_path_relevance"] not in ("relevant", "irrelevant", "unknown"):
            raise InputError(f"compensating_controls[{i}].attack_path_relevance: invalid value")
        if "control_type" in control and control["control_type"] not in ("network_isolation", "access_control", "monitoring", "other"):
            raise InputError(f"compensating_controls[{i}].control_type: invalid value")
        if "verification_as_of" in control:
            try:
                date.fromisoformat(control["verification_as_of"])
            except (ValueError, TypeError) as exc:
                raise InputError(f"compensating_controls[{i}].verification_as_of: invalid ISO date") from exc
    if "firmware_evidence" in case:
        _validate_firmware(case)
    warnings = []
    if epss is None:
        warnings.append("EPSS_NOT_PROVIDED_OR_UNKNOWN")
    dt = case.get("threat_data_as_of")
    if dt is None:
        warnings.append("THREAT_DATA_DATE_MISSING")
    else:
        try:
            d = date.fromisoformat(dt)
            recorded = datetime.fromisoformat(case["recorded_at"].replace("Z", "+00:00")).date()
            if (recorded - d).days > 30:
                warnings.append("THREAT_DATA_OLDER_THAN_30_DAYS_RESEARCH_HEURISTIC")
            elif (recorded - d).days < 0:
                warnings.append("THREAT_DATA_DATE_AFTER_RECORDING")
        except (ValueError, TypeError) as exc:
            raise InputError("threat_data_as_of: expected ISO date or null") from exc
    if any(c["effectiveness"] != "verified" for c in controls):
        warnings.append("UNVERIFIED_COMPENSATING_CONTROL_CLAIMS")
    if case["reachability"] == "isolated_verified" and not case["reachability_verified"]:
        warnings.append("ISOLATION_NOT_VERIFIED")
    if case["kev"] == "unknown" or case["active_exploitation_reported"] == "unknown":
        warnings.append("EXPLOITATION_INTELLIGENCE_INCOMPLETE")
    return warnings


def validate_dataset(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("cases"), list) or not raw["cases"]:
        raise InputError("dataset must be an object with a nonempty cases list")
    seen = set()
    for case in raw["cases"]:
        validate_case(case)
        ident = case["case_id"]
        if ident in seen:
            raise InputError(f"duplicate case_id: {ident}")
        seen.add(ident)
    return raw["cases"]


# The synthetic gateway experiment accepts canonical major.minor labels only.
def _version(value):
    return isinstance(value, str) and re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value)


def evidence_time(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-5][0-9])", value):
        raise InputError("expected a whole-second timestamp with time zone")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InputError("firmware evidence requires timestamps with time zones") from exc


def _record(obj, strings, flags=(), optional=()):
    if not isinstance(obj, dict) or set(obj).difference(strings, flags, optional):
        raise InputError("invalid firmware evidence fields")
    for field in strings:
        val = obj.get(field)
        if not isinstance(val, str) or not val.strip() or val != val.strip():
            raise InputError(f"firmware evidence: invalid {field}")
    for field in flags:
        if type(obj.get(field)) is not bool:
            raise InputError(f"firmware evidence: expected boolean {field}")


def firmware_reports(evidence):
    """Preserve the original optional single-report format."""
    if "reports" in evidence:
        reports = evidence["reports"]
        if "report" in evidence or not isinstance(reports, list) or not reports:
            raise InputError("provide either a single report or a nonempty reports list")
        return reports
    return [evidence["report"]] if "report" in evidence else []


def notices_as_of(evidence, cutoff):
    """Validate a single linear history, considering only revisions received by cutoff."""
    available = sorted((n for n in evidence["notices"] if evidence_time(n["received_at"]) <= cutoff),
                       key=lambda n: evidence_time(n["received_at"]))
    previous = None
    for notice in available:
        if previous is None:
            if "supersedes" in notice:
                raise InputError("first available notice requires its missing predecessor")
        elif (notice.get("supersedes") != previous["record_id"]
              or notice["vuln_id"] != previous["vuln_id"]
              or notice["model"] != previous["model"]
              or evidence_time(notice["received_at"]) == evidence_time(previous["received_at"])):
            raise InputError("ambiguous or inconsistent supplier notice history")
        previous = notice
    return available


def _validate_firmware(case):
    cutoff = evidence_time(case["recorded_at"])
    evidence = case["firmware_evidence"]
    _record(evidence, ("asset_model",), optional=("notice", "notices", "report", "reports", "confirmation"))
    history = "notices" in evidence
    notices = evidence["notices"] if history else [evidence.get("notice")]
    if (history and "notice" in evidence) or not isinstance(notices, list) or not notices:
        raise InputError("provide a single notice or a nonempty notices list")
    seen = set()
    for notice in notices:
        fields = ("record_id", "vuln_id", "model", "received_at")
        if history and isinstance(notice, dict) and "supersedes" in notice:
            fields += ("supersedes",)
        _record(notice, fields, ("exhaustive",), ("affected_versions",))
        evidence_time(notice["received_at"])
        versions = notice.get("affected_versions")
        if not isinstance(versions, list) or not versions or not all(map(_version, versions)):
            raise InputError("expected a nonempty list of exact major.minor versions")
        if notice["record_id"] in seen:
            raise InputError("supplier notices require distinct record IDs")
        seen.add(notice["record_id"])
    if history:
        notices_as_of(evidence, cutoff)
    for report in firmware_reports(evidence):
        _record(report, ("record_id", "asset_id", "model", "installed_version",
                         "observed_at", "received_at"), ("verified",))
        if report["record_id"] in seen:
            raise InputError("notice and firmware reports require distinct record IDs")
        seen.add(report["record_id"])
        if not _version(report["installed_version"]):
            raise InputError("expected an exact major.minor installed version")
        if evidence_time(report["observed_at"]) > evidence_time(report["received_at"]):
            raise InputError("report received before observation")
    if "confirmation" in evidence:
        confirmation = evidence["confirmation"]
        _record(confirmation, ("record_id", "notice_record_id", "report_record_id", "received_at"))
        evidence_time(confirmation["received_at"])
        if confirmation["record_id"] in seen:
            raise InputError("confirmation requires a distinct record ID")
