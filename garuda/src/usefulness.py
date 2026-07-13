#!/usr/bin/env python3
"""
Garuda · Data-Usefulness Map (auto-generated OUTPUT).
Classifies each subcategory by how useful its data is: cross-platform CI needs the
product on 2+ platforms (price/discount/OOS comparison); single-platform data is only
good for assortment / white-space. Derived from platform coverage + certified matches,
so it refreshes every run.

Runs ONCE over all subcategories.  Out: garuda-intel/DATA_USEFULNESS.md
"""
import json, os, csv
import subcategories as SC

PLATS = ("blinkit", "instamart", "zepto")

def stats(sub):
    OUT = SC.out_dir(sub)
    plats = []
    for p in PLATS:
        fp = os.path.join(OUT, f"{p}_clean.json")
        if os.path.exists(fp) and len(json.load(open(fp))) > 0:
            plats.append(p)
    vp = os.path.join(OUT, "verified.csv")
    cert = len(list(csv.DictReader(open(vp)))) if os.path.exists(vp) else 0
    m = json.load(open(os.path.join(OUT, "mapped.json"))) if os.path.exists(os.path.join(OUT, "mapped.json")) else []
    solo = sum(1 for x in m if x["n_platforms"] == 1)
    return plats, cert, solo

rows = []
for sub in SC.CONFIG:
    plats, cert, solo = stats(sub)
    np = len(plats)
    tag = "+".join(p[0].upper() for p in plats) or "—"
    if np >= 3 and cert >= 10:
        tier, useful = "RICH", "price · discount · OOS · share · white-space"
    elif np >= 2 and cert >= 5:
        tier, useful = "GOOD", "price · discount · OOS (cross-platform) · white-space"
    elif np >= 2:
        tier, useful = "THIN", "some cross-platform (thin) · white-space"
    else:
        tier, useful = "SINGLE", "assortment / white-space ONLY — no price comparison"
    rows.append((sub, tag, np, cert, solo, tier, useful))

order = {"RICH": 0, "GOOD": 1, "THIN": 2, "SINGLE": 3}
rows.sort(key=lambda r: (order[r[5]], -r[3]))

L = ["# 📇 Data Usefulness Map (auto-generated)",
     "",
     "> Which subcategory's data is useful, and for what. **Cross-platform CI** (price/discount/OOS",
     "> comparison) needs a product on **2+ platforms**; single-platform data is only good for",
     "> **assortment / white-space**. Derived from the data — regenerated every run by `usefulness.py`.",
     "",
     f"_Snapshot: {SC.SNAPSHOT}_",
     "",
     "| Subcategory | Platforms | Matches | Single-plat | Tier | Useful for |",
     "|-------------|:---------:|:-------:|:-----------:|------|-----------|"]
emoji = {"RICH": "🟢 RICH", "GOOD": "🟢 GOOD", "THIN": "🟡 THIN", "SINGLE": "🔴 SINGLE-PLATFORM"}
for sub, tag, np, cert, solo, tier, useful in rows:
    L.append(f"| {sub} | {tag} | {cert} | {solo} | {emoji[tier]} | {useful} |")

n_rich = sum(1 for r in rows if r[5] == "RICH")
n_cross = sum(1 for r in rows if r[5] in ("RICH", "GOOD", "THIN"))
n_single = sum(1 for r in rows if r[5] == "SINGLE")
L += ["",
      "## Summary",
      f"- 🟢 **{n_cross} of {len(rows)}** subcategories are **cross-platform-useful** (2+ platforms → price CI).",
      f"- 🔴 **{n_single}** are **single-platform** (white-space / assortment insight only).",
      "",
      "> Rule: **2+ platforms = price-comparison CI (the valuable stuff). 1 platform = white-space only.**",
      "> Single-platform isn't wasted — every product is captured in `single_platform.csv` and feeds the brand brain.",
      ""]

path = os.path.join(SC.ROOT, "garuda-intel", "DATA_USEFULNESS.md")
open(path, "w").write("\n".join(L))
print(f"wrote {os.path.relpath(path, SC.ROOT)}  ({n_cross} cross-platform-useful, {n_single} single-platform)")
