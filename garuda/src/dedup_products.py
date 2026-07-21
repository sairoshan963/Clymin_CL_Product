#!/usr/bin/env python3
"""
Garuda · STAGE 3.5 — GLOBAL PRODUCT DEDUP (the single source of truth for product counts).

WHY: matching runs PER SUBCATEGORY (correct — you compare noodles to noodles). But the apps list the
same product on TWO shelves (Schweppes in soft-drinks AND soda-mixers; Maaza in fruit-juices AND
mango-drinks; Dark Fantasy in cookies AND cream-biscuits), so we build — and count — it twice.
That inflates every headline number and would show a rival twice in rival mapping.

RULE: two product records that SHARE ANY listing (platform, source_id) are the SAME product.
      → union-find across subcategories → one global product carrying EVERY shelf it appears on.

Per-subcategory mapped.json is left untouched (per-shelf views stay valid).
Writes garuda-intel/products_global.json — the deduped catalog every consumer should read
(publish gate, rival mapping, exports).

Run: python3 garuda/src/dedup_products.py
"""
import json, os, time
from collections import defaultdict
import subcategories as SC

OUT = os.path.join(SC.ROOT, "garuda-intel", "products_global.json")

records = []
newest_src = 0.0
for sub in SC.CONFIG:
    cat = SC.CONFIG[sub].get("category")
    if not cat:
        continue
    mp = os.path.join(SC.out_dir(sub), "mapped.json")
    if not os.path.exists(mp):
        continue
    newest_src = max(newest_src, os.path.getmtime(mp))
    for m in json.load(open(mp)):
        n = m.get("n_platforms", 0)
        st = m.get("review_status", "")
        fl = m.get("flag_reason")
        if n >= 2:
            ptype = "held" if (fl and "prices disagree" in fl) else "matched"
        else:
            ptype = "single" if st == "single" else "held"
        listings = [{"platform": p, "source_id": str(e["source_id"]), "price": e.get("price"),
                     "mrp": e.get("mrp"), "name": e.get("name")} for p, e in m.get("matches", {}).items()]
        listings += [{"platform": e["platform"], "source_id": str(e["source_id"]), "price": e.get("price"),
                      "mrp": e.get("mrp"), "name": e.get("name")} for e in m.get("extras", [])]
        records.append({
            "master_id": m.get("master_id"), "cat": cat, "sub": sub,
            "name": m.get("display_name", ""), "brand": m.get("brand", ""),
            "company": m.get("company", ""), "variant": m.get("variant", ""),
            "qty_ml_or_g": m.get("qty_ml_or_g"), "pack_count": m.get("pack_count") or 1,
            "n_platforms": n, "type": ptype, "confidence": m.get("confidence"),
            "flag_reason": fl, "listings": listings,
        })

# --- union-find: share a listing => same product ---
par = {}
def find(x):
    par.setdefault(x, x)
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        par[ra] = rb

seen = {}
for i, r in enumerate(records):
    find(i)
    for l in r["listings"]:
        k = (l["platform"], l["source_id"])
        if k in seen:
            union(seen[k], i)
        else:
            seen[k] = i

groups = defaultdict(list)
for i, r in enumerate(records):
    groups[find(i)].append(r)

out = []
for grp in groups.values():
    base = max(grp, key=lambda r: (r["n_platforms"], len(r["listings"])))   # richest record wins
    shelves = sorted({f'{r["cat"]}/{r["sub"]}' for r in grp})
    lst, seen_l = [], set()
    for r in grp:
        for l in r["listings"]:
            k = (l["platform"], l["source_id"])
            if k not in seen_l:
                seen_l.add(k); lst.append(l)
    plats = sorted({l["platform"] for l in lst})
    out.append({**base, "listings": lst, "shelves": shelves, "n_shelves": len(shelves),
                "platforms": plats, "n_platforms": len(plats)})

from collections import Counter
t = Counter(p["type"] for p in out)
payload = {"generated_at": time.time(), "source_newest_mtime": newest_src,
           "product_records": len(records), "distinct_products": len(out),
           "merged_duplicates": len(records) - len(out), "counts": dict(t), "products": out}
json.dump(payload, open(OUT, "w"), indent=1, ensure_ascii=False)

print(f"STAGE 3.5 · global product dedup")
print(f"  product records (per-shelf sums): {len(records)}")
print(f"  DISTINCT products               : {len(out)}   (merged {len(records)-len(out)} duplicates)")
print(f"  on 2+ shelves                   : {sum(1 for p in out if p['n_shelves']>1)}")
print(f"  counts: {dict(t)}")
print(f"  → {os.path.relpath(OUT, SC.ROOT)}")
