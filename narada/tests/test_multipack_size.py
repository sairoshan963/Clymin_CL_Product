#!/usr/bin/env python3
"""
REGRESSION TEST (the ENCODE step for the multipack ₹/unit bug, 2026-07-11).
Bug: a 6×250ml multipack was sized as 250ml (single unit) not 1500ml (total) → ₹/litre inflated ~N×
     (Red Bull 6-pack showed ₹2316/L vs real ₹386/L). Caught by the UC1 AI-verify layer.
Fix: uc_common computes pack_size = unit_size × pack_count.
This test LOCKS that invariant so it can never silently regress. Run: python3 tests/test_multipack_size.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import uc_common

FAIL = 0
for cat in ("cold-drinks-juices", "biscuits", "chips-namkeen"):
    ctx = uc_common.load(cat)
    mps = [p for p in ctx["products"] if p["is_multipack"] and p["unit_size"]]
    bad = [(p["product"], p["unit_size"], p["pack_count"], p["pack_size"])
           for p in mps if p["pack_size"] != p["unit_size"] * p["pack_count"]]
    if bad:
        FAIL += len(bad)
        print(f"  ❌ {cat}: {len(bad)} multipacks with WRONG total size (unit×count):")
        for b in bad[:5]: print(f"       {b[0][:40]} unit={b[1]} ×{b[2]} → got {b[3]}, want {b[1]*b[2]}")
    else:
        print(f"  ✅ {cat}: all {len(mps)} multipacks have pack_size = unit_size × pack_count")

# a concrete anchor: no drinks multipack should exceed a sane ₹/litre ceiling from a sizing error
ctx = uc_common.load("cold-drinks-juices")
absurd = [p for p in ctx["products"] if p["is_multipack"] and p["pack_size"]
          and any(a["price"] for a in p["apps"].values())
          and min(a["price"] for a in p["apps"].values() if a["price"]) / p["pack_size"] * 1000 > 3000]
if absurd:
    FAIL += len(absurd)
    print(f"  ❌ {len(absurd)} multipacks still show ₹/litre > 3000 (sizing smell): {[p['product'][:30] for p in absurd[:3]]}")
else:
    print(f"  ✅ no multipack shows an absurd ₹/litre (>3000) — no residual sizing error")

sys.exit(1 if FAIL else 0)
