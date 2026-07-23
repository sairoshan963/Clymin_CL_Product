#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — SYMMETRIC SIZE BAND + honest 'only you' gate (2026-07-23)

WHY THIS EXISTS
  The size test was `1 - DELTA <= o/me <= 1 + DELTA` — DIRECTION-DEPENDENT. In ratio space the band
  [1-δ, 1+δ] is not symmetric (1/1.155 = 0.866 ≠ 0.845), so A→B and B→A could DISAGREE: Britannia would
  list Unibic as a rival while Unibic said "only you". A one-directional rival is invented data, and a
  false "only you" is the most expensive error (crores ride on 'single must be earned').
    Fix 1: size test is now SYMMETRIC — max(a,b)/min(a,b) <= 1 + DELTA (mirrors the price test).
    Fix 2b: the gate INDEPENDENTLY re-derives the 'only you' claim (a real same-form rival => RED).
  This test locks both so they can never regress.

# COPIED FROM stage4_map.py::_slot_size (size test) + stage5_gate.py::_core / G7 uncontested loop
# on 2026-07-23 — resync if the originals change. (Rival tests must NOT import the stages: they have
#  import-time side effects that read/write the live output tree.)

Run:  python3 garuda/src/rival/tests/test_symmetric_size.py
"""


def size_ok(a, b, delta):
    """The LIVE symmetric size rule (order-independent). a, b > 0."""
    if not a or not b:
        return False
    return max(a, b) / min(a, b) <= 1 + delta


def _old_asymmetric(a, b, delta):
    """The BUGGY rule we replaced — kept only to PROVE this test would have caught it."""
    return bool(a) and bool(b) and (1 - delta <= b / a <= 1 + delta)


fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


print("RIVAL TEST · symmetric size band + honest 'only you'\n" + "=" * 52)

# 1. SYMMETRY: the live rule must give the SAME answer regardless of argument order, for every pair.
D = 0.15
pairs = [(450, 526), (526, 450), (100, 110), (110, 100), (200, 240), (60, 90), (1000, 1000), (75, 80)]
sym = all(size_ok(a, b, D) == size_ok(b, a, D) for a, b in pairs)
check("size rule is ORDER-INDEPENDENT (A↔B agree)", sym)

# 2. The live Unibic case: 450 vs 526 = 1.169× is OUTSIDE a ±15% band — NOT rivals, either direction.
check("Unibic 450 vs Britannia 526 (1.169×) are NOT rivals", not size_ok(450, 526, D) and not size_ok(526, 450, D))
# a genuinely-near pair still matches, both ways
check("440 vs 460 (1.045×) ARE rivals, both directions", size_ok(440, 460, D) and size_ok(460, 440, D))
# the boundary: exactly 1+δ passes, just above fails
check("boundary 100 vs 115 (=1+δ) matches; 100 vs 116 does not",
      size_ok(100, 115, D) and not size_ok(100, 116, D))

# 3. PROOF the old rule was broken (and that this test would have caught it): the asymmetric rule
#    DISAGREES on the Unibic pair depending on order — that is exactly the bug.
old_disagrees = _old_asymmetric(450, 526, D) != _old_asymmetric(526, 450, D)
check("the OLD asymmetric rule DISAGREED on 450↔526 (bug reproduced)", old_disagrees)

# 4. Gate honesty (Fix 2b): a product bucketed 'uncontested' that HAS a valid same-form rival must be
#    caught by the gate's re-derivation. Mirror the gate's _core (same brand/type/flavour/pack/size) + form.
def core(a, b):
    return (a["brand"] != b["brand"] and a["type"] == b["type"] and a["flavour"] == b["flavour"]
            and a["pack"] == b["pack"] and size_ok(a["size"], b["size"], D))

def over_claimed(p, plist):
    """The gate's NEW G7 check: an 'uncontested' product with a real same-KNOWN-form rival is a false single."""
    return any(core(p, o) and o["form"] and p["form"] and o["form"] == p["form"] for o in plist if o is not p)

A = {"brand": "unibic", "type": "cookie", "flavour": "butter", "pack": "1", "size": 250, "form": "pouch"}
B = {"brand": "britannia", "type": "cookie", "flavour": "butter", "pack": "1", "size": 260, "form": "pouch"}  # 1.04× → real rival
C = {"brand": "sunfeast", "type": "cookie", "flavour": "butter", "pack": "1", "size": 520, "form": "pouch"}  # 2.08× → not a rival
# A wrongly called 'only you' while B (a real same-form rival) exists  -> gate must flag it
check("gate flags a FALSE 'only you' (real same-form rival exists)", over_claimed(A, [A, B, C]))
# A genuinely alone (only C, which is out of band) -> NOT flagged
check("gate does NOT flag a TRUE 'only you' (only out-of-band peers)", not over_claimed(A, [A, C]))
# a DIFFERENT-form peer must not count as a rival (form gate) -> not flagged
Bpouch_to_box = dict(B, form="box")
check("gate does NOT flag when the only peer is a DIFFERENT form", not over_claimed(A, [A, Bpouch_to_box, C]))

print("=" * 52)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — symmetric size band + honest 'only you' gate locked")
