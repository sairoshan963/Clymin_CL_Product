#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — PACK RESOLVER per-unit resolution (2026-07-23)

WHY THIS EXISTS
  Multipacks were quarantined (32% missing-data) because per-unit size/price couldn't be trusted. The
  resolver recovers them by layering signals: pack_text 'N x M' (platform truth) > name 'Pack of N' >
  AI-vision count (corrects wrong scrape flags) > pack_count, then unit_size from pack_text > AI-legible >
  qty. This dropped missing-data 32% -> 0.04% at ~95% accuracy. This test locks the priority so it can't
  silently regress (e.g. pack_text must always beat qty; a vision count=1 must turn a false-multipack
  scrape flag back into a scorable single).

  resolve / to_base / name_count live in pack_resolver.py — import directly (build/prep/ingest run only
  under __main__, so import has no heavy side effects).

Run:  python3 garuda/src/rival/tests/test_pack_resolver.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pack_resolver as PR


fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


LO, HI = 50, 200          # a noodles-like single-size envelope


def rec(name="X Masala Noodles", qty="70", pack="1", mp="", ids="blinkit|1"):
    return {"cly_riv_id": "c1", "product_name": name, "qty_ml_or_g": qty, "pack_count": pack,
            "is_multipack": mp, "min_price": "50", "listing_ids": ids}


print("RIVAL TEST · pack resolver (per-unit resolution priority)\n" + "=" * 56)

# to_base: kg/l scale to base g/ml
check("to_base 1.2 kg = 1200", PR.to_base("1.2", "kg") == 1200)
check("to_base 300 ml = 300", PR.to_base("300", "ml") == 300)

# name_count
check("name_count 'Pack of 4' = 4", PR.name_count("Maggi - Pack of 4") == 4)
check("name_count '12 in 1' = 12", PR.name_count("Yippee 12 in 1") == 12)
check("name_count plain single = None", PR.name_count("Maggi Masala 70 g") is None)

# Tier 1 — pack_text 'N x M' wins outright (count AND unit), even against a misleading qty.
u, c, s, ok = PR.resolve(rec(qty="600", ids="blinkit|9"), {"blinkit|9": "2 x 300 g"}, LO, HI)
check("pack_text '2 x 300 g' -> unit 300, count 2 (beats qty=600)", ok and u == 300 and c == 2 and s == "packtext-NxM")

# Tier 0 — a genuine single: qty is the unit.
u, c, s, ok = PR.resolve(rec(name="Maggi Masala 70 g", qty="70", pack="1"), {}, LO, HI)
check("clean single -> unit=qty, count=1", ok and u == 70 and c == 1 and s == "single")

# name 'Pack of N' gives the count; qty (in range) is the per-unit size.
u, c, s, ok = PR.resolve(rec(name="Maggi Masala - Pack of 4", qty="70", pack="1"), {}, LO, HI)
check("name 'Pack of 4' + qty 70 -> unit 70, count 4", ok and u == 70 and c == 4)

# VISION count-correction: a scrape pack_count=2 with NO name/pack_text signal, vision says count=1
# -> the false multipack becomes a scorable SINGLE.
u, c, s, ok = PR.resolve(rec(name="Lay's Classic Salted", qty="52", pack="2"), {}, LO, HI, vis={"count": 1, "unit_size": None})
check("vision count=1 corrects a false-multipack scrape flag -> single", ok and c == 1 and u == 52)

# VISION count is used only when name has no count (name stays authoritative).
u, c, s, ok = PR.resolve(rec(name="Snacks - Pack of 3", qty="60", pack="2"), {}, LO, HI, vis={"count": 6, "unit_size": None})
check("name 'Pack of 3' beats vision count 6", ok and c == 3)

# C-HIDDEN size-guard: on a unit-based shelf (smax set), a "single" bigger than any real single is a
# hidden multipack → quarantined to missing-data (not scored as an 840g single → no false "only you").
u, c, s, ok = PR.resolve(rec(name="Maggi 2-Minute Masala Noodles", qty="840", pack="1"), {}, LO, HI, smax=500)
check("oversized 'single' (840g > smax 500) → missing-data", (not ok) and s == "unresolved-oversize")
u, c, s, ok = PR.resolve(rec(name="Maggi 2-Minute Masala Noodles", qty="70", pack="1"), {}, LO, HI, smax=500)
check("normal single (70g < smax 500) → scored", ok and c == 1 and u == 70)
u, c, s, ok = PR.resolve(rec(name="Anveshan Ghee", qty="5000", pack="1"), {}, LO, HI, smax=0)
check("smax OFF (0) → a real 5L single is NEVER touched", ok and c == 1 and u == 5000)

print("=" * 56)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — pack resolver priority locked (pack_text > name > vision > pack_count)")
