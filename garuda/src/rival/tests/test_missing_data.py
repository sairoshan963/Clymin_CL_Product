#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — MISSING-DATA quarantine for multipacks (2026-07-23)

WHY THIS EXISTS
  The stage-6 review found multipacks driving false "only you" and inverted price deltas (Pepsi 750ml
  single ₹94 vs Coke 750ml pack-of-4 ₹155 = actually cheaper per bottle). Root: pack structure is
  encoded INCONSISTENTLY across the scrape — the same 12-pack appears as qty=60g×pack12 (units in
  pack_count), qty=840g×pack1 (units baked into the size), and qty=840g×pack2 (hybrid) — so per-unit
  size/price cannot be derived reliably. Roshan's call: single-vs-single & multi-vs-multi are the rules,
  but FIRST collect the data correctly; if the data isn't there, DON'T guess — quarantine to a
  'missing-data' bucket. data_reliable() gates it: only a clean SINGLE (pack_count==1, not multipack-
  flagged, no multipack phrase in the name, has size + positive price) is scored.

  data_reliable / is_multipack_name live in rival_paths.py (pure helpers) — import directly.

Run:  python3 garuda/src/rival/tests/test_missing_data.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rival_paths as RP


fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def rec(**kw):
    base = {"qty_ml_or_g": "60", "min_price": "14", "pack_count": "1", "is_multipack": "", "product_name": "Yippee Magic Masala Noodles"}
    base.update(kw)
    return base


print("RIVAL TEST · missing-data quarantine (multipacks)\n" + "=" * 50)

# RELIABLE — a clean single with size + price is scored.
check("clean single (pack 1, has size+price) is RELIABLE", RP.data_reliable(rec()))

# UNRELIABLE — every flavour of multipack / bulk / missing field is quarantined.
check("pack_count > 1 → missing-data", not RP.data_reliable(rec(pack_count="12")))
check("is_multipack flagged → missing-data", not RP.data_reliable(rec(is_multipack="true")))
check("name 'Pack of 2' → missing-data (hidden in name)",
      not RP.data_reliable(rec(product_name="Top Ramen Masala Noodles - Pack of 2")))
check("name '12 in 1' → missing-data (units baked into size)",
      not RP.data_reliable(rec(product_name="Yippee Magic Masala Noodles- 12 in 1", qty_ml_or_g="840")))
check("no price → missing-data", not RP.data_reliable(rec(min_price="")))
check("zero price → missing-data", not RP.data_reliable(rec(min_price="0")))
check("no size → missing-data", not RP.data_reliable(rec(qty_ml_or_g="")))

# is_multipack_name spot checks
check("is_multipack_name catches 'Pack of 4'", RP.is_multipack_name("7UP Lime Soft Drink - Pack of 4"))
check("is_multipack_name catches '4 in 1'", RP.is_multipack_name("Yippee Magic Masala Noodles- 4 in 1"))
check("is_multipack_name does NOT fire on a plain single",
      not RP.is_multipack_name("Maggi 2-Minute Masala Noodles 70 g"))

print("=" * 50)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — multipack missing-data quarantine locked")
