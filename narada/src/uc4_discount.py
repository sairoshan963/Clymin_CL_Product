#!/usr/bin/env python3
"""
USE CASE UC4 · Discount & Offer Depth.
Yash: "Track discount % (selling price vs MRP) per product and how deep rivals go." Buyer: Trade-marketing.
Discount % = (MRP - selling price) / MRP, per platform, per IN-STOCK product.
UC4 is a SAME-app metric (MRP vs price on one app) → it does NOT need cross-app matching, so it uses
load_all() (every in-stock listing), not the certified subset — else it bins ~75% of the data (audit uc1-data-waste).
(The "how deep RIVALS go" + "over time" parts wait on Yash's rival definition + time-series — see batch.)
Run: NARADA_CATEGORY=cold-drinks-juices python3 uc4_discount.py
"""
from uc_common import load_all, write_csv, mad_outliers, dump_verify, ai_verdict, ai_verdict2, ai_status2
from uc_guards import thresholds_for

def disc(mrp, price):
    return round((mrp - price) / mrp * 100) if (mrp and price and mrp > 0 and price <= mrp) else None

ctx = load_all()
_T = thresholds_for("UC4", ctx["category"])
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
    d = {}; mrps = []
    for p, a in pr["apps"].items():
        dv = disc(a["mrp"], a["price"])
        if dv is not None and p not in d: d[p] = dv
        if a["mrp"]: mrps.append(a["mrp"])
    if not d: continue
    deep_app = max(d, key=d.get); maxd = d[deep_app]
    verdict = "deep" if maxd >= _T["deep"] else ("moderate" if maxd >= _T["moderate"] else "shallow")
    mrp_consistent = "yes" if (len(set(mrps)) <= 1) else "no (check UC5 - discount may be inflated)"
    _risky = ("no" in mrp_consistent) or maxd >= 70                    # fake-MRP suspect OR extreme → AI-check
    ai = ai_status2(ai_verdict("UC4", ctx["category"], pr.get("cly_id")),
                    ai_verdict2("UC4", ctx["category"], pr.get("cly_id"))) if _risky else ""
    if ai == "artifact":
        verdict = "⚠ AI: discount likely fake/pack-mixup — verify (" + verdict + ")"
    rows.append({**pr,
        "format": "multipack" if pr.get("is_multipack") else "single",   # explicit single vs pack-of-N (clarity)
        "measure": ctx["measure"],   # ml (volume) or g (weight) — so sizes aren't bare numbers
        "blinkit_disc_pct": d.get("blinkit", ""), "instamart_disc_pct": d.get("instamart", ""), "zepto_disc_pct": d.get("zepto", ""),
        "deepest_discount_pct": maxd, "deepest_app": deep_app, "verdict": verdict, "mrp_consistent": mrp_consistent, "ai_check": ai})

rows.sort(key=lambda r: -r["deepest_discount_pct"])
COLS = ["cly_id","pincode","city","snapshot_date","subcategory","brand","product",
        "format","measure","unit_size","pack_count","pack_size",
        "blinkit_disc_pct","instamart_disc_pct","zepto_disc_pct","deepest_discount_pct","deepest_app","verdict","mrp_consistent","ai_check"]
write_csv(ctx["catdir"], "UC4_DISCOUNT_DEPTH.csv", COLS, rows)

# ANOMALY ALARM → AI-VERIFY: an extreme discount (high outlier) may be a real clearance OR an
# inflated-MRP / price error — flag the high-side statistical outliers for the AI judge.
disc = lambda x: x["deepest_discount_pct"]
vals = sorted(disc(r) for r in rows); med = vals[len(vals) // 2] if vals else 0
anom = [{"cly_id": r["cly_id"], "subcategory": r["subcategory"], "brand": r["brand"], "product": r["product"],
         "deepest_discount_pct": r["deepest_discount_pct"], "deepest_app": r["deepest_app"],
         "mrp_consistent": r["mrp_consistent"], "reason": "extreme discount outlier — real clearance or MRP/price error?"}
        for r in mad_outliers(rows, disc) if disc(r) > med]
n = dump_verify(ctx["catdir"], "uc4", anom)
deep = sum(1 for r in rows if r["verdict"] == "deep")
print(f"[{ctx['category']}] UC4: {len(rows)} products with a discount · {deep} DEEP (>=25%) · 🔔 {n} extreme-discount anomalies → AI-verify → UC4_DISCOUNT_DEPTH.csv")
