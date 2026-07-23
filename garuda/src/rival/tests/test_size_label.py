#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — MEASURE-AWARE size label (2026-07-23)

WHY THIS EXISTS
  The review/filter HTML hardcoded `${v.sz}ml`, so a SOLID (cookies, chips, chocolate) read "128 ml"
  instead of "128 g". Fix: carry `qty_unit` through stages 3→4→5 and format via rival_paths.size_label
  (mirrors mapper.py::_size_label — both key off qty_unit, so rival and the engine agree). This test
  locks the unit behaviour so it can never silently regress to a hardcoded 'ml'.

Run:  python3 garuda/src/rival/tests/test_size_label.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rival_paths import size_label   # rival_paths has no import-time side effects (safe, unlike stage4_map)

cases = [
    (69, "g", "69 g"), (128, "g", "128 g"), (1000, "g", "1 kg"), (1500, "g", "1.5 kg"),   # weight → g/kg
    (330, "ml", "330 ml"), (250, "ml", "250 ml"), (1000, "ml", "1 L"), (2250, "ml", "2.25 L"),  # volume → ml/L
    (12, "piece", "12 pcs"), (1, "pc", "1 pc"),                                             # count → pcs
    (100, "", "100"),                                                                       # unknown → number only
]
fails = []
for qty, unit, want in cases:
    got = size_label(qty, unit)
    ok = got == want
    print(f"  {'✅' if ok else '❌'} size_label({qty!r}, {unit!r}) = {got!r}" + ("" if ok else f"   (want {want!r})"))
    if not ok:
        fails.append((qty, unit, got, want))

# the exact bug we fixed: a solid must NEVER render 'ml'; an unknown unit must not fake one
assert "ml" not in size_label(128, "g"), "a SOLID rendered 'ml' — the hardcode is back!"
assert "ml" not in size_label(100, ""),  "an unknown unit faked 'ml' — must be number-only"

if fails:
    raise SystemExit(f"❌ {len(fails)} failed")
print("✅ measure-aware size label locked (solids g/kg · liquids ml/L · never a hardcoded 'ml')")
