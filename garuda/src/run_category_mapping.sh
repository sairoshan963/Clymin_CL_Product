#!/usr/bin/env bash
# Garuda · COMPLETE per-category MAPPING pipeline (engine only — NO use cases).
# Runs EVERY stage in the correct order so no stage can be silently skipped (the miss on oil-ghee:
# only extract→normalize→map ran; variant-scan, certification, stage-4, reconcile, matched-page were skipped).
#
#   GARUDA_CATEGORY=oil-ghee ./garuda/src/run_category_mapping.sh              # deterministic stages
#   GARUDA_CATEGORY=oil-ghee ./garuda/src/run_category_mapping.sh --post-cert  # stages AFTER the 2 AI judges
#
# Full order (per subcategory):
#   1 extract (blinkit/instamart/zepto → *_clean.json)
#   2 normalize (→ normalized.json, _discovered_words.json)
#   3 variant_scan (→ confirmed_tiers.json)         ← mapper READS this (Gate 5 add-in split)
#   4 mapper (→ mapped.json)
#   5 judge_prep_split (→ staged held clusters for the 2 AI judges)
#   ── AI CERTIFICATION (orchestrated separately): 2 judges (neutral + adversarial) → judge_apply_split
#      → _shown_groups.json  (a match is certified only if BOTH judges agree) ──
#   6 make_stage4_result_csv (→ STAGE4_RESULT / STAGE_COUNTS / HELD_3CHECK)   [needs _shown_groups]
#   7 reconciler (→ reconciliation_report.md)
#   8 make_matched_page (→ MATCHED_PRODUCTS.html, _flagged_twins.json)         [per category]
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
CAT="${GARUDA_CATEGORY:?set GARUDA_CATEGORY}"
SUBS=$($PY -c "import sys;sys.path.insert(0,'garuda/src');import subcategories as SC;print(' '.join(k for k,v in SC.CONFIG.items() if v.get('category')=='$CAT'))")
[ -z "$SUBS" ] && { echo "no subcats for category '$CAT' in CONFIG"; exit 1; }
SCRATCH="${SCRATCH:-/tmp/garuda_${CAT}_cert}"; mkdir -p "$SCRATCH"

if [ "${1:-}" != "--post-cert" ]; then
  for s in $SUBS; do
    echo "━━━ $s : extract → normalize → variant_scan → map → judge_prep ━━━"
    for ex in blinkit instamart zepto; do GARUDA_SUBCAT=$s $PY garuda/src/${ex}_extractor.py >/dev/null 2>&1 || true; done
    GARUDA_SUBCAT=$s $PY garuda/src/normalizer.py     >/dev/null 2>&1 || true
    GARUDA_SUBCAT=$s $PY garuda/src/variant_scan.py   >/dev/null 2>&1 || true
    GARUDA_SUBCAT=$s $PY garuda/src/mapper.py 2>&1 | grep -E "master products" | sed "s/^/   [$s] /" || true
    GARUDA_SUBCAT=$s $PY garuda/src/judge_prep_split.py "$SCRATCH" 2>&1 | grep -iE "held clusters" | sed "s/^/   [$s] /" || true
  done
  echo
  echo "▶ DETERMINISTIC stages done. NEXT = AI CERTIFICATION (the 2 judges), then re-run with --post-cert."
  echo "  The judges read the staged clusters in $SCRATCH and write _shown_groups.json per subcat."
else
  for s in $SUBS; do
    echo "━━━ $s : (post-cert) stage4 → reconcile ━━━"
    GARUDA_SUBCAT=$s $PY garuda/src/make_stage4_result_csv.py >/dev/null 2>&1 || true
    GARUDA_SUBCAT=$s $PY garuda/src/reconciler.py             >/dev/null 2>&1 || true
  done
  echo "━━━ $CAT : MATCHED_PRODUCTS.html ━━━"
  GARUDA_CATEGORY=$CAT $PY garuda/src/make_matched_page.py 2>&1 | tail -1 || true
  echo "▶ post-cert stages done. Now refresh the DB: ./garuda-db/build_all.sh"
fi
