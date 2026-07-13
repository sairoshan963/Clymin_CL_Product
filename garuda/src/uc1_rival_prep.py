#!/usr/bin/env python3
"""
UC1 rival-set — STEP 1 (rules NARROW, cheap/scale).
Groups certified products by (subcategory + size band + format) — the reliable rule-based candidate net.
Only buckets with 2+ products need AI judgment; singletons are trivially white-space.
Dumps each multi-product bucket (name/brand/size/flavour-hint/₹-unit) for the smart rival-set AI agent
to partition into TRUE price-comparable rival groups. Output: _uc1_rival_prep.json
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc1_rival_prep.py
"""
import json, os
from collections import defaultdict
from uc_common import load, size_band

ctx = load()
UNIT_MULT, BANDS = ctx["unit_mult"], ctx["size_bands"]
buckets = defaultdict(list)
for pr in ctx["products"]:
    valid = {a: d["price"] for a, d in pr["apps"].items() if d["price"] and d["price"] > 0 and d["in_stock"]}
    q = pr["pack_size"]
    if not valid or not q: continue
    lo = min(valid.values())
    fmt = "multipack" if pr["is_multipack"] else "single"
    band = size_band(q, BANDS)
    key = (pr["subcategory"], band, fmt)
    buckets[key].append({
        "cly_id": pr["cly_id"], "brand": pr["brand"], "name": pr["product"],
        "flavour_hint": pr["flavour"], "size": q, "rs_per_unit": round(lo * UNIT_MULT / q, 1),
    })

out = [{"bucket": f"{s} | {b} | {f}", "subcategory": s, "size_band": b, "format": f, "products": prods}
       for (s, b, f), prods in buckets.items() if len(prods) >= 2]
out.sort(key=lambda x: -len(x["products"]))
singletons = sum(1 for v in buckets.values() if len(v) == 1)

json.dump(out, open(os.path.join(ctx["catdir"], "_uc1_rival_prep.json"), "w"), indent=1, ensure_ascii=False)
print(f"[{ctx['category']}] rival-prep: {len(buckets)} buckets · {len(out)} need AI (2+ products) · {singletons} singleton white-space · biggest bucket={len(out[0]['products']) if out else 0}")
