"""Optional local journal for offline synthetic reviews. Never connects to a device."""
import argparse
import copy
import json
import sqlite3
from pathlib import Path
from src.decision_engine import decide
from src.validator import InputError, evidence_time, firmware_reports, validate_case

BUILD = "case04-review-3"


def snapshot(case):
    """Keep time-filtered firmware evidence. Other fields must already be as-of inputs."""
    validate_case(case)
    data = copy.deepcopy(case)
    ev = data.get("firmware_evidence", {})
    if "notices" not in ev:
        raise InputError("journal requires the explicit notices list")
    cutoff = evidence_time(data["recorded_at"])
    for key in ("notices", "reports"):
        if key in ev:
            ev[key] = [r for r in ev[key] if evidence_time(r["received_at"]) <= cutoff]
            if not ev[key] and key == "reports":
                del ev[key]
    if not ev["notices"]:
        raise InputError("journal requires at least one available notice")
    for key in ("confirmation", "report"):
        if key in ev and evidence_time(ev[key]["received_at"]) > cutoff:
            del ev[key]
    return data


def records(evidence):
    """A record ID identifies one piece of evidence within an asset and advisory."""
    for notice in evidence["notices"]:
        yield notice["record_id"], ("notice", notice)
    for report in firmware_reports(evidence):
        yield report["record_id"], ("report", report)
    if "confirmation" in evidence:
        confirmation = evidence["confirmation"]
        yield confirmation["record_id"], ("confirmation", confirmation)


def append_review(db, case, policy):
    """Append only through this API. The file itself is not tamper-proof."""
    data = snapshot(case)
    result = decide(data, policy)
    if result != decide(case, policy):
        raise InputError("snapshot differs from the original assessment")
    asset, issue = data["asset_id"], data["vuln_id"]
    dump = lambda obj: json.dumps(obj, sort_keys=True, allow_nan=False)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY, asset TEXT, issue TEXT, cutoff TEXT,
            previous_id INTEGER REFERENCES reviews(id), build TEXT,
            snapshot TEXT, policy TEXT, result TEXT)""")
        row = db.execute("""SELECT id, cutoff, snapshot FROM reviews
            WHERE asset=? AND issue=? ORDER BY id DESC LIMIT 1""", (asset, issue)).fetchone()
        if row:
            if evidence_time(data["recorded_at"]) <= evidence_time(row[1]):
                raise InputError("this journal accepts only later decisions for the same asset and notice")
            old = json.loads(row[2])["firmware_evidence"]
            current = data["firmware_evidence"]
            if (old["asset_model"] != current["asset_model"] or
                    any(n not in current["notices"] for n in old["notices"])):
                raise InputError("supply the unchanged earlier notices and the same asset model")
            # Check the entire series, even when an intervening entry omitted a report.
            incoming = dict(records(current))
            snapshots = db.execute("SELECT snapshot FROM reviews WHERE asset=? AND issue=?",
                                   (asset, issue))
            for (saved,) in snapshots:
                for key, previous in records(json.loads(saved)["firmware_evidence"]):
                    if key in incoming and incoming[key] != previous:
                        raise InputError("changed evidence requires a new record ID")
        entry = db.execute("""INSERT INTO reviews
            (asset,issue,cutoff,previous_id,build,snapshot,policy,result) VALUES (?,?,?,?,?,?,?,?)""",
            (asset, issue, data["recorded_at"], row[0] if row else None,
             BUILD, dump(data), dump(policy), dump(result)))
        return entry.lastrowid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("input", type=Path)
    parser.add_argument("policy", type=Path)
    args = parser.parse_args()
    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    cases = json.loads(args.input.read_text(encoding="utf-8"))["cases"]
    db = sqlite3.connect(args.database)
    try:
        for case in cases:
            print(case["case_id"], append_review(db, case, policy))
    finally:
        db.close()


if __name__ == "__main__":
    main()
