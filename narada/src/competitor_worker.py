#!/usr/bin/env python3
"""
P1 Competitor-mapping · WORKER (deterministic code — the 'worker' role).
For a category: group products into COMPETITOR SETS = same subcategory + same FLAVOUR-type
+ comparable size-band, across DIFFERENT brands. Pure code (no AI here). AI-verify comes after.
Run: NARADA_CATEGORY=chips-namkeen python3 competitor_worker.py
"""
import json, os, re
from collections import defaultdict
import subcategories as SC

CATEGORY = os.environ.get("NARADA_CATEGORY", "chips-namkeen")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]

# flavour-type vocabulary (the axis competitors are grouped on). Order matters (specific first).
FLAV = [
    ("magic masala", ["magic masala","india's magic","chatpata","masala munch","masala"]),
    ("cream & onion", ["cream & onion","cream and onion","cream onion","american style cream"]),
    ("cheese", ["cheese","cheesy","nacho cheese","cheddar"]),
    ("tomato", ["tomato","tangy tomato"]),
    ("chilli", ["chilli","chili","hot & spicy","hot n spicy","peri peri","peri-peri","piri piri"]),
    ("barbeque", ["barbeque","barbecue","bbq","smokey"]),
    ("sour cream", ["sour cream"]),
    ("salted/classic", ["classic salted","salted","classic","simply salted","plain","original salted"]),
    ("pudina/mint", ["pudina","mint"]),
    ("herbs", ["herbs","italian"]),
]
def flavour(name):
    n = (name or "").lower()
    for tag, keys in FLAV:
        if any(k in n for k in keys): return tag
    return None

def size_band(q):
    if not q: return "?"
    q = float(q)
    for lo, hi, lab in [(0,40,"<40g"),(40,80,"40-80g"),(80,120,"80-120g"),(120,180,"120-180g"),
                        (180,300,"180-300g"),(300,600,"300-600g"),(600,9999,">600g")]:
        if lo <= q < hi: return lab
    return "?"

# gather distinct products (one per master) with brand · flavour · size · best price
prods = []
for sub in SUBS:
    D = SC.out_dir(sub); mp = os.path.join(D, "mapped.json")
    if not os.path.exists(mp): continue
    for m in json.load(open(mp)):
        brand = (m.get("brand") or "").strip().lower()
        name = m.get("display_name","")
        fl = flavour(name)
        if not brand or not fl: continue
        prices = [e.get("price") for e in m["matches"].values() if e.get("price")]
        prices += [e.get("price") for e in m.get("extras",[]) if e.get("price")]
        prods.append({"sub":sub,"brand":brand,"name":name,"flavour":fl,
                      "band":size_band(m.get("qty_ml_or_g")),"price":min(prices) if prices else None,
                      "qty":m.get("qty_ml_or_g")})

# COMPETITOR SETS = same (subcategory, flavour, size-band) with 2+ DIFFERENT brands
sets = defaultdict(list)
for p in prods:
    sets[(p["sub"], p["flavour"], p["band"])].append(p)

comp_sets = []
for (sub, fl, band), items in sets.items():
    brands = {i["brand"] for i in items}
    if len(brands) >= 2:   # a real competitor set needs 2+ brands
        comp_sets.append({"sub":sub,"flavour":fl,"band":band,"n_brands":len(brands),"items":items})

comp_sets.sort(key=lambda s: -s["n_brands"])
print(f"[{CATEGORY}] competitor sets (same subcat+flavour+size, 2+ brands): {len(comp_sets)}\n")
for s in comp_sets[:12]:
    print(f"  {s['sub']} · {s['flavour']} · {s['band']}  ({s['n_brands']} brands):")
    for i in sorted(s["items"], key=lambda x: x["price"] or 999):
        print(f"      {i['brand']:14} {i['name'][:40]:40} ₹{i['price']}")
    print()

os.makedirs(os.path.join(SC.ROOT,"narada-intel",CATEGORY), exist_ok=True)
json.dump(comp_sets, open(os.path.join(SC.ROOT,"narada-intel",CATEGORY,"_competitor_sets.json"),"w"), indent=1)
