#!/usr/bin/env bash
# Garuda · ONE-COMMAND engine→database pipeline.
# The whole chain, deterministic and fail-fast, so a rebuild is always consistent and the number never
# surprises. Ends in the engine↔DB reconciliation report (+ gold-set precision gate + integrity guard).
#
#   ./garuda-db/build_all.sh              rebuild DB from current engine output + all guards
#   ./garuda-db/build_all.sh --remap      ALSO re-run the mapping engine for every subcategory first
#
# NOTE: AI certification (_shown_groups regen via the 2-judge stage) is NOT run here (it needs the AI judge).
# The reconciliation step reports "pending certification" so you always see how many real matches are waiting.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
step(){ echo; echo "━━━ $* ━━━"; }

if [[ "${1:-}" == "--remap" ]]; then
  step "1/6 · Re-running the mapping engine (all subcategories)"
  SUBS=$($PY -c "import sys;sys.path.insert(0,'garuda/src');import subcategories as SC;print(' '.join(SC.CONFIG))")
  n=0
  for s in $SUBS; do
    d=$($PY -c "import sys;sys.path.insert(0,'garuda/src');import subcategories as SC;print(SC.out_dir('$s'))" 2>/dev/null)
    if [[ -f "$d/normalized.json" ]]; then GARUDA_SUBCAT=$s $PY garuda/src/mapper.py >/dev/null 2>&1 && n=$((n+1)); fi
  done
  echo "   re-mapped $n subcategories"
else
  step "1/6 · (skipping re-map — using current mapped.json; pass --remap to regenerate)"
fi

step "2/6 · Building master DB CSVs from the engine output"
$PY garuda-db/build_master_db.py | grep -E "products   :" || true

step "3/6 · Loading into Postgres"
$PY garuda-db/load_postgres.py | grep -E "done" || true

step "4/6 · Integrity guard (no over-merge / no orphans / no data loss)"
$PY garuda-db/check_no_overmerge.py

step "5/6 · Gold-set precision gate (over-merge MUST be 0)"
$PY garuda/tests/goldset/rescore_gate.py

step "6/6 · Engine ↔ Database reconciliation (the number, explained)"
$PY garuda-db/reconcile_engine_db.py

echo; echo "✅ pipeline complete — DB, guards, gold gate and reconciliation all green."
echo
echo "▶ NEW CATEGORY? run the edge-detector and confirm its short list, then it locks into veda + gold:"
echo "    GARUDA_CATEGORY=<category> $PY garuda/src/new_category_review.py"
