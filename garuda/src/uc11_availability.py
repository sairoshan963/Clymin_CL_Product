#!/usr/bin/env python3
"""
USE CASE UC11 · Out-of-stock / availability tracking (point-in-time).
Yash: "Track stock/OOS on top products across platforms — an OOS product sends shoppers to rivals."
Buyer: Supply-chain / Key-accounts. Uses the REAL `in_stock` flag per CERTIFIED matched product.
Honest scope: POINT-IN-TIME only (who's OOS right now, on which app). The "over time" half
(restock SPEED, % time OOS) needs Akash time-series — flagged, not faked.
NOTE: a not-listed app is left BLANK, never called "OOS" — we only assert OOS when in_stock=False.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc11_availability.py
"""
from uc_common import load, write_csv, dump_verify, unit_for

APPS = ("blinkit", "instamart", "zepto")
ctx = load()
rows = []
for pr in ctx["products"]:
    in_on = [a for a in APPS if a in pr["apps"] and pr["apps"][a]["in_stock"]]
    oos_on = [a for a in APPS if a in pr["apps"] and not pr["apps"][a]["in_stock"]]
    if not in_on and not oos_on: continue
    if oos_on and in_on:
        verdict = f"OOS on {','.join(oos_on)} — push restock (in stock on {','.join(in_on)})"
    elif oos_on and not in_on:
        verdict = "fully OUT of stock on all listed apps"
    else:
        verdict = "in stock everywhere listed"
    def cell(a):  # in / OOS / blank(not listed)
        if a not in pr["apps"]: return ""
        return "in stock" if pr["apps"][a]["in_stock"] else "OOS"
    # honesty guard (rule, not AI): an OOS can be a real stock-out OR a scrape miss. If in-stock on ANOTHER app,
    # the OOS is more trustworthy (product exists, just out here); if OOS/blank everywhere, could be a scrape gap.
    caveat = ""
    if oos_on and not in_on:
        caveat = "verify — OOS on all listed apps could be a scrape gap, not a true stock-out"
    elif oos_on:
        caveat = "OOS trustworthy (in stock on another app)"
    rows.append({**pr,
        "format": "multipack" if pr.get("is_multipack") else "single",   # explicit single vs pack-of-N (clarity)
        "measure": unit_for(ctx, pr["subcategory"])[2],   # ml (volume) or g (weight) — so sizes aren't bare numbers
        "blinkit_stock": cell("blinkit"), "instamart_stock": cell("instamart"), "zepto_stock": cell("zepto"),
        "in_stock_on": ",".join(in_on), "out_of_stock_on": ",".join(oos_on),
        "oos_count": len(oos_on), "verdict": verdict, "data_caveat": caveat})

# actionable (OOS somewhere) first, then by how many apps are OOS
rows.sort(key=lambda r: (-1 if r["oos_count"] else 0, -r["oos_count"], r["subcategory"]))
COLS = ["cly_id","pincode","city","snapshot_date","subcategory","brand","product",
        "format","measure","unit_size","pack_count","pack_size",
        "blinkit_stock","instamart_stock","zepto_stock","in_stock_on","out_of_stock_on","verdict","data_caveat"]
write_csv(ctx["catdir"], "UC11_AVAILABILITY.csv", COLS, rows)

# ANOMALY ALARM → AI-VERIFY: "fully OUT on all listed apps" is the risky row — is it a genuine
# supply outage, a DELISTED product, or a match/data glitch? Flag for the AI judge.
anom = [{"cly_id": r["cly_id"], "subcategory": r["subcategory"], "brand": r["brand"], "product": r["product"],
         "blinkit_stock": r["blinkit_stock"], "instamart_stock": r["instamart_stock"], "zepto_stock": r["zepto_stock"],
         "reason": "fully OOS on all listed apps — genuine outage, delisted, or data glitch?", "detail": r["detail"]}
        for r in rows if "fully OUT" in r["verdict"]]
n = dump_verify(ctx["catdir"], "uc11", anom)
oos_any = sum(1 for r in rows if r["oos_count"])
fully = sum(1 for r in rows if "fully OUT" in r["verdict"])
print(f"[{ctx['category']}] UC11: {len(rows)} matched products · {oos_any} OOS on ≥1 app · 🔔 {fully} fully-OOS anomalies → AI-verify → UC11_AVAILABILITY.csv")
