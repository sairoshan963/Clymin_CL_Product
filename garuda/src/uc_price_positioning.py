#!/usr/bin/env python3
"""
UC1 · PRICE BENCHMARK (Yash's sheet name) — a.k.a. Competitive Price Positioning (his PRD wording). 2026-07-13.
"For each client product, identify comparable competitor products (segment, format, size, price proximity),
normalize prices to a common unit (₹/L or ₹/100g), and determine whether the client's product is priced
above / below / at-par with competitors across each retailer." NOT price comparison, NOT product matching,
NOT same-product. Built from ALL in-stock listings (load_all) + AI SEGMENT classification. It does NOT need
cross-app matching (a rival is a DIFFERENT product; see uc1-data-waste audit).
Rivals = same SEGMENT (AI type) + sugar + standard-size + format + PRICE-PROXIMITY (within price_proximity_max×
on ₹/unit), on the SAME app, different brand. NO tier — the tier system was deleted; price separates value/premium.

MATCH LEVEL: exact = a same-FLAVOUR rival exists (Coke vs Pepsi, tightest) · category = no flavour-twin, widened
to same segment (labelled). Rivals matched WITHIN a subcategory, but the OUTPUT is ONE file PER CATEGORY
(subcategory is a column) — 1 use case = 1 file per category (Roshan).
Run: GARUDA_CATEGORY=<cat> python3 uc_price_positioning.py  → PRICE_POSITIONING.csv
"""
import os, json, csv, glob, hashlib
from collections import defaultdict
from uc_common import load_all, size_band, ai_status2, unit_for, unit_for_product
from uc_guards import rules as _rules, spread, standards_for

R = _rules()
INTRA = R["intra_row_spread_max"]
IN_LINE = R["in_line_pct"]                 # gap within ±this% = "in line" (from veda, not hardcoded)
PROX = R.get("price_proximity_max", 2.0)   # a rival's ₹/unit must be within this factor of mine (replaces tier)
SNAP_TOL = R.get("size_snap_tol", 0.1)
APPS = ("blinkit", "instamart", "zepto")
RIVAL_ROWS = []   # rivals-only companion output: one row per (your product × real rival)

ctx = load_all(); CAT = ctx["category"]; MULT = ctx["unit_mult"]   # MULT = category default; per-subcat resolved in build_sub
# AI-VERIFY: match-check verdicts for RISKY (|vs-avg|>=40%) rows — bad-match rows get HELD (misleading # not shown)
_MV = {}
_mvp = os.path.join(os.path.dirname(ctx["catdir"]), "_uc1_match_verdicts.json")
if os.path.exists(_mvp): _MV = json.load(open(_mvp))
_MV2 = {}    # judge #2 (skeptic) — double-verify: bad-match if EITHER judge flags it
_mvp2 = os.path.join(os.path.dirname(ctx["catdir"]), "_uc1_match_verdicts2.json")
if os.path.exists(_mvp2): _MV2 = json.load(open(_mvp2))
def _mvkey(cly): return hashlib.md5((CAT + str(cly)).encode()).hexdigest()[:12]
_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
if not os.path.exists(_af): print(f"⚠️  [positioning] no _brand_aliases.json for {CAT} — brands NOT canonicalized, a brand could self-compare.")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon_brand(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())

STDS = []                                                  # set per-subcategory inside build_sub
def snap(s):
    if not s or not STDS: return s
    b = min(STDS, key=lambda t: abs(t - s)); return b if abs(b - s) / b <= SNAP_TOL else s
def same_size(a, b): return bool(a and b and snap(a) == snap(b))
def nf(p):                                                 # "regular"/blank flavour inherits the segment
    f = (p.get("flavour") or "").strip().lower()
    return f if f and f != "regular" else p["_seg"]

def build_sub(sub, seg):
    global STDS
    STDS = standards_for(R, CAT, sub)                      # this subcategory's OWN standard sizes
    _ubands = unit_for(ctx, sub)[3]                        # subcat size bands (for size_band labels)
    prods = []
    for pr in ctx["products"]:
        if pr["subcategory"] != sub: continue
        # DB source carries the resolved segment on the product; else join _segments by content key (fallback ALL-N)
        c = ({"type": pr["segment_db"]} if pr.get("segment_db")
             else seg.get(pr.get("seg_key")) or seg.get(pr["cly_id"]))
        if not c or c.get("type") in ("", "exclude"): continue
        pr["brand"] = canon_brand(pr["brand"])
        if c.get("brand"): pr["brand"] = c["brand"]
        q = pr["pack_size"]
        if not q: continue                        # no size → can't compute ₹/unit (old loader filtered these at load)
        # PER-PRODUCT unit: a powder (grams) inside a ₹/litre drinks subcat is priced ₹/100g, not ₹/litre.
        pl, pm, pmeas, _ = unit_for_product(ctx, sub, pr.get("measure"))
        pr["_ulabel"] = pl; pr["_measure"] = pmeas
        rs = {a: round(d["price"] * pm / q, 1) for a, d in pr["apps"].items() if d["price"] and d["price"] > 0}
        if not rs: continue
        pr["_rs"] = rs; pr["_seg"] = c["type"]
        # measure in the key → grams-priced and ml-priced products never share a rival bucket
        pr["_key"] = (c["type"], pr["sugar"], "multi" if pr["is_multipack"] else "single", pmeas)   # NO tier
        prods.append(pr)
    buckets = defaultdict(list)
    for pr in prods: buckets[pr["_key"]].append(pr)

    def peers_of(pr):
        return [x for x in buckets[pr["_key"]]
                if x["brand"].lower() != pr["brand"].lower()
                and same_size(pr["unit_size"], x["unit_size"]) and same_size(pr["pack_size"], x["pack_size"])
                and spread(list(x["_rs"].values())) <= INTRA]

    out = []
    for pr in prods:
        cands = peers_of(pr)
        exact = [x for x in cands if nf(x) == nf(pr)]
        rivals = exact if exact else cands
        level = "exact" if exact else ("category" if cands else "")
        isp = spread(list(pr["_rs"].values()))
        row = {"cly_id": pr["cly_id"], "pincode": pr["pincode"], "city": pr["city"], "snapshot_date": pr["snapshot_date"],
               "subcategory": sub, "brand": pr["brand"], "product": pr["product"], "segment": pr["_seg"],
               "flavour": pr.get("flavour"), "sugar": pr["sugar"], "format": "multipack" if pr["is_multipack"] else "single",
               "measure": pr["_measure"], "benchmark_unit": pr["_ulabel"],
               "match_level": "", "unit_size": pr["unit_size"], "pack_count": pr["pack_count"],
               "size_band": size_band(pr["pack_size"], _ubands)}
        ncmp = 0; above = []; below = []; verdict = ""
        if isp > INTRA:
            verdict = f"held: per-app price inconsistent — ₹/unit varies {isp:.1f}× (>{INTRA}) across apps — likely a bad match"
        for a in APPS:
            d = pr["apps"].get(a, {})
            row[f"{a}_price"] = d.get("price") if d else ""
            row[f"{a}_mrp"] = d.get("mrp") if d else ""
            rs = pr["_rs"].get(a); row[f"{a}_rs"] = rs if rs else ""
            row[f"{a}_rival_avg"] = ""; row[f"{a}_vs_rivals_pct"] = ""; row[f"{a}_cheapest_rival"] = ""
            row[f"{a}_rival_count"] = ""; row[f"{a}_gap_rs"] = ""
            if verdict.startswith("held") or rs is None: continue
            # PRICE-PROXIMITY: a rival counts only if its ₹/unit is within PROX× of mine (price = the separator)
            apeers = [(x["brand"], x["_rs"][a]) for x in rivals
                      if a in x["_rs"] and (1 / PROX) <= x["_rs"][a] / rs <= PROX]
            if not apeers: continue
            # B3 = benchmark vs the rival AVERAGE (price index), cheapest kept as context (Roshan+Yash confirmed)
            avg = sum(v for _, v in apeers) / len(apeers)
            cb, cv = min(apeers, key=lambda t: t[1])
            pct = round((rs - avg) / avg * 100)
            row[f"{a}_rival_avg"] = round(avg, 1); row[f"{a}_vs_rivals_pct"] = pct
            row[f"{a}_cheapest_rival"] = f"{cb} {cv}"
            row[f"{a}_rival_count"] = len(apeers)              # how many rivals back the average (trust signal)
            row[f"{a}_gap_rs"] = round(rs - avg, 1)            # absolute ₹/unit gap (+ above / − below), not just %
            ncmp += 1
            if pct > IN_LINE: above.append(a)          # AT-PAR band = ±IN_LINE% (veda); beyond = above/below
            elif pct < -IN_LINE: below.append(a)
        row["match_level"] = level if ncmp else ""
        row["n_platforms_compared"] = ncmp
        _fv = " · flavour varies" if level == "category" else ""
        if not verdict:
            if ncmp == 0: verdict = "no rival in our data (uncontested / white space)"
            elif above and not below: verdict = f"ABOVE rivals on {','.join(above)}" + _fv
            elif below and not above: verdict = f"BELOW rivals on {','.join(below)}" + _fv
            elif above and below: verdict = f"ABOVE on {','.join(above)} · BELOW on {','.join(below)}" + _fv
            else: verdict = "AT PAR with rivals" + _fv
        row["verdict"] = verdict
        # AI match-check — DOUBLE-verify (judge#1 + judge#2). bad-match if EITHER flags it → HOLD the number.
        k = _mvkey(pr["cly_id"])
        v1 = _MV.get(k, {}).get("verdict", ""); v2 = _MV2.get(k, {}).get("verdict", "")
        status = ai_status2(v1, v2)
        row["ai_match_check"] = status
        if status == "artifact":
            row["verdict"] = "HELD — AI flagged bad rival match (verify): " + (_MV.get(k, {}).get("reason", "") or _MV2.get(k, {}).get("reason", ""))
        elif status == "verify-1judge":
            row["verdict"] = row["verdict"] + " (1 of 2 AI judges confirmed — tentative)"
        out.append(row)

        # ---- RIVALS-ONLY emission: for THIS product, list its real rivals (nothing else) ----
        # A real rival = same basket AND within price-proximity (PROX×) on at least one shared app.
        seen_r = set()
        for x in rivals:
            if x["cly_id"] == pr["cly_id"] or x["cly_id"] in seen_r: continue
            near = any(a in x["_rs"] and a in pr["_rs"] and (1 / PROX) <= x["_rs"][a] / pr["_rs"][a] <= PROX
                       for a in APPS)
            if not near: continue
            seen_r.add(x["cly_id"])
            RIVAL_ROWS.append({
                "subcategory": sub,
                "your_brand": pr["brand"], "your_product": pr["product"],
                "rival_brand": x["brand"], "rival_product": x["product"],
                "match": "exact" if nf(x) == nf(pr) else "category",
            })
    return out

# ONE file per CATEGORY — loop every subcategory that has a segments file, merge into a single output.
all_rows = []
subs = sorted(os.path.basename(f).replace("_segments_", "").replace(".json", "")
              for f in glob.glob(os.path.join(ctx["catdir"], "_segments_*.json")))
for sub in subs:
    seg = {c["id"]: c for c in json.load(open(os.path.join(ctx["catdir"], f"_segments_{sub}.json")))}
    all_rows += build_sub(sub, seg)

# D4 — plain-English ACTION per row (Yash's sheet emphasises measurable impact → turn the number into an action)
for r in all_rows:
    v = r.get("verdict", "")
    if v.startswith("HELD"):         r["action"] = "verify match — AI flagged this rival comparison as unreliable"
    elif v.startswith("held"):       r["action"] = "check — inconsistent pricing across apps"
    elif "no rival" in v:            r["action"] = "uncontested here — no rival to price against"
    elif v.startswith("ABOVE on") and "BELOW" in v: r["action"] = "mixed — above on some apps, below on others; align pricing"
    elif v.startswith("ABOVE"):      r["action"] = "priced above rivals — consider closing the gap to win volume"
    elif v.startswith("BELOW"):      r["action"] = "priced below rivals — competitive (room to raise)"
    else:                            r["action"] = "at par with rivals — hold"

cols = ["cly_id", "pincode", "city", "snapshot_date", "subcategory", "brand", "product", "segment", "flavour", "sugar",
        "format", "measure", "benchmark_unit", "match_level", "unit_size", "pack_count", "size_band"] + \
       [f"{a}_{k}" for a in APPS for k in ("price", "mrp", "rs", "rival_avg", "gap_rs", "vs_rivals_pct", "rival_count", "cheapest_rival")] + \
       ["n_platforms_compared", "ai_match_check", "verdict", "action"]
out = os.path.join(ctx["catdir"], "UC1_PRICE_BENCHMARK.csv")   # ONE per-category file (Yash's name: "UC1 Price Benchmark")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(all_rows)
# remove old-named files to keep the dir clean
for pat in ("UC1_PRICE_BENCHMARK_ALL_*.csv", "PRICE_POSITIONING.csv"):
    for old in glob.glob(os.path.join(ctx["catdir"], pat)):
        os.remove(old)

# C5 — LONG / CLIENT view: ONE row per product × platform (matches Yash's PRD table). Wide file above is the analyst view.
# Unit columns are GENERIC (your_rs_per_unit) + an explicit benchmark_unit column per row — because a mixed-unit
# category (tea-coffee) benchmarks powders per 100g but ready-to-drink per litre in the SAME file.
long_rows = []
for r in all_rows:
    if str(r.get("verdict", "")).lower().startswith("held"): continue   # held (inconsistent OR AI bad-match) → not shown to client
    for a in APPS:
        price = r.get(f"{a}_price"); myrs = r.get(f"{a}_rs")
        if not price or myrs in ("", None): continue                # product not listed/priced on this app → no row
        pct = r.get(f"{a}_vs_rivals_pct"); avg = r.get(f"{a}_rival_avg")
        if avg in ("", None):                                       # listed but no rival on this app
            pos, act = "no rival on this app (uncontested)", "uncontested here"
        else:
            p = float(pct)
            pos = "ABOVE rivals" if p > IN_LINE else ("BELOW rivals" if p < -IN_LINE else "AT PAR")
            pos += " · flavour varies" if r["match_level"] == "category" else ""
            act = ("priced above rivals — consider closing the gap" if p > IN_LINE
                   else ("priced below rivals — competitive" if p < -IN_LINE else "at par — hold"))
        long_rows.append({
            "cly_id": r["cly_id"], "pincode": r["pincode"], "city": r["city"], "snapshot_date": r["snapshot_date"],
            "subcategory": r["subcategory"], "brand": r["brand"], "product": r["product"], "segment": r["segment"],
            "flavour": r["flavour"], "sugar": r["sugar"], "format": r["format"], "measure": r["measure"],
            "unit_size": r["unit_size"], "pack_count": r["pack_count"], "match_level": r["match_level"],
            "platform": a, "your_price": price, "benchmark_unit": r.get("benchmark_unit", ""),
            "your_rs_per_unit": myrs, "rival_avg_per_unit": avg,
            "gap_rs_per_unit": r.get(f"{a}_gap_rs", ""), "vs_rivals_pct": pct,
            "rival_count": r.get(f"{a}_rival_count", ""), "cheapest_rival": r.get(f"{a}_cheapest_rival", ""),
            "position": pos, "action": act,
        })
lcols = ["cly_id", "pincode", "city", "snapshot_date", "subcategory", "brand", "product", "segment", "flavour",
         "sugar", "format", "measure", "unit_size", "pack_count", "match_level", "platform", "your_price",
         "benchmark_unit", "your_rs_per_unit", "rival_avg_per_unit", "gap_rs_per_unit", "vs_rivals_pct",
         "rival_count", "cheapest_rival", "position", "action"]
lout = os.path.join(ctx["catdir"], "UC1_PRICE_BENCHMARK_CLIENT.csv")
with open(lout, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=lcols, extrasaction="ignore"); w.writeheader(); w.writerows(long_rows)

# RIVALS-ONLY companion file — for every product, just its rivals (no prices, no extra).
rcols = ["subcategory", "your_brand", "your_product", "rival_brand", "rival_product", "match"]
rout = os.path.join(ctx["catdir"], "PRODUCT_RIVALS.csv")
with open(rout, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rcols); w.writeheader(); w.writerows(RIVAL_ROWS)

wr = [r for r in all_rows if r["n_platforms_compared"]]
ex = sum(1 for r in wr if r["match_level"] == "exact"); cat = sum(1 for r in wr if r["match_level"] == "category")
print(f"[{CAT}] UC1 Price Benchmark: {len(subs)} subcats · {len(all_rows)} products · {len(wr)} with rival ({ex} 🟢 / {cat} 🟡) · {len(all_rows)-len(wr)} no-rival → UC1_PRICE_BENCHMARK.csv")
print(f"[{CAT}] UC1 CLIENT (long): {len(long_rows)} product×platform rows → UC1_PRICE_BENCHMARK_CLIENT.csv")
print(f"[{CAT}] Product Rivals: {len(RIVAL_ROWS)} (product × rival) pairs → PRODUCT_RIVALS.csv")
