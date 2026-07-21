#!/usr/bin/env python3
"""
Garuda · Regression — FLAVOUR-IN-TAIL (encoded 2026-07-21).

LESSON: some apps (Zepto especially) hide the flavour in a '|' marketing tail
("Act II Microwave Popcorn | Butter Lover's..."). The name-cleaner strips the tail, so the
matcher's HELD gate used to re-read a BLANK flavour from norm_name → false HELD on a pair that
is clearly DIFFERENT (Cheese Delite vs Butter Lover's).

FIX: the held gate (_plausible_unverified) reads the captured `flavour` field (via _flav_full),
not the stripped norm_name — so a real flavour conflict → DIFFERENT → single, not held.

This re-runs the popcorn mapper and asserts the known Cheese-vs-Butter pair is NOT falsely held.
If a future edit re-reads the stripped name, THIS fails loudly. Run: python3 garuda/tests/test_flavour_tail.py
"""
import json, os, sys, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "garuda", "src")
sys.path.insert(0, SRC)
import subcategories as SC

# re-run the popcorn mapper fresh
env = dict(os.environ, GARUDA_SUBCAT="popcorn")
r = subprocess.run([sys.executable, os.path.join(SRC, "mapper.py")], capture_output=True, text=True, env=env)
if r.returncode != 0:
    print("✗ mapper.py crashed for popcorn:\n" + r.stderr[-500:]); sys.exit(1)

masters = json.load(open(os.path.join(SC.out_dir("popcorn"), "mapped.json")))


def is_held(m):
    if m["n_platforms"] >= 2:
        return (m.get("flag_reason") or "").startswith("prices")
    return m.get("review_status") != "single"


cheese = [m for m in masters if "cheese delite" in (m.get("display_name", "").lower())]
ok = bool(cheese) and not any(is_held(m) for m in cheese)

if ok:
    print("✓ flavour-in-tail: 'Act II Cheese Delite' is NOT falsely held (cheese ≠ butter → single/matched)")
    print("PASS")
    sys.exit(0)
else:
    print("✗ flavour-in-tail REGRESSED: Act II Cheese Delite is held again")
    print("  → the held gate is re-reading the stripped norm_name instead of the `flavour` field.")
    print("  → check mapper.py _flav_full / _plausible_unverified.")
    sys.exit(1)
