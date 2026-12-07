#!/usr/bin/env python3
"""Assert the Solo-BingwuYear-11 resolution end state after run_resolution.sh."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def fail(message: str) -> None:
    print(json.dumps({"verified": False, "mismatch": message}, ensure_ascii=False))
    raise SystemExit(1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--ledger", required=True)
    args = parser.parse_args()

    db = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    head = db.execute("SELECT COALESCE(MAX(version), 0) FROM activation_event").fetchone()[0]
    if head != 2:
        fail(f"expected head publication v2 after correction, got v{head}")

    def versions(record):
        return [r[0] for r in db.execute(
            "SELECT DISTINCT version FROM published_record WHERE record=? ORDER BY version", (record,))]

    def payload_sha(record, version=None):
        if version is None:
            row = db.execute(
                "SELECT payload FROM published_record WHERE record=? ORDER BY version LIMIT 1",
                (record,)).fetchone()
        else:
            row = db.execute(
                "SELECT payload FROM published_record WHERE record=? AND version=?",
                (record, version)).fetchone()
        return hashlib.sha256(row["payload"].encode("utf-8")).hexdigest() if row else None

    old_versions = versions("neutral-turn")
    new_versions = versions("east-greeting-neutral-02")
    if old_versions != [1]:
        fail(f"old number neutral-turn should survive only in immutable v1, got {old_versions}")
    if new_versions != [2]:
        fail(f"new number should be published at v2 only, got {new_versions}")
    old_hash = payload_sha("neutral-turn", 1)
    new_hash = payload_sha("east-greeting-neutral-02", 2)
    if not old_hash or old_hash != new_hash:
        fail(f"renumbered content payload must be identical: old={old_hash} new={new_hash}")

    audit_actions = [r[0] for r in db.execute("SELECT action FROM service_audit ORDER BY sequence")]
    # Failed business calls (e.g. the 404 flag-evidence on a ghost number) roll
    # back their audit row by the service's transaction contract.
    for required in ("stage-gloss-clips", "publish-gloss-index", "compare-publications",
                     "browse-publication", "locate-gloss-segment", "capture-learning-query",
                     "replay-observation"):
        if required not in audit_actions:
            fail(f"audit trail missing action {required}: {audit_actions}")
    flag_audits = [a for a in audit_actions if a == "flag-evidence"]
    if flag_audits:
        fail(f"the expected 404 flag-evidence attempt must leave no audit row, got {flag_audits}")

    ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    sheets = ledger["sheets"]
    receipts = ledger["receipts"]
    if len(sheets) != 1:
        fail(f"exactly one lesson sheet must exist, got {len(sheets)}: "
             f"{[s['sheet_id'] for s in sheets]}")
    sheet = sheets[0]
    if sheet["sheet_id"] != "LS-2026W50-EAST-01":
        fail(f"unexpected sheet id {sheet['sheet_id']}")
    if sheet["status"] != "issued" or sheet["head_version"] != 2:
        fail(f"sheet not issued against head v2: {sheet['status']} v{sheet['head_version']}")
    cited = [item["record"] for item in sheet["items"]]
    if cited != ["side-turn"]:
        fail(f"this week sheet must cite only verified backup side-turn, got {cited}")
    if sheet["voided_original_sheet"]["status"] != "voided_pending_resign":
        fail("original sheet must be recorded voided pending re-sign")
    if sheet["deferred_resign"]["new_record"] != "east-greeting-neutral-02":
        fail("next-week re-sign must target the new number")
    if set(receipts) != {"LSREQ-20261208-AM-EAST-BACKUP"}:
        fail(f"only the successful request keeps a receipt; refusals must not, got {set(receipts)}")

    print(json.dumps({
        "verified": True,
        "head_version": head,
        "content_payload_sha256": old_hash,
        "old_number_history_versions": old_versions,
        "new_number_versions": new_versions,
        "sheets": [sheet["sheet_id"]],
        "receipts": sorted(receipts),
        "audit_actions": audit_actions,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
