#!/usr/bin/env python3
"""
USE CASE UC4 · Discount & Offer Depth.
Yash: "Track discount % (selling price vs MRP) per product and how deep rivals go." Buyer: Trade-marketing.
Discount % = (MRP - selling price) / MRP, per platform, per IN-STOCK product.
UC4 is a SAME-app metric (MRP vs price on one app) → it does NOT need cross-app matching, so it uses
load_all() (every in-stock listing), not the certified subset — else it bins ~75% of the data (audit uc1-data-waste).
(The "how deep RIVALS go" + "over time" parts wait on Yash's rival definition + time-series — see batch.)
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc4_discount.py
"""
from uc_common import load_all, write_csv, mad_outliers, dump_verify, ai_verdict, ai_verdict2, ai_status2, unit_for
from uc_guards import thresholds_for

def disc(mrp, price):
    return round((mrp - price) / mrp * 100) if (mrp and price and mrp > 0 and price <= mrp) else None

ctx = load_all()
_T = thresholds_for("UC4", ctx["category"])
APPS = ("blinkit", "instamart", "zepto")
# SUBCAT-AGNOSTIC collapse (QA uc4-dedupe): discount depth is a per-PRODUCT metric, so the SAME SKU listed
# under multiple subcategories is ONE product — collapse by (brand, flavour, sugar, size, pack), merging the
# per-app offers (keep the cheapest priced offer per app). Stops the same SKU repeating in the deep-discount list.
_merged = {}
for pr in ctx["products"]:
    k = (pr["brand"].lower(), pr.get("flavour"), pr.get("sugar"), pr["pack_size"], pr["pack_count"])
    m = _merged.get(k)
    if m is None:
        _merged[k] = {**pr, "apps": dict(pr["apps"])}
    else:
        for p, a in pr["apps"].items():
            cur = m["apps"].get(p)
            if cur is None or (a.get("price") and (cur.get("price") is None or a["price"] < cur["price"])):
                m["apps"][p] = a
PRODUCTS = list(_merged.values())

rows = []
for pr in PRODUCTS:
    d = {}; mrps = {}; prices = {}
    for p, a in pr["apps"].items():
        dv = disc(a["mrp"], a["price"])
        if dv is not None and p not in d: d[p] = dv
        if a.get("mrp"): mrps[p] = a["mrp"]
        if a.get("price"): prices[p] = a["price"]
    if not d: continue
    deep_app = max(d, key=d.get); maxd = d[deep_app]
    verdict = "deep" if maxd >= _T["deep"] else ("moderate" if maxd >= _T["moderate"] else "shallow")
    mrp_consistent = "yes" if (len(set(mrps.values())) <= 1) else "no (check UC5 - discount may be inflated)"
    row = {**pr,
        "format": "multipack" if pr.get("is_multipack") else "single",   # explicit single vs pack-of-N (clarity)
        "measure": unit_for(ctx, pr["subcategory"])[2]}                  # ml (volume) or g (weight)
    for a in APPS:                                                       # per-app PRICE + MRP + DISCOUNT → each % is verifiable in ₹
        row[f"{a}_price"] = prices.get(a, ""); row[f"{a}_mrp"] = mrps.get(a, ""); row[f"{a}_disc_pct"] = d.get(a, "")
    row.update({"deepest_discount_pct": maxd, "deepest_app": deep_app,
                "verdict": verdict, "mrp_consistent": mrp_consistent, "ai_check": ""})
    rows.append(row)

rows.sort(key=lambda r: -r["deepest_discount_pct"])

# ANOMALY ALARM → AI-VERIFY. The statistical-outlier set is the SAME set we AI-verify AND annotate — else the
# rows we flagged for judging show no verdict (audit uc4-verdict-gap 2026-07-13: staging used mad_outliers but
# ai_check used a narrower _risky rule → 55/56 judged rows carried no verdict; a client saw a flagged fake as clean).
_dv = lambda x: x["deepest_discount_pct"]
vals = sorted(_dv(r) for r in rows); med = vals[len(vals) // 2] if vals else 0
anom_rows = [r for r in mad_outliers(rows, _dv) if _dv(r) > med]
anom_ids = {r["cly_id"] for r in anom_rows}
for r in rows:                                   # AI-verify: statistically anomalous OR rule-suspect (mrp-inconsistent/extreme)
    if r["cly_id"] not in anom_ids and "no" not in r["mrp_consistent"] and r["deepest_discount_pct"] < 70:
        continue
    r["ai_check"] = ai_status2(ai_verdict("UC4", ctx["category"], r.get("cly_id")),
                               ai_verdict2("UC4", ctx["category"], r.get("cly_id")))
    if not r["ai_check"]: r["ai_check"] = "unverified"   # selected for AI but no verdict yet → never blank
    if r["ai_check"] == "artifact":
        r["verdict"] = "⚠ AI: discount likely fake/pack-mixup — verify (" + r["verdict"] + ")"

COLS = ["cly_id","pincode","city","snapshot_date","subcategory","brand","product",
        "format","measure","unit_size","pack_count","pack_size",
        "blinkit_price","blinkit_mrp","blinkit_disc_pct",
        "instamart_price","instamart_mrp","instamart_disc_pct",
        "zepto_price","zepto_mrp","zepto_disc_pct",
        "deepest_discount_pct","deepest_app","verdict","mrp_consistent","ai_check"]
write_csv(ctx["catdir"], "UC4_DISCOUNT_DEPTH.csv", COLS, rows)

anom = [{"cly_id": r["cly_id"], "subcategory": r["subcategory"], "brand": r["brand"], "product": r["product"],
         "deepest_discount_pct": r["deepest_discount_pct"], "deepest_app": r["deepest_app"],
         "mrp_consistent": r["mrp_consistent"], "reason": "extreme discount outlier — real clearance or MRP/price error?"}
        for r in anom_rows]
n = dump_verify(ctx["catdir"], "uc4", anom)
deep = sum(1 for r in rows if r["verdict"] == "deep")
print(f"[{ctx['category']}] UC4: {len(rows)} products with a discount · {deep} DEEP (>=25%) · 🔔 {n} extreme-discount anomalies → AI-verify → UC4_DISCOUNT_DEPTH.csv")
