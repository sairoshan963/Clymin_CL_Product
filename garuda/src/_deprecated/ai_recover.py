#!/usr/bin/env python3
"""
Garuda · AI Recall-Recovery (demo of the AI-assisted matcher)
The RULES miss matches when platforms NAME the same product differently
(Sprite "Lime"/"Lemon"/plain = regular Sprite; Fanta "Orange" = default).
The AI knows these are the same product (product knowledge rules lack), while
correctly keeping true variants apart (Sprite regular != Sprite ZERO).

In DEV this file carries Claude's AI recovery judgments for this run's data;
in PROD an LLM proposes near-miss recoveries per brand+size block. It writes
ai_recovered.csv = matches the RULES missed but the AI recovered.
"""
import json, os, csv
import subcategories as SC

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)

# AI-recovered groups (Claude's judgment): same real product, missed by rules.
# NOTE: regular and ZERO are kept SEPARATE (true variant difference).
RECOVERED = {
  "soft-drinks": [
    {"product": "Sprite 750ml (regular)", "note": "Lime=Lemon=plain → regular Sprite",
     "items": [("blinkit","312"),("instamart","NJFH6P781Z"),("zepto","0d8d57f2-30b2-5264-a1b5-c2af04a5783a")]},
    {"product": "Sprite 750ml Zero",      "note": "both Sprite Zero (kept apart from regular)",
     "items": [("blinkit","718330"),("zepto","7505342d-85f0-506b-a2be-8c7c8024cf07")]},
    {"product": "Sprite 2.25L (regular)", "note": "Lime=Lemon=plain → regular Sprite",
     "items": [("blinkit","21485"),("instamart","CQ7JWPP0QY"),("zepto","bf926da7-4d8b-549d-9f6f-9798a4992ea2")]},
    {"product": "Fanta 750ml (regular)",  "note": "Fanta default = Orange",
     "items": [("blinkit","86521"),("instamart","ZRLIHU16V3")]},
    {"product": "Sprite 300ml Zero",      "note": "both Sprite Zero (Lime=Lemon-Diet)",
     "items": [("blinkit","168001"),("zepto","a9fe0205-e33e-55c5-bae2-6462c98b074b")]},
    {"product": "Sprite 2.25L x2 (regular)", "note": "Lime=plain → regular Sprite, 2-pack",
     "items": [("blinkit","483915"),("instamart","D9SKBOQMPG")]},
    {"product": "Thums Up X Force Zero 300ml x2", "note": "both Thums Up X Force Zero, 2-pack",
     "items": [("blinkit","708947"),("instamart","5FLD7SUY6I")]},
  ],
}

# index normalized products by (platform, source_id)
norm = {(r["platform"], str(r["source_id"])): r for r in json.load(open(os.path.join(OUT, "normalized.json")))}
groups = RECOVERED.get(TARGET, [])

rows = []
for g in groups:
    prices = {}
    for plat, sid in g["items"]:
        r = norm.get((plat, str(sid)))
        if r: prices[plat] = r["price"]
    if len(prices) < 2:
        continue
    cheapest = min(prices, key=prices.get)
    lo, hi = min(prices.values()), max(prices.values())
    rows.append({"product": g["product"], "note": g["note"],
                 "blinkit": prices.get("blinkit",""), "instamart": prices.get("instamart",""),
                 "zepto": prices.get("zepto",""), "cheapest": cheapest,
                 "gap_pct": round((hi-lo)/hi*100,1) if hi else 0})

# machine-readable groups (source_ids) so the accuracy check can count recoveries
import json as _json
_groups = [[[p, str(s)] for p, s in g["items"]] for g in groups
           if sum(1 for p, s in g["items"] if norm.get((p, str(s)))) >= 2]
_json.dump(_groups, open(os.path.join(OUT, "recovered_pairs.json"), "w"), indent=2)

with open(os.path.join(OUT, "ai_recovered.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["product","note","blinkit","instamart","zepto","cheapest","gap_pct"])
    w.writeheader()
    for r in rows: w.writerow(r)

print("="*72)
print(f"GARUDA · AI RECALL-RECOVERY — {TARGET}  (matches RULES missed, AI recovered)")
print("="*72)
print(f"recovered matches: {len(rows)}  → ai_recovered.csv\n")
for r in rows:
    b=r['blinkit'] or '-'; i=r['instamart'] or '-'; z=r['zepto'] or '-'
    print(f"  {r['product']:<26} B:{b} I:{i} Z:{z}  cheapest={r['cheapest']} ({r['gap_pct']}%)")
    print(f"       ↳ {r['note']}")
