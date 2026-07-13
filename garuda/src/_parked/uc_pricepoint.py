#!/usr/bin/env python3
# PARKED 2026-07-13 (Roshan): Yash's ask is to TRACK whether ₹5/10/20 points HOLD *over time* — that needs
# time-series (repeat scrapes), which we don't have. A single-snapshot "current state" version isn't what
# Yash asked, so it was removed from the working set. UN-PARK when Akash delivers repeat scrapes (then it
# compares snapshots to show erosion). Blocked alongside UC3/UC6/UC9.
"""
PRICE-POINT INTEGRITY (Yash's Cold Drinks sheet): "Track whether key impulse price-points (₹5/₹10/₹20) hold
across rivals." In India shoppers grab a ₹5/₹10/₹20 pack on reflex — if a brand drifts to ₹12/₹22 it loses the
impulse buy. This is a COUNTING/state report (who currently sits AT each impulse point per segment), so — like
UC7 share — it carries an honest rule caveat, not the AI double-verify used for judgment reports.
Single-snapshot = CURRENT state; "holds over time" needs time-series (Akash). Buyer: Trade-marketing manager.
Run: GARUDA_CATEGORY=<cat> python3 uc_pricepoint.py  → UC_PRICE_POINT_INTEGRITY.csv
"""
import os, json, math
from collections import defaultdict
from uc_common import load_all, write_csv

POINTS = [5, 10, 20]                                   # Yash's key impulse price-points
NEAR = 0.15                                            # within +15% above a point = "just above" (drifted off it)
ctx = load_all(); CAT = ctx["category"]

_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())

# cheapest live selling price per product (the price a shopper actually sees at its lowest)
prods = []
for pr in ctx["products"]:
    ps = [d["price"] for d in pr["apps"].values() if d.get("price") and d["price"] > 0]
    if not ps: continue
    prods.append({"sub": pr["subcategory"], "brand": canon(pr["brand"]), "price": min(ps),
                  "product": pr["product"]})

def bucket(price):
    """which impulse point does this price relate to: exact hold, just-above (drifted), or none."""
    for p in POINTS:
        if abs(price - p) < 0.5: return (p, "holds")
        if p < price <= p * (1 + NEAR): return (p, "just-above")
    return (None, None)

# per (sub, point): brands holding it · brands drifted just-above · all brands in that sub (denominator)
hold = defaultdict(set); drift = defaultdict(set); sub_brands = defaultdict(set)
for r in prods:
    sub_brands[r["sub"]].add(r["brand"])
    p, st = bucket(r["price"])
    if st == "holds": hold[(r["sub"], p)].add(r["brand"])
    elif st == "just-above": drift[(r["sub"], p)].add(r["brand"])

rows = []
for sub in sorted(sub_brands):
    for p in POINTS:
        h = sorted(hold[(sub, p)]); d = sorted(drift[(sub, p)])
        if not h and not d: continue                   # this point simply isn't relevant to this segment
        n = len(h)
        health = ("healthy — impulse point well held" if n >= 3 else
                  ("thin — only a couple hold it" if n >= 1 else "ABSENT — no brand holds this point (drifted up)"))
        opp = (f"₹{p} impulse point: {n} brand(s) hold it" + (f"; {len(d)} sit just above (₹{p}+) and could drop to capture impulse buyers" if d else ""))
        rows.append({
            "pincode": ctx["pincode"], "city": ctx["city"], "snapshot_date": ctx["snapshot_date"],
            "subcategory": sub.replace("-", " ").title(), "price_point": f"₹{p}",
            "brands_holding_n": n, "brands_holding": ", ".join(h[:8]) + (f" +{len(h)-8}" if len(h) > 8 else ""),
            "brands_just_above": ", ".join(d[:6]) + (f" +{len(d)-6}" if len(d) > 6 else ""),
            "health": health, "note": opp,
            "data_caveat": "current snapshot only — whether the point HOLDS over time needs repeat scrapes (time-series)",
        })

rows.sort(key=lambda r: (r["subcategory"], r["price_point"]))
COLS = ["pincode", "city", "snapshot_date", "subcategory", "price_point", "brands_holding_n",
        "brands_holding", "brands_just_above", "health", "note", "data_caveat"]
write_csv(ctx["catdir"], "UC_PRICE_POINT_INTEGRITY.csv", COLS, rows)
from collections import Counter as _C
hb = _C(r["health"].split(" —")[0].split(" (")[0] for r in rows)
print(f"[{CAT}] Price-point integrity: {len(rows)} segment×point rows · {dict(hb)} → UC_PRICE_POINT_INTEGRITY.csv")
