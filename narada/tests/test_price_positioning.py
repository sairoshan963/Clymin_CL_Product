#!/usr/bin/env python3
"""
REGRESSION TESTS for the Competitive Price Positioning audit lessons (2026-07-12; formerly "UC1").
Each past bug is LOCKED here so a future change that re-breaks it fails loudly — for THIS category or any
future one. Thresholds live in narada-veda/uc_rules.json.
Run: python3 tests/test_price_positioning.py
"""
import sys, os, csv
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from uc_guards import audit_all, rules

import glob
BASE = os.path.join(os.path.dirname(__file__), "..", "..", "narada-intel")
# DYNAMIC: cover EVERY category that has a UC1 output (so a new category is auto-tested — no hardcoded list)
CATS = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(BASE, "*", "UC1_PRICE_BENCHMARK.csv")))
FAIL = 0
for cat in CATS:
    p = os.path.join(BASE, cat, "UC1_PRICE_BENCHMARK.csv")
    if not os.path.exists(p):
        print(f"  ⚠️  {cat}: no UC1_PRICE_BENCHMARK output — skip"); continue
    rows = list(csv.DictReader(open(p)))
    res = audit_all(rows)
    for name, viols in res.items():
        if viols:
            FAIL += len(viols)
            print(f"  ❌ {cat} [{name}]: {len(viols)} violation(s)")
            for v in viols[:4]: print(f"       {v}")
        else:
            print(f"  ✅ {cat} [{name}]: clean")

# audit #1 lesson (explicit anchor): no row shown 'in line' whose NAMED rival is actually beyond the in-line band
inl = rules()["in_line_pct"]
print(f"  (guards: reconcile→pct matches named rival · intra_row_spread≤{rules()['intra_row_spread_max']}× · "
      f"cohort spread≤{rules()['group_spread_max']}× · in_line=±{inl}%)")
print("=== ✅ ALL PRICE-POSITIONING GUARD TESTS PASS ===" if not FAIL else f"=== ❌ {FAIL} VIOLATIONS ===")
sys.exit(1 if FAIL else 0)
