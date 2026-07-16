#!/usr/bin/env bash
# Garuda · regenerate all LIVE use cases on the CURRENT master DB (Phase 2 of the UC refresh).
# Uses only the authoritative producers (skips deprecated uc1_benchmark/uc1_segmented). Reads the DB
# (GARUDA_USE_DB=1 default). Default categories = the 5 originals; pass category names to override.
#
#   ./garuda/src/run_usecases.sh                          # 5 original categories
#   ./garuda/src/run_usecases.sh oil-ghee dairy           # specific categories (once UC-onboarded)
set -uo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
CATS="${*:-cold-drinks-juices biscuits chips-namkeen chocolates tea-coffee}"
# authoritative live UC producers (UC1=price_positioning; uc1_benchmark is DEPRECATED and excluded)
UCS="uc_price_positioning uc2_parity uc4_discount uc5_mrp uc7_shelf uc10_whitespace uc11_availability uc_packsize uc_platform_coverage"
for c in $CATS; do
  echo "━━━ $c ━━━"
  for u in $UCS; do
    out=$(GARUDA_CATEGORY="$c" $PY garuda/src/"$u".py 2>&1 | tail -1)
    echo "  [$u] ${out:0:80}"
  done
done
echo
echo "━━━ SMOKE ALARM: output health check (fails loud if anything is empty/inconsistent) ━━━"
$PY garuda/src/healthcheck.py
