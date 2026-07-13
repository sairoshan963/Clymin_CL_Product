#!/usr/bin/env python3
"""
Narada · Flavour-label scaffold (Layer-2 semantic adjudication of held pairs).
Cracks "same brand · same size · same pack · DIFFERENT-or-same flavour" — the case a
bigger vocab over-splits (D-036). Instead of token-matching, we read the FULL product
name and normalise each side to ONE canonical FLAVOUR LABEL, then compare labels.

This scaffold just GATHERS every held cross-platform pair with its FULL per-platform
names + brand/size/pack/price. The label call itself is done by the semantic agent
(Claude) reading candidates.csv → writing labels.csv. Then flavour_apply.py applies the
SAME verdicts under the same guards as vision (gold-gate + price-fence).

Out: narada-intel/_flavour/candidates.csv
"""
import json, os, csv
import subcategories as SC

OUTDIR = os.path.join(SC.ROOT, "narada-intel", "_flavour"); os.makedirs(OUTDIR, exist_ok=True)

rows = []
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    nr = os.path.join(OUT, "needs_review.csv")
    mp = os.path.join(OUT, "mapped.json")
    if not (os.path.exists(nr) and os.path.exists(mp)):
        continue
    held = {r["master_id"]: r.get("reason", "") for r in csv.DictReader(open(nr))}
    for m in json.load(open(mp)):
        if m["master_id"] not in held or m["n_platforms"] < 2:
            continue
        plats = list(m["matches"].items())
        (pa, ea), (pb, eb) = plats[0], plats[1]
        ps = [e.get("price") for _, e in plats if e.get("price")]
        pgap = (max(ps) / min(ps)) if len(ps) >= 2 and min(ps) else 1.0
        rows.append({
            "subcat": sub, "master_id": m["master_id"],
            "brand": m.get("brand") or "", "size": f"{m.get('qty_ml_or_g','?')}x{m.get('pack_count','?')}",
            "platA": pa, "nameA": (ea.get("name") or ""), "priceA": ea.get("price"),
            "platB": pb, "nameB": (eb.get("name") or ""), "priceB": eb.get("price"),
            "price_gap": f"{pgap:.2f}x", "why_held": held[m["master_id"]][:60],
        })

cols = ["subcat","master_id","brand","size","platA","nameA","priceA","platB","nameB","priceB","price_gap","why_held"]
with open(os.path.join(OUTDIR, "candidates.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
print(f"flavour scaffold: {len(rows)} held cross-platform pairs → narada-intel/_flavour/candidates.csv")
