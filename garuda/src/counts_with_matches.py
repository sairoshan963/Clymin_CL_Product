#!/usr/bin/env python3
"""
Garuda · COUNTS + MATCHES — per category → subcategory: per-platform REAL listings + product buckets.
  matched → products certified across 2+ apps      single → products on one app only
  held    → over-grouped / doubtful (quarantined)   unsure → held on a big cross-app price gap

Sourced from the MASTER DB export (garuda-db/data/*.csv) — the single source of truth — so it matches the
DB exactly (deduped listings; matched/single/held/unsure = distinct products by status). Replaces the old
per-subcat JSON tally, which double-counted the cloned catalog and predated the over-grouping/certified fixes.

Writes garuda-intel/COUNTS_WITH_MATCHES.csv.  Run: python3 counts_with_matches.py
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

# real listings per (cat, sub, platform) + status per product (uniform across its listings)
real, status = {}, {}
for l in rows("listings.csv"):
    cs = cat_of.get(prod_cat.get(l["cly_id"], ""))
    if cs:
        k = (cs[0], cs[1], plat_of.get(l["platform_id"], l["platform_id"]))
        real[k] = real.get(k, 0) + 1
    status[l["cly_id"]] = l["status"]

# product buckets per (cat, sub)
buckets = {}   # (cat, sub) -> {matched, single, held, unsure}
for cly, cid in prod_cat.items():
    cs = cat_of.get(cid)
    if not cs:
        continue
    b = buckets.setdefault(cs, {"matched": 0, "single": 0, "held": 0, "unsure": 0})
    st = status.get(cly)
    if st in b:
        b[st] += 1

cats = sorted({c for c, _ in cat_of.values()})
out_rows = []
G = {"bl": 0, "in": 0, "ze": 0, "matched": 0, "single": 0, "held": 0, "unsure": 0}
for cat in cats:
    subs = sorted({s for (c, s) in cat_of.values() if c == cat})
    C = {"bl": 0, "in": 0, "ze": 0, "matched": 0, "single": 0, "held": 0, "unsure": 0}
    for sub in subs:
        bl, ins, ze = (real.get((cat, sub, a), 0) for a in APPS)
        b = buckets.get((cat, sub), {"matched": 0, "single": 0, "held": 0, "unsure": 0})
        out_rows.append(dict(category=cat, subcategory=sub, blinkit=bl, instamart=ins, zepto=ze,
                             real_listings=bl + ins + ze, **b))
        C["bl"] += bl; C["in"] += ins; C["ze"] += ze
        for k in ("matched", "single", "held", "unsure"): C[k] += b[k]
    out_rows.append(dict(category=cat, subcategory="— category TOTAL —", blinkit=C["bl"], instamart=C["in"],
                         zepto=C["ze"], real_listings=C["bl"] + C["in"] + C["ze"],
                         matched=C["matched"], single=C["single"], held=C["held"], unsure=C["unsure"]))
    for k in G: G[k] += C[k]
out_rows.append(dict(category="ALL CATEGORIES", subcategory="═ GRAND TOTAL ═", blinkit=G["bl"], instamart=G["in"],
                     zepto=G["ze"], real_listings=G["bl"] + G["in"] + G["ze"],
                     matched=G["matched"], single=G["single"], held=G["held"], unsure=G["unsure"]))

out = os.path.join(ROOT, "garuda-intel", "COUNTS_WITH_MATCHES.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["category", "subcategory", "blinkit", "instamart", "zepto",
                                      "real_listings", "matched", "single", "held", "unsure"])
    w.writeheader(); w.writerows(out_rows)

cur = None
for r in out_rows:
    if r["category"] != cur:
        cur = r["category"]; print(f"\n═══ {cur} ═══")
    star = "▶ " if "TOTAL" in r["subcategory"] else "  "
    print(f"{star}{r['subcategory'][:24]:24} real={r['real_listings']:>6} "
          f"matched={r['matched']:>4} single={r['single']:>5} held={r['held']:>4} unsure={r['unsure']:>3}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}  (from master DB — buckets are DISTINCT products by status)")
