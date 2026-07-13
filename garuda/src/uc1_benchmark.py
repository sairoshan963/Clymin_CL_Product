#!/usr/bin/env python3
"""
USE CASE UC1 · Price benchmark v4 — PER-PLATFORM + guarded (every audit lesson encoded in veda + guards).
  RIVAL   = same subcategory + same FLAVOUR + same TIER (AI rival-set) + same PER-BOTTLE size (±pack_tolerance)
  COMPARE = PER PLATFORM (same-app; clients manage price per platform). ₹/unit = price/total-size × unit_mult.
  %vs     = vs the NAMED (cheapest) rival on that app — number and named anchor RECONCILE (audit #1).
  GUARDS  (thresholds in garuda-veda/uc_rules.json, checks in uc_guards.py, tests in garuda/tests/):
    • intra-row spread > max      → same product varies >1.5× across apps = bad match/un-expanded pack → HOLD (audit #2/#3)
    • rival-group spread > max     → group mixes tiers (₹80 vs ₹200) → HOLD, route to AI re-split (audit #4/#5)
  Held rows never ship a verdict → go to _uc1_verify.json. No silent bad numbers.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc1_benchmark.py
"""
import json, os
from collections import defaultdict
from uc_common import load, mad_outliers, dump_verify, size_band, write_csv
from uc_guards import rules as _rules, spread, standards_for

# ⛔ DEPRECATED (audit P0#1, 2026-07-12): UC1 is now the load_all path in `uc1_segmented.py`, which is the SOLE
# producer of UC1_PRICE_BENCHMARK.csv (per uc_rules.json uc_data_source.UC1="all"). This certified-data version
# used ~25% of the data and produced a CONTRADICTORY second UC1 for the same product — retired to guarantee ONE
# UC1 number. Kept for reference only; refuses to run so it can never clobber the live file.
raise SystemExit("[uc1_benchmark] DEPRECATED — run uc1_segmented.py (the single load_all UC1). See audit P0#1.")

R = _rules()
IN_LINE = R["in_line_pct"]; PACK_TOL = R["pack_tolerance"]
INTRA_MAX = R["intra_row_spread_max"]; GROUP_MAX = R["group_spread_max"]; MAD_K = R["anomaly_mad_k"]
APPS = ("blinkit", "instamart", "zepto")
def near_size(a, b): return bool(a and b and abs(a - b) / max(a, b) <= PACK_TOL)
def _u(p): return p.get("unit_size") or p.get("pack_size")

ctx = load()
UNIT_LABEL, UNIT_MULT, BANDS = ctx["unit_label"], ctx["unit_mult"], ctx["size_bands"]
# SIZE-STRATEGY: match rivals on the SAME DATA-DERIVED standard pack size (not a loose global ±25%).
# size_strategy.py derived each category's real pack sizes into veda; snap each size to its nearest standard
# (within size_snap_tol, to absorb scrape noise like 250 vs 255) → two products are "same size" only if they
# snap to the SAME standard. So drinks 750 and 1000 (different standards) no longer match. (Roshan: per-category)
SNAP_TOL = R.get("size_snap_tol", 0.1)
# per-SUBCATEGORY standards (Roshan: each subcat has its own size world); this legacy path snaps each product
# by ITS subcategory. size_strategy also writes an "_all" union used only when a subcat isn't derived yet.
def snap(s, sub=None):
    if not s: return None
    STDS = standards_for(R, ctx["category"], sub)
    if not STDS: return s
    best = min(STDS, key=lambda t: abs(t - s))
    return best if abs(best - s) / best <= SNAP_TOL else s   # oddball (no near standard) keeps its own size
def same_size(a, b, sub=None): return bool(a and b and snap(a, sub) == snap(b, sub))
gj = os.path.join(ctx["catdir"], "_uc1_rival_groups.json")
if not os.path.exists(gj):
    raise SystemExit(f"[UC1] missing {gj} — run uc1_rival_prep.py then the rival-set AI agent first.")
GRP = {}; GRPLABEL = {}
for _b in json.load(open(gj)):
    for _g in _b["groups"]:
        gk = f"{_b['bucket']} :: {_g['label']}"
        for cid in _g["cly_ids"]: GRP[cid] = gk; GRPLABEL[cid] = _g["label"]

prods = []
for pr in ctx["products"]:
    q = pr["pack_size"]
    if not q: continue
    rs_by = {a: round(d["price"] * UNIT_MULT / q, 1)
             for a, d in pr["apps"].items() if d["price"] and d["price"] > 0 and d["in_stock"]}
    if not rs_by: continue
    pr["_rs_by"] = rs_by; pr["_rs"] = min(rs_by.values())
    pr["_band"] = size_band(q, BANDS)
    pr["_key"] = GRP.get(pr["cly_id"], f"solo::{pr['cly_id']}"); pr["_grp"] = GRPLABEL.get(pr["cly_id"], "(no rival)")
    prods.append(pr)
buckets = defaultdict(list)
for pr in prods: buckets[pr["_key"]].append(pr)

rows = []; held = []
for pr in prods:
    # matched-pack: rival must match BOTH the per-bottle size AND the TOTAL pack size (±tol).
    # bottle-only isn't enough for multipacks — a 250×8 (2000ml) and a 300×4 (1200ml) have similar
    # bottles but different totals, so their ₹/unit differs by BULK economics, not pricing. (audit: pack-total)
    peers = [x for x in buckets[pr["_key"]]
             if x["brand"] != pr["brand"] and x.get("sugar") == pr.get("sugar")     # regular ≠ sugar-free
             and same_size(_u(pr), _u(x), pr["subcategory"]) and same_size(pr["pack_size"], x["pack_size"], pr["subcategory"])
             and spread(list(x["_rs_by"].values())) <= INTRA_MAX]                    # exclude a rival whose OWN
                                                                                     # per-app price is inconsistent (untrustworthy)
    base = {
        "cly_id": pr["cly_id"], "pincode": pr["pincode"], "city": pr["city"], "snapshot_date": pr["snapshot_date"],
        "subcategory": pr["subcategory"], "flavour": pr["flavour"], "sugar": pr["sugar"], "format": ("multipack" if pr["is_multipack"] else "single"),
        "size_band": pr["_band"], "rival_group": pr["_grp"], "brand": pr["brand"], "product": pr["product"],
        "pack_size": pr["pack_size"], "unit_size": pr["unit_size"], "pack_count": pr["pack_count"], "unit": UNIT_LABEL,
    }
    for a in APPS:                                       # fill per-app price/MRP/₹-unit for transparency (always)
        my = pr["_rs_by"].get(a)
        d = pr["apps"].get(a, {})
        base[f"{a}_price"] = d.get("price") or ""          # raw selling price (Yash "selling price")
        base[f"{a}_mrp"] = d.get("mrp") or ""              # MRP (Yash "MRP")
        base[f"{a}_rs"] = my if my is not None else ""
        base[f"{a}_vs_rivals_pct"] = ""; base[f"{a}_cheapest_rival"] = ""
    # GUARD (intra-row) — fires REGARDLESS of rivals: a product's own per-app ₹/unit varying >max means a
    # bad match / un-expanded pack (e.g. Oreo ×3 attached to a single). HOLD the whole row, never ship it.
    isp = spread(list(pr["_rs_by"].values()))
    if isp > INTRA_MAX:
        base["n_platforms_compared"] = 0
        base["verdict"] = "⚠️ held — per-app price inconsistent (verify)"
        base["confidence"] = (f"guard: per-app ₹/unit varies {isp:.1f}× (>{INTRA_MAX}) — likely a bad match or "
                              f"un-expanded multipack; held from any verdict, routed to verify")
        base["_above"] = False
        held.append({"cly_id": pr["cly_id"], "product": pr["product"], "brand": pr["brand"],
                     "rival_group": pr["_grp"], "reason": f"intra-row spread {isp:.2f}x", "per_app_rs": pr["_rs_by"]})
        rows.append(base); continue
    compared = []; above = []; below = []; inline = []; flags = []
    for a in APPS:
        my = pr["_rs_by"].get(a)
        rivs = [(x["brand"], x["_rs_by"][a]) for x in peers if a in x["_rs_by"]]
        if my is None or not rivs: continue
        cb, cv = min(rivs, key=lambda t: t[1])           # cheapest MATCHED-SIZE rival = the NAMED anchor
        base[f"{a}_cheapest_rival"] = f"{cb} {cv}"
        if spread([my] + [v for _, v in rivs]) > GROUP_MAX:   # GUARD: rival cohort too wide → hold
            flags.append(f"{a}:wide-group"); continue
        pct = round((my - cv) / cv * 100) if cv else 0        # vs the NAMED cheapest rival (reconciles)
        base[f"{a}_vs_rivals_pct"] = pct
        compared.append(a); (above if pct > IN_LINE else below if pct < -IN_LINE else inline).append(a)
    if compared:
        base["n_platforms_compared"] = len(compared)
        segs = []
        if above: segs.append("above on " + ",".join(above))
        if below: segs.append("below on " + ",".join(below))
        if inline: segs.append("in line on " + ",".join(inline))
        base["verdict"] = "; ".join(segs)
        base["confidence"] = ("⚠️ held on " + ",".join(flags)) if flags else ""
    else:
        napps = len(pr["apps"]); base["n_platforms_compared"] = 0
        if flags:
            base["verdict"] = "⚠️ held — verify"
            base["confidence"] = "guard held (" + ",".join(flags) + "): per-app price inconsistent or rival group too wide"
            held.append({"cly_id": pr["cly_id"], "product": pr["product"], "brand": pr["brand"],
                         "rival_group": pr["_grp"], "reason": ",".join(flags),
                         "per_app_rs": pr["_rs_by"]})
        else:
            base["verdict"] = "no rival in our data (coverage-limited)"
            base["confidence"] = (f"coverage-limited (product on {napps} app{'s' if napps > 1 else ''}); "
                                  f"a rival may exist in market but isn't in our scrape — NOT a market white-space claim")
    base["_above"] = bool(above)
    rows.append(base)

rows.sort(key=lambda r: (r["subcategory"], r["rival_group"], r["format"], -r["n_platforms_compared"]))
COLS = ["cly_id","pincode","city","snapshot_date","subcategory","flavour","sugar","format","size_band","rival_group",
        "brand","product","pack_size","unit_size","pack_count","unit",
        "blinkit_price","blinkit_mrp","blinkit_rs","blinkit_vs_rivals_pct","blinkit_cheapest_rival",
        "instamart_price","instamart_mrp","instamart_rs","instamart_vs_rivals_pct","instamart_cheapest_rival",
        "zepto_price","zepto_mrp","zepto_rs","zepto_vs_rivals_pct","zepto_cheapest_rival",
        "n_platforms_compared","verdict","confidence"]
write_csv(ctx["catdir"], "UC1_PRICE_BENCHMARK.csv", COLS, rows)

# anomaly + guard-held → AI-verify
bysub = defaultdict(list)
for pr in prods: bysub[pr["subcategory"]].append(pr)
anom = []
for sub, ps in bysub.items():
    for pr in mad_outliers(ps, lambda x: x["_rs"]):
        anom.append({"cly_id": pr["cly_id"], "subcategory": sub, "brand": pr["brand"], "product": pr["product"],
                     "pack_size": pr["pack_size"], "rs_per_unit": pr["_rs"], "unit": UNIT_LABEL,
                     "reason": "₹/unit outlier vs subcategory — check pack-size / match"})
dump_verify(ctx["catdir"], "uc1", anom + held)

above_any = sum(1 for r in rows if r["_above"])
rivaled = sum(1 for r in rows if r["n_platforms_compared"])
print(f"[{ctx['category']}] UC1 v4 (per-platform, guarded): {len(rows)} products · {rivaled} with same-app rivals "
      f"({above_any} above ≥1 app) · {len(held)} HELD by guards · {len(anom)} anomalies → _uc1_verify.json → UC1_PRICE_BENCHMARK.csv")
