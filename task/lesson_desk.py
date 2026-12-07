#!/usr/bin/env python3
"""Operator lesson-sheet desk for the Solo-BingwuYear-11 resolution.

This is a task-local operator ledger (not part of the shipped service package).
It reads clip evidence from the service SQLite database and issues lesson
sheets under two governance rules from the task:

1. A lesson sheet may only cite record numbers resolvable in the current
   published index. A withdrawn/renumbered number that is absent at head is
   refused (archive void-and-resign path); a number that cannot be traced in
   ANY release is refused outright ("失效编号无法回查时课单拒绝继续引用").
2. The same request id + identical body is replayed from the receipt ledger
   and never creates a second sheet; the same request id with a different body
   is a conflict ("同一请求重试不新增课单").

Output mirrors the service CLI envelope: {"result": ..., "replayed": bool}.
Business refusals print {"error": {"code", "message"}} to stderr and exit 2.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile


def canon(value: dict) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def digest(value: dict) -> str:
    return hashlib.sha256(canon(value)).hexdigest()


def emit(payload: dict, stream=sys.stdout) -> None:
    stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


class DeskRefusal(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def open_db(path: str) -> sqlite3.Connection:
    if not Path(path).exists():
        raise DeskRefusal("operation_failed", f"Service database not found: {path}")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def head_version(db: sqlite3.Connection) -> int:
    return db.execute("SELECT COALESCE(MAX(version), 0) FROM activation_event").fetchone()[0]


def record_versions(db: sqlite3.Connection, record: str) -> list[int]:
    return [row[0] for row in db.execute(
        "SELECT DISTINCT version FROM published_record WHERE record=? ORDER BY version",
        (record,))]


def head_payloads(db: sqlite3.Connection, version: int) -> dict[str, str]:
    return {row["record"]: row["payload"]
            for row in db.execute(
                "SELECT record, payload FROM published_record WHERE version=?", (version,))}


def resolve_item(db, head, head_rows, item):
    record = item.get("record")
    if not isinstance(record, str) or not record:
        raise DeskRefusal("invalid_lesson_request", "each sheet item needs a record id")
    if record in head_rows:
        evidence = json.loads(head_rows[record])
        evidence["id"] = record
        return {"role": item.get("role", "practice"), "record": record,
                "resolution": "current_head", "evidence": evidence}
    history = record_versions(db, record)
    if history:
        raise DeskRefusal(
            "stale_clip_reference",
            f"Record {record!r} is absent from current release v{head} but traceable in "
            f"historical release(s) {history}; it is withdrawn/renumbered and the lesson "
            f"sheet must not keep citing it. Void the original sheet and re-sign under the "
            f"current number before issuing this sheet.")
    raise DeskRefusal(
        "unresolvable_clip_reference",
        f"Record {record!r} cannot be traced in any published release (失效编号无法回查); "
        f"the lesson sheet refuses to continue referencing it.")


def load_ledger(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"receipts": {}, "sheets": []}


def save_ledger(path: Path, ledger: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(ledger, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def sheet_id_for(ledger: dict, week: str, campus: str) -> str:
    campus_slug = campus.split("-", 1)[0].upper() if isinstance(campus, str) and campus else "CAMPUS"
    prefix = f"LS-{week.replace('-', '')}-{campus_slug}-"
    number = sum(1 for sheet in ledger["sheets"] if str(sheet.get("sheet_id", "")).startswith(prefix)) + 1
    return f"{prefix}{number:02d}"


def cmd_issue(args) -> int:
    request = json.loads(Path(args.input).read_text(encoding="utf-8"))
    request_id = request.get("request_id")
    if not isinstance(request_id, str) or not (1 <= len(request_id) <= 128):
        raise DeskRefusal("invalid_request_id", "request_id must be 1–128 characters")
    items = request.get("items")
    if not isinstance(items, list) or not items:
        raise DeskRefusal("invalid_lesson_request", "sheet requires at least one item")
    body_digest = digest(request)
    ledger_path = Path(args.ledger)
    ledger = load_ledger(ledger_path)

    previous = ledger["receipts"].get(request_id)
    if previous is not None:
        if previous["digest"] != body_digest:
            raise DeskRefusal("request_conflict",
                              "Request identifier was used for different lesson-sheet input")
        emit({"result": previous["response"], "replayed": True})
        return 0

    db = open_db(args.db)
    try:
        head = head_version(db)
        head_rows = head_payloads(db, head)
        resolved = [resolve_item(db, head, head_rows, item) for item in items]
    finally:
        db.close()

    sheet = {
        "sheet_id": sheet_id_for(ledger, request.get("week", "UNKNOWN"),
                                 request.get("campus", "unknown")),
        "request_id": request_id,
        "sheet": request.get("sheet"),
        "week": request.get("week"),
        "campus": request.get("campus"),
        "class_time": request.get("class_time"),
        "status": "issued",
        "head_version": head,
        "handling_basis": request.get("handling_basis"),
        "items": resolved,
    }
    for optional in ("voided_original_sheet", "deferred_resign", "note"):
        if optional in request:
            sheet[optional] = request[optional]
    ledger["sheets"].append(sheet)
    ledger["receipts"][request_id] = {"digest": body_digest, "response": sheet}
    save_ledger(ledger_path, ledger)
    emit({"result": sheet, "replayed": False})
    return 0


def cmd_lineage(args) -> int:
    db = open_db(args.db)
    try:
        head = head_version(db)
        head_rows = head_payloads(db, head)

        def describe(record: str):
            versions = record_versions(db, record)
            payload_sha = None
            payload_text = None
            if versions:
                payload_text = db.execute(
                    "SELECT payload FROM published_record WHERE record=? ORDER BY version LIMIT 1",
                    (record,)).fetchone()[0]
                payload_sha = hashlib.sha256(payload_text.encode("utf-8")).hexdigest()
            return {"id": record, "head_present": record in head_rows,
                    "history_versions": versions, "payload_sha256": payload_sha}

        old = describe(args.old)
        new = describe(args.new)
        identical = bool(old["payload_sha256"] and new["payload_sha256"]
                        and old["payload_sha256"] == new["payload_sha256"])
        emit({"head_version": head, "old_number": old, "new_number": new,
              "content_payload_identical": identical})
        return 0
    finally:
        db.close()


def cmd_count(args) -> int:
    ledger = load_ledger(Path(args.ledger))
    emit({"sheets": len(ledger["sheets"]), "receipts": len(ledger["receipts"]),
          "sheet_ids": [sheet["sheet_id"] for sheet in ledger["sheets"]]})
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Task lesson-sheet operator desk")
    sub = parser.add_subparsers(dest="command", required=True)
    issue = sub.add_parser("issue")
    issue.add_argument("--db", required=True)
    issue.add_argument("--ledger", required=True)
    issue.add_argument("--input", required=True)
    issue.set_defaults(func=cmd_issue)
    lineage = sub.add_parser("lineage")
    lineage.add_argument("--db", required=True)
    lineage.add_argument("--old", required=True)
    lineage.add_argument("--new", required=True)
    lineage.set_defaults(func=cmd_lineage)
    count = sub.add_parser("count")
    count.add_argument("--ledger", required=True)
    count.set_defaults(func=cmd_count)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except DeskRefusal as exc:
        emit({"error": {"code": exc.code, "message": exc.message}}, sys.stderr)
        return 2
    except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
        emit({"error": {"code": "operation_failed", "message": str(exc)}}, sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
