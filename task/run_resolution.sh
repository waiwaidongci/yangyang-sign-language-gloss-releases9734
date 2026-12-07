#!/usr/bin/env bash
# Solo-BingwuYear-11 — East renumbered demo clip / this-week lesson resolution.
# Runs the real service CLI against a fresh task database, then exercises the
# task-local lesson-sheet desk (reference refusal + idempotent issuance).
set -u

ROOT=/workspace
DB="$ROOT/state/lesson-week.sqlite3"
TASK="$ROOT/task"
LOG="$TASK/transcript.log"
LEDGER="$TASK/lesson-sheet-ledger.json"
PYTHON="${PYTHON:-python3}"

cd "$ROOT" || exit 1
mkdir -p "$ROOT/state" "$TASK/requests" "$TASK/inputs"
rm -f "$DB" "$DB-wal" "$DB-shm" "$LEDGER"
: > "$LOG"

step() {
  local title="$1"; shift
  {
    echo
    echo "========================================================================"
    echo "STEP: $title"
    echo "ARGS: $*"
    echo "UTC: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "------------------------------------------------------------------------"
    "$@"
    local rc=$?
    echo "------------------------------------------------------------------------"
    echo "EXIT: $rc"
  } >> "$LOG" 2>&1
  printf 'done: %s (see %s)\n' "$title" "$LOG"
}

CLI=("$PYTHON" -m service --db "$DB")
DESK=("$PYTHON" "$TASK/lesson_desk.py")

# --- 1. Seed the East ledger from the supplied reusable fixture -------------
step "1 stage original East ledger (fixtures/campus-gloss-clips.json)" \
  "${CLI[@]}" stage-gloss-clips --input "$ROOT/fixtures/campus-gloss-clips.json"

step "2 publish initial index v1" \
  "${CLI[@]}" publish-gloss-index --json '{"packet":"first-issue","expected_version":0,"reason":"East week ledger initial publication"}'

step "3 locate the original East confirmed demo (old number neutral-turn) at v1" \
  "${CLI[@]}" locate-gloss-segment --input "$TASK/inputs/locate-east-neutral.json"

step "4 capture the original East query case at v1 (for historical replay)" \
  "${CLI[@]}" capture-learning-query --input "$TASK/inputs/capture-original-case.json"

step "5 locate the other verified clip (side-turn) that can cover this week" \
  "${CLI[@]}" locate-gloss-segment --input "$TASK/inputs/locate-backup-side.json"

# --- 2. Source correction: old number withdrawn, same content under new id ---
step "6 stage source correction packet (withdraw neutral-turn + put new number)" \
  "${CLI[@]}" stage-gloss-clips --input "$TASK/inputs/correction-renumber.json"

step "7 publish correction as v2" \
  "${CLI[@]}" publish-gloss-index --json '{"packet":"east-renumber-20261207","expected_version":1,"reason":"Source correction: East confirmed demo renumbered, content unchanged"}'

step "8 publication difference v1 -> v2" \
  "${CLI[@]}" compare-publications --json '{"previous":1,"version":2}'

step "9 browse published records at historical v1 (old number still replayable)" \
  "${CLI[@]}" browse-publication --json '{"version":1,"limit":20}'

step "10 browse published records at current head v2" \
  "${CLI[@]}" browse-publication --json '{"version":2,"limit":20}'

step "11 locate East neutral query after renumber (expect new number, exact)" \
  "${CLI[@]}" locate-gloss-segment --input "$TASK/inputs/locate-east-neutral.json"

step "12 replay captured original case (v1 view vs live v2)" \
  "${CLI[@]}" replay-observation --json '{"case":"east-demo-neutral-original"}'

step "13 prove old/new normalized content payloads are identical" \
  "${DESK[@]}" lineage --db "$DB" --old neutral-turn --new east-greeting-neutral-02

# --- 3. Native reference-integrity gate of the service ----------------------
# Note: flag-evidence resolves records across ALL immutable releases, so the
# renumbered old id neutral-turn is still traceable at v1 (not a 404). The
# hard native refusal is reserved for a number that exists in NO release.
step "14 service refuses a number traceable in no release (404 record_unknown)" \
  "${CLI[@]}" flag-evidence --json '{"incident":"week-sheet-dead-ref","record":"east-legacy-demo-000","effect":"warn","cause":"Lesson sheet reference check for untraceable number","expected_incident_sequence":0}'

step "15 old renumbered id remains traceable in immutable v1 (audit/回查), shown by v1 browse in step 9 and lineage in step 13" \
  "$PYTHON" -c "print('see steps 9, 12 and 13: neutral-turn history_versions=[1]; sheet citation at head is gated by lesson_desk in step 16')"

# --- 4. Lesson-sheet desk: refusal + idempotency ----------------------------
step "16 sheet request A: cite old withdrawn number (course-group shortcut) -> refuse" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-continue-old.json"

step "17 sheet request A retried unchanged -> same refusal, no sheet" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-continue-old.json"

step "18 sheet request B: cite number untraceable in any release -> refuse" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-dead-unresolvable.json"

step "19 sheet request B retried unchanged -> same refusal, no sheet" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-dead-unresolvable.json"

step "20 sheet request C: compliant this-week sheet citing verified side-turn -> issued" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-this-week-backup.json"

step "21 sheet request C retried with same request id and body -> replayed, no new sheet" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-this-week-backup.json"

step "22 sheet request C id reused with different body -> request_conflict" \
  "${DESK[@]}" issue --db "$DB" --ledger "$LEDGER" --input "$TASK/requests/sheet-this-week-backup-conflict.json"

step "23 ledger counts (expect sheets=1 receipts=1)" \
  "${DESK[@]}" count --ledger "$LEDGER"

step "24 persisted lesson-sheet ledger" \
  "$PYTHON" -m json.tool "$LEDGER"

step "25 machine verification of the expected end state" \
  "$PYTHON" "$TASK/verify_run.py" --db "$DB" --ledger "$LEDGER"

step "26 source rejection report: the East same-description clip with inverted timecode is quarantined (not a verified backup)" \
  "${CLI[@]}" show-source-rejections --json '{"packet":"first-issue"}'

echo "RUNNER COMPLETE; transcript: $LOG"
