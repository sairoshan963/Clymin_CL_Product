#!/usr/bin/env python3
"""
Garuda · COUNTS-BY-CATEGORY — every category → subcategories → per-platform listing counts + totals.

Sourced from the MASTER DB export (garuda-db/data/*.csv) — the single source of truth — so counts are
DEDUPED and correct: the cloned-catalog artifact (Instamart's catalog copied into every subcat) is NOT
double-counted, because each real listing is attributed to exactly one product/subcategory in the DB.
Shows `real` listings (deduped, the truth) and `raw` (every scraped row, incl. cross-shelf/clone dups).

Writes garuda-intel/COUNTS_BY_CATEGORY.csv.  Run: python3 counts_by_category.py
"""
import os, csv
import subcategories as SC

ROOT = SC.ROOT
DATA = os.path.join(ROOT, "garuda-db", "data")
APPS = ("blinkit", "instamart", "zepto")


def rows(name):
    p = os.path.join(DATA, name)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


cat_of = {r["id"]: (r["category"], r["subcategory"]) for r in rows("categories.csv")}
plat_of = {r["id"]: r["platform"] for r in rows("platforms.csv")}
prod_cat = {r["cly_id"]: r["category_id"] for r in rows("products.csv")}

# REAL listings: deduped, attributed to one subcategory via its product
real = {}
for l in rows("listings.csv"):
    cs = cat_of.get(prod_cat.get(l["cly_id"], ""))
    if not cs:
        continue
    k = (cs[0], cs[1], plat_of.get(l["platform_id"], l["platform_id"]))
    real[k] = real.get(k, 0) + 1

# RAW scraped: every clean row per (cat, sub, platform) — includes clone/cross-shelf dups (transparency)
raw = {}
for c in rows("clean.csv"):
    k = (c["category"], c["subcategory"], c["platform"])
    raw[k] = raw.get(k, 0) + 1

cats = sorted({c for c, _ in cat_of.values()})
out_rows = []
G = {"bl": 0, "in": 0, "ze": 0, "raw": 0}
for cat in cats:
    subs = sorted({s for (c, s) in cat_of.values() if c == cat})
    C = {"bl": 0, "in": 0, "ze": 0, "raw": 0}
    for sub in subs:
        bl, ins, ze = (real.get((cat, sub, a), 0) for a in APPS)
        rw = sum(raw.get((cat, sub, a), 0) for a in APPS)
        out_rows.append(dict(category=cat, subcategory=sub, blinkit=bl, instamart=ins, zepto=ze,
                             real_total=bl + ins + ze, raw_total=rw))
        C["bl"] += bl; C["in"] += ins; C["ze"] += ze; C["raw"] += rw
    out_rows.append(dict(category=cat, subcategory="— category TOTAL —", blinkit=C["bl"], instamart=C["in"],
                         zepto=C["ze"], real_total=C["bl"] + C["in"] + C["ze"], raw_total=C["raw"]))
    for k in G: G[k] += C[k]
out_rows.append(dict(category="ALL CATEGORIES", subcategory="═ GRAND TOTAL ═", blinkit=G["bl"], instamart=G["in"],
                     zepto=G["ze"], real_total=G["bl"] + G["in"] + G["ze"], raw_total=G["raw"]))

out = os.path.join(ROOT, "garuda-intel", "COUNTS_BY_CATEGORY.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["category", "subcategory", "blinkit", "instamart", "zepto", "real_total", "raw_total"])
    w.writeheader(); w.writerows(out_rows)

cur = None
for r in out_rows:
    if r["category"] != cur:
        cur = r["category"]; print(f"\n═══ {cur} ═══")
    star = "▶ " if "TOTAL" in r["subcategory"] else "  "
    print(f"{star}{r['subcategory'][:26]:26} BL={r['blinkit']:>5} IN={r['instamart']:>5} ZE={r['zepto']:>5} "
          f"real={r['real_total']:>6} raw={r['raw_total']:>6}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}  (real=deduped truth · raw=every scraped row incl. clone/cross-shelf)")
