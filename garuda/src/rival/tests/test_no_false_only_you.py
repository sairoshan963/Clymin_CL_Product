#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — R1: no FALSE 'only you' from under-grouped duplicates (2026-07-24)

WHY THIS EXISTS
  Stage-6 QA flagged products marked 'uncontested' (a client-facing "only you" CLAIM) that were really an
  under-grouped DUPLICATE of a CONTESTED product — same canonical_brand + type + flavour + ~same per-unit size,
  where one copy matched rivals and the twin narrowly missed them. is_rival is symmetric (verified: 0 asymmetric
  edges), so this is NOT a gate bug — it's a dedup/grouping artifact (root tracked upstream M1/M2). Stage-4's R1
  guard demotes such a product to the 'duplicate' held bucket so a false single is never shown ('single must be
  earned'). This test asserts the INVARIANT on the built output: no 'uncontested' product has a contested near-dup twin.

Run:  python3 garuda/src/rival/tests/test_no_false_only_you.py
"""
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _sig(p):
    cb = (p.get("canonical_brand") or p.get("norm_brand") or "").strip().lower()
    return (cb, p.get("type"), p.get("flavour"), round(float(p.get("unit_size") or 0) / 50))


CONTESTED = {"matched", "cross-tier-only"}
fails = []
checked = 0

print("RIVAL TEST · R1 no false 'only you' from duplicate twins\n" + "=" * 60)

# --- unit case (synthetic): the rule demotes the twin, keeps a genuine single ---
prods = [
    {"cly_riv_id": "A", "canonical_brand": "kissan", "type": "tomato_ketchup", "flavour": "regular", "unit_size": 500, "bucket": "matched"},
    {"cly_riv_id": "B", "canonical_brand": "kissan", "type": "tomato_ketchup", "flavour": "regular", "unit_size": 510, "bucket": "uncontested"},  # dup twin of A → must demote
    {"cly_riv_id": "C", "canonical_brand": "amul", "type": "dark_chocolate", "flavour": "plain", "unit_size": 90, "bucket": "uncontested"},        # genuine single → stays
]
bysig = {}
for p in prods:
    bysig.setdefault(_sig(p), []).append(p)
def would_demote(p):
    return p["bucket"] == "uncontested" and any(
        q["cly_riv_id"] != p["cly_riv_id"] and q["bucket"] in CONTESTED for q in bysig[_sig(p)])
b_demoted = would_demote(prods[1]); c_demoted = would_demote(prods[2])
print(f"  {'✅' if b_demoted else '❌'} synthetic: uncontested twin of a matched product IS demoted")
print(f"  {'✅' if not c_demoted else '❌'} synthetic: a genuine single (no contested twin) is NOT demoted")
if not b_demoted: fails.append("synthetic-demote")
if c_demoted: fails.append("synthetic-false-demote")

# --- invariant on ANY built shelves: no uncontested product has a CONTESTED near-dup twin ---
for f in glob.glob(os.path.join(ROOT, "garuda-rival-intel", "*", "*", "rivals.json")):
    sub = os.path.dirname(f).split(os.sep)[-1]
    rj = json.load(open(f))
    bysig = {}
    for p in rj["products"]:
        bysig.setdefault(_sig(p), []).append(p)
    bad = [p["product_name"] for p in rj["products"]
           if p["bucket"] == "uncontested"
           and any(q["cly_riv_id"] != p["cly_riv_id"] and q["bucket"] in CONTESTED for q in bysig[_sig(p)])]
    checked += 1
    if bad:
        fails.append(f"{sub}:{len(bad)}")
        print(f"  ❌ {sub}: {len(bad)} false 'only you' (uncontested w/ contested twin) — e.g. {bad[0][:40]}")

if checked:
    print(f"  {'✅' if not any(':' in x for x in fails) else '❌'} {checked} built shelves: no false 'only you' survives")
print("=" * 60)
if fails:
    print(f"❌ FAILED: {', '.join(fails)}"); raise SystemExit(1)
print("✅ all pass — a false 'only you' from a duplicate twin is always demoted (single must be earned)")
