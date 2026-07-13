#!/usr/bin/env python3
"""
Narada · Use-Case Pack (SNAPSHOT use-cases).
Runs on top of the VERIFIED mapping. Only the use-cases that a single snapshot
(3 platforms, 1 day, 1 pincode) can answer — no time/location claims.

  UC1 Price comparison   → cheapest platform + price-gap % per product
  UC2 Discounting depth  → (MRP-price)/MRP per platform
  UC3 Availability / OOS → out-of-stock rate per platform
  UC4 Assortment gaps    → brand-absent / SKU-gap / not-carried (white-space)
  UC5 Share of shelf     → # listings per brand per platform
  UC6 Value (price/100ml)→ unit-price leaders

Price/discount/value use CERTIFIED matches only (trustworthy). Availability &
share use all extracted products. Outputs -> narada-intel/<sub>/usecases/*.csv
"""
import json, os, csv
from collections import defaultdict
import subcategories as SC
import pstatus

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)
UC = os.path.join(OUT, "usecases"); os.makedirs(UC, exist_ok=True)
PLATS = ["blinkit", "instamart", "zepto"]

certified = set()
try:
    for r in csv.DictReader(open(os.path.join(OUT, "verified.csv"))):
        certified.add(r["master_id"])
except FileNotFoundError:
    pass
masters = json.load(open(os.path.join(OUT, "mapped.json")))
cert_masters = [m for m in masters if m["master_id"] in certified]
items = json.load(open(os.path.join(OUT, "normalized.json")))
PIDX = pstatus.platform_index(OUT)

def wcsv(name, header, rows):
    with open(os.path.join(UC, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

# --- unit formatters (results carry their symbol: ₹ / %) ---
def R(x):  return f"₹{x}" if x not in (None, "") else "—"           # rupees
def P(x):  return f"{x}%" if x not in (None, "") else "—"           # percent
def Ps(x): return ("—" if x in (None, "") else (f"+{x}%" if x > 0 else f"{x}%"))  # signed %

summary = {"subcategory": TARGET}

# ---- UC1 Price comparison -------------------------------------------------
rows, cheap_count = [], defaultdict(int)
for m in cert_masters:
    ps = {p: e["price"] for p, e in m["matches"].items() if e.get("price")}
    if len(ps) < 2:
        continue
    cheap = min(ps, key=ps.get); dear = max(ps, key=ps.get)
    gap_abs = ps[dear] - ps[cheap]                          # absolute ₹ gap (never vanishes)
    gap_pct = round((ps[dear] / ps[cheap] - 1) * 100, 1)    # 1 decimal so small gaps show
    cheap_count[cheap] += 1
    rows.append([m["master_id"], m["display_name"],
                 R(ps.get("blinkit")), R(ps.get("instamart")), R(ps.get("zepto")),
                 cheap, R(ps[cheap]), gap_abs, gap_pct])
rows.sort(key=lambda r: -r[8])
summary["price_products_compared"] = len(rows)
summary["cheapest_wins"] = dict(cheap_count)
summary["avg_gap_pct"] = round(sum(r[8] for r in rows) / len(rows), 1) if rows else 0
rows = [r[:7] + [R(r[7]), P(r[8])] for r in rows]           # ₹ gap + % gap, AFTER numeric use
wcsv("uc1_price_comparison.csv",
     ["master_id", "product", "blinkit", "instamart", "zepto", "cheapest_platform", "cheapest_price", "gap_rupees", "gap_pct"], rows)

# ---- UC2 Discounting depth ------------------------------------------------
drows, disc_by_plat = [], defaultdict(list)
for m in cert_masters:
    for p, e in m["matches"].items():
        mrp, pr = e.get("mrp"), e.get("price")
        if mrp and pr and mrp >= pr and mrp > 0:
            d = round((mrp - pr) / mrp * 100)
            disc_by_plat[p].append(d)
            drows.append([m["master_id"], m["display_name"], p, mrp, pr, d])
drows.sort(key=lambda r: -r[5])
drows = [r[:3] + [R(r[3]), R(r[4]), P(r[5])] for r in drows]
wcsv("uc2_discounting.csv", ["master_id", "product", "platform", "mrp", "price", "discount_pct"], drows)
summary["avg_discount_by_platform"] = {p: round(sum(v) / len(v)) for p, v in disc_by_plat.items() if v}

# ---- UC3 Availability / OOS ----------------------------------------------
avail = {p: {"total": 0, "oos": 0} for p in PLATS}
for it in items:
    p = it["platform"]
    if p not in avail:
        continue
    avail[p]["total"] += 1
    if it.get("in_stock") is False:
        avail[p]["oos"] += 1
wcsv("uc3_availability.csv", ["platform", "products", "out_of_stock", "oos_rate_pct"],
     [[p, avail[p]["total"], avail[p]["oos"],
       P(round(100 * avail[p]["oos"] / avail[p]["total"]) if avail[p]["total"] else 0)] for p in PLATS])
summary["oos_rate_by_platform"] = {p: (round(100 * avail[p]["oos"] / avail[p]["total"]) if avail[p]["total"] else 0) for p in PLATS}

# ---- UC4 Assortment gaps (white-space) -----------------------------------
gap_counts = {p: defaultdict(int) for p in PLATS}
grows = []
for m in cert_masters:
    for p in PLATS:
        v = pstatus.cell(p, m, PIDX)
        kind = "present" if isinstance(v, int) else ("OOS" if str(v).startswith("OOS") else str(v))
        gap_counts[p][kind] += 1
        if kind not in ("present", "OOS"):
            grows.append([m["master_id"], m["display_name"], p, kind])
wcsv("uc4_assortment_gaps.csv", ["master_id", "product", "platform", "gap_type"], grows)
summary["gaps_by_platform"] = {p: {k: v for k, v in gap_counts[p].items() if k not in ("present",)} for p in PLATS}

# ---- UC5 Share of shelf (by brand) ---------------------------------------
brand_plat = defaultdict(lambda: defaultdict(set))
for it in items:
    b = it.get("norm_brand") or "(unknown)"
    brand_plat[b][it["platform"]].add(it["source_id"])
srows = []
for b in sorted(brand_plat, key=lambda b: -sum(len(v) for v in brand_plat[b].values())):
    counts = {p: len(brand_plat[b].get(p, set())) for p in PLATS}
    srows.append([b, counts["blinkit"], counts["instamart"], counts["zepto"], sum(counts.values())])
wcsv("uc5_share_of_shelf.csv", ["brand", "blinkit", "instamart", "zepto", "total_listings"], srows)
summary["top_brands_by_listings"] = [(r[0], r[4]) for r in srows[:5]]

# ---- UC6 Value (price per 100 ml) ----------------------------------------
vrows = []
for m in cert_masters:
    ps = {p: e["price"] for p, e in m["matches"].items() if e.get("price")}
    ml = (m["qty_ml_or_g"] or 0) * (m["pack_count"] or 1)   # size may be unparsed (None) → skip
    if not ps or not ml:
        continue
    cheap = min(ps, key=ps.get)
    per100 = round(ps[cheap] / ml * 100, 2)
    vrows.append([m["master_id"], m["display_name"], ml, cheap, ps[cheap], per100])
vrows.sort(key=lambda r: r[5])
vrows = [r[:4] + [R(r[4]), R(r[5])] for r in vrows]
wcsv("uc6_value_per_100ml.csv", ["master_id", "product", "total_ml", "cheapest_platform", "price", "price_per_100ml"], vrows)

# ---- UC7 Price positioning vs subcategory rivals (derived competitor set) --
# Competitor set = other brands in this subcategory (Level-1 default). Each brand's
# unit price (₹/100ml) vs the category median → index (+ = pricier than rivals).
per100_by_brand = defaultdict(list)
for m in cert_masters:
    ps = [e["price"] for e in m["matches"].values() if e.get("price")]
    ml = (m["qty_ml_or_g"] or 0) * (m["pack_count"] or 1)   # unparsed size → skip
    if ps and ml:
        per100_by_brand[m.get("brand") or "(unknown)"].append(min(ps) / ml * 100)
brand_avg = {b: sum(v) / len(v) for b, v in per100_by_brand.items() if v}
allvals = sorted(x for v in per100_by_brand.values() for x in v)
cat_median = allvals[len(allvals) // 2] if allvals else 0
prows = []
for b in sorted(brand_avg, key=lambda b: brand_avg[b]):
    idx = round((brand_avg[b] / cat_median - 1) * 100) if cat_median else 0
    prows.append([b, len(per100_by_brand[b]), R(round(brand_avg[b], 2)), R(round(cat_median, 2)), Ps(idx)])
wcsv("uc7_price_positioning.csv",
     ["brand", "products", "avg_price_per_100ml", "category_median_per_100ml", "vs_rivals_pct"], prows)
summary["category_median_per_100ml"] = round(cat_median, 2)
summary["priciest_brand"] = prows[-1][0] if prows else None
summary["cheapest_brand"] = prows[0][0] if prows else None

json.dump(summary, open(os.path.join(UC, "_summary.json"), "w"), indent=2)

print("=" * 66)
print(f"NARADA · USE-CASE PACK — {TARGET}")
print("=" * 66)
print(f"UC1 price comparison : {summary['price_products_compared']} products | avg gap {summary['avg_gap_pct']}% | cheapest wins {summary['cheapest_wins']}")
print(f"UC2 discounting      : avg discount by platform {summary['avg_discount_by_platform']}")
print(f"UC3 availability     : OOS rate by platform {summary['oos_rate_by_platform']}")
print(f"UC4 assortment gaps  : { {p: sum(v.values()) for p,v in summary['gaps_by_platform'].items()} }")
print(f"UC5 share of shelf   : top brands {summary['top_brands_by_listings']}")
print(f"→ wrote 6 CSVs to {os.path.relpath(UC, SC.ROOT)}/")
