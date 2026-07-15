#!/usr/bin/env python3
"""
Garuda · per-CATEGORY MATCHED CSV — the Stage-4 (VERIFY) output as a spreadsheet.
For each category, writes garuda-intel/<category>/MATCHED_PRODUCTS.csv listing every CERTIFIED cross-app match
(from _shown_groups.json) with its Clymin master id, name, brand, per-app prices, and which apps it's on.
Run: python3 make_matched_csv.py
"""
import json, os, csv
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def load(p): return json.load(open(p)) if os.path.exists(p) else []

COLS = ["category", "subcategory", "master_id", "product", "brand",
        "blinkit_price", "instamart_price", "zepto_price", "apps_matched", "size", "price_gap_pct"]
grand = 0
for cat in cats:
    rows = []
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        d = SC.out_dir(sub)
        idx = {}
        for a in APPS:
            for r in load(os.path.join(d, f"{a}_clean.json")): idx[(a, str(r["source_id"]))] = r
        mid = {}
        for m in load(os.path.join(d, "mapped.json")):
            info = (m.get("master_id", ""), m.get("display_name", ""))
            for p, e in m["matches"].items(): mid[(p, str(e["source_id"]))] = info
            for e in m.get("extras", []): mid[(e["platform"], str(e["source_id"]))] = info
        for g in load(os.path.join(d, "_shown_groups.json")):
            recs = [(p, idx.get((p, str(sid)))) for p, sid in g]
            recs = [(p, r) for p, r in recs if r]
            if not recs: continue
            master_id, master_nm = next((mid.get((p, str(sid))) for p, sid in g if mid.get((p, str(sid)))), ("", ""))
            price = {p: r.get("price") for p, r in recs}
            pv = [v for v in price.values() if v]
            gap = f"{round((max(pv)/min(pv)-1)*100)}%" if len(pv) >= 2 and min(pv) else ""
            name = master_nm or max((r.get("name") or "" for _, r in recs), key=len)
            brand = next((r.get("brand") for _, r in recs if r.get("brand")), "")
            size = next((r.get("pack_text") or r.get("net_weight_g") for _, r in recs if r.get("pack_text") or r.get("net_weight_g")), "")
            rows.append(dict(category=cat, subcategory=sub, master_id=master_id, product=name, brand=brand,
                             blinkit_price=price.get("blinkit", ""), instamart_price=price.get("instamart", ""),
                             zepto_price=price.get("zepto", ""), apps_matched="+".join(sorted(price)),
                             size=size, price_gap_pct=gap))
    out = os.path.join(SC.ROOT, "garuda-intel", cat, "MATCHED_PRODUCTS.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    grand += len(rows)
    print(f"  {cat:20} {len(rows):3} matched → {os.path.relpath(out, SC.ROOT)}")
print(f"\nTOTAL matched across categories: {grand}")
