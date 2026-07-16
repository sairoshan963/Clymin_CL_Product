#!/usr/bin/env python3
"""
PACK-SIZE & FORMAT gap (Yash's Cold Drinks sheet — separate use case; the "size gap" was moved OUT of UC10 here).
For each brand, within a segment it plays in: which pack SIZES (e.g. 250ml single-serve, 2L family) and which
FORMATS (single vs multipack) do price-comparable RIVALS offer that this brand does NOT?
Rides the SAME rival discipline as UC1/UC10: same segment · same beverage family · price-proximity (2×) ·
different parent (siblings excluded). Buyer: Category / Product manager.
Run: GARUDA_CATEGORY=<cat> python3 uc_packsize.py  → UC_PACKSIZE_FORMAT.csv
"""
import os, json, glob, hashlib
from collections import defaultdict
from uc_common import load_all, write_csv, unit_for, load_segments, segment_of, assert_segment_coverage
from uc_guards import rules as _rules, standards_for, thresholds_for

R = _rules()
APPS = ("blinkit", "instamart", "zepto")
MIN_RIVALS = 2                      # a gap needs >= this many distinct rival brands offering the size/format
SNAP_TOL = R.get("size_snap_tol", 0.1)
COV_MIN = R.get("uc10_verify", {}).get("min_brand_skus", 3)
ctx = load_all(); CAT = ctx["category"]; MULT = ctx["unit_mult"]; MEAS = ctx["measure"]
PROX = R.get("price_proximity_max", 2.0)
_STRONG = thresholds_for("UC10", CAT).get("strong", 3)

# ---- shared lookups (mirror UC1/UC10) ----
_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())
_pf = os.path.join(os.path.dirname(os.path.dirname(ctx["catdir"])), "garuda-veda", "parent_company.json")
PARENT = {k.lower(): v for k, v in json.load(open(_pf)).get("brand_parent", {}).items()} if os.path.exists(_pf) else {}
def parent_of(b): return PARENT.get((b or "").strip().lower(), (b or "").strip())
_ff = os.path.join(os.path.dirname(os.path.dirname(ctx["catdir"])), "garuda-veda", "segment_families.json")
FAM = json.load(open(_ff)).get("families", {}) if os.path.exists(_ff) else {}
def family_of(s): return FAM.get(s, s)

STDS = []
def snap(s, sub):
    stds = standards_for(R, CAT, sub)
    if not s or not stds: return s
    b = min(stds, key=lambda t: abs(t - s)); return b if abs(b - s) / b <= SNAP_TOL else s

seg = load_segments(ctx["catdir"], ctx["subs"])            # centralized loader (uc_common)
assert_segment_coverage(ctx["products"], seg, "uc_packsize")   # FAIL LOUD if the join silently breaks

# per (sub,seg,brand): sizes & formats offered · per (sub,seg): size/format -> brands · brand price levels
sb_sizes = defaultdict(set); sb_formats = defaultdict(set)
seg_size_brands = defaultdict(lambda: defaultdict(set)); seg_fmt_brands = defaultdict(lambda: defaultdict(set))
seg_brands = defaultdict(lambda: defaultdict(set)); brand_segs = defaultdict(lambda: defaultdict(set))
brand_lv = defaultdict(list)                                        # (sub,seg,brand) -> [₹/unit]
brand_skus = defaultdict(int)                                       # (sub,brand) SKU count (coverage)

for pr in ctx["products"]:
    c = segment_of(pr, seg)                                   # canonical join (uc_common) — seg_key/cly_id
    if not c or c.get("type") == "exclude": continue
    if not pr.get("unit_size"): continue
    prices = [d["price"] for d in pr["apps"].values() if d.get("price") and d["price"] > 0]
    if not prices: continue
    sub, s, b = pr["subcategory"], c["type"], canon(pr["brand"])
    usz = snap(pr["unit_size"], sub)                               # per-item size (250ml single-serve etc.)
    fmt = "multipack" if pr.get("is_multipack") else "single"
    seg_brands[sub][s].add(b); brand_segs[sub][b].add(s)
    sb_sizes[(sub, s, b)].add(usz); sb_formats[(sub, s, b)].add(fmt)
    seg_size_brands[(sub, s)][usz].add(b); seg_fmt_brands[(sub, s)][fmt].add(b)
    if pr.get("pack_size"):
        brand_lv[(sub, s, b)].append(min(prices) * unit_for(ctx, sub)[1] / pr["pack_size"])   # per-subcat unit_mult
    brand_skus[(sub, b)] += 1

def _med(xs): xs = sorted(xs); return xs[len(xs)//2] if xs else None
def price_ok(sub, s, brand, rival):                                 # rival price-comparable within PROX×
    lb, lr = _med(brand_lv[(sub, s, brand)]), _med(brand_lv[(sub, s, rival)])
    if not lb or not lr: return True
    return (1/PROX) <= lr/lb <= PROX

rows = []
def add(sub, s, brand, gtype, opp, rivals, mine):
    myp = parent_of(brand)
    rv = sorted(r for r in rivals if r.lower() != brand.lower() and parent_of(r) != myp)   # true rivals, no siblings
    if len(rv) < MIN_RIVALS: return
    riv_txt = ", ".join(rv[:6]) + (f" +{len(rv)-6} more" if len(rv) > 6 else "")
    cov = brand_skus[(sub, brand)]
    conf = "high" if cov >= COV_MIN and len(rv) >= _STRONG else "low"
    rows.append({
        "pincode": ctx["pincode"], "city": ctx["city"], "snapshot_date": ctx["snapshot_date"],
        "subcategory": sub.replace("-", " ").title(), "brand": brand, "type": gtype,
        "your_range": mine or "—",                              # what the brand ALREADY sells → gap = have (this) vs missing (opportunity)
        "opportunity": opp, "rivals_who_have_it": riv_txt, "rival_count": len(rv),
        "priority": "STRONG" if len(rv) >= _STRONG else "Worth checking",
        "data_caveat": "based on scraped sizes — a size we didn't capture would show as a false gap"
                       + ("" if conf == "high" else " · LOW confidence (thin coverage of this brand)"),
        "_conf": conf,
    })

for sub in ctx["subs"]:
    for s, brs in seg_brands[sub].items():
        comp_all = brs
        for brand in brs:
            comp = {r for r in comp_all if r != brand and price_ok(sub, s, brand, r)}
            # SIZE gap — a per-item size rivals offer that this brand doesn't
            mine_sizes = sb_sizes[(sub, s, brand)]
            miss = []
            riv_union = set()
            for sz, bset in seg_size_brands[(sub, s)].items():
                if sz in mine_sizes: continue
                riv = (bset & comp) - {brand}
                if len(riv) >= MIN_RIVALS:
                    miss.append(sz); riv_union |= riv
            if miss:
                szs = " / ".join(f"{int(x)}{unit_for(ctx, sub)[2]}" for x in sorted(miss))   # per-subcat measure (g vs ml)
                _mine = " / ".join(f"{int(x)}{unit_for(ctx, sub)[2]}" for x in sorted(mine_sizes)) if mine_sizes else ""
                add(sub, s, brand, "Size",
                    f"📏 Missing pack size(s) {szs} in {s.replace('-',' ').title()} — rivals sell them, you don't. Consider adding.",
                    riv_union, _mine)
            # FORMAT gap — single vs multipack that rivals offer, you don't
            mine_fmt = sb_formats[(sub, s, brand)]
            for fmt in ("single", "multipack"):
                if fmt in mine_fmt: continue
                riv = (seg_fmt_brands[(sub, s)][fmt] & comp) - {brand}
                if len(riv) >= MIN_RIVALS:
                    label = "on-the-go single" if fmt == "single" else "multipack / value pack"
                    add(sub, s, brand, "Format",
                        f"📦 No {label} in {s.replace('-',' ').title()} — rivals offer it, you only sell the other format.",
                        riv, ", ".join(sorted(mine_fmt)))

rows.sort(key=lambda r: (0 if r["priority"] == "STRONG" else 1, r["subcategory"], r["brand"], -r["rival_count"]))

def rowkey(r):   # stable id so AI verdicts match across re-runs
    return hashlib.md5(f"{r['subcategory']}|{r['brand']}|{r['type']}|{r['opportunity']}".encode()).hexdigest()[:12]

# ---- DOUBLE-VERIFY GATE (standard for every UC): rule confidence → judge#1 → judge#2; show only if BOTH real ----
v1 = json.load(open(os.path.join(ctx["catdir"], "_packsize_verdicts.json"))) if os.path.exists(os.path.join(ctx["catdir"], "_packsize_verdicts.json")) else {}
v2 = json.load(open(os.path.join(ctx["catdir"], "_packsize_verdicts2.json"))) if os.path.exists(os.path.join(ctx["catdir"], "_packsize_verdicts2.json")) else {}
shown, held, need_ai = [], [], []
for r in rows:
    k = rowkey(r)
    if r["_conf"] != "high":
        r["status"] = "held"; r["reason"] = "low confidence (thin coverage of this brand)"; held.append(r); continue
    a = v1.get(k); b = v2.get(k)
    if a is None:
        r["status"] = "pending-ai-verify"; r["reason"] = "awaiting judge #1"; held.append(r); need_ai.append((k, r)); continue
    if a.get("verdict") != "real":
        r["status"] = "judge1-" + a.get("verdict", "hold"); r["reason"] = "judge#1: " + a.get("reason", ""); held.append(r); continue
    if b is None:
        r["status"] = "pending-2nd-judge"; r["reason"] = "judge#1 real; awaiting judge #2"; held.append(r); continue
    if b.get("verdict") == "real":
        r["status"] = "double-verified"; r["opportunity"] = r["opportunity"] + "  ✓✓"; shown.append(r)
    else:
        r["status"] = "split-" + b.get("verdict", "hold"); r["reason"] = "judges disagree — J2: " + b.get("reason", ""); held.append(r)

stage = [{"key": k, "subcategory": r["subcategory"], "brand": r["brand"], "type": r["type"],
          "opportunity": r["opportunity"], "rivals_who_have_it": r["rivals_who_have_it"], "rival_count": r["rival_count"]}
         for k, r in need_ai]
json.dump(stage, open(os.path.join(ctx["catdir"], "_packsize_verify.json"), "w"), indent=1, ensure_ascii=False)

COLS = ["pincode", "city", "snapshot_date", "subcategory", "brand", "type", "your_range", "opportunity",
        "rivals_who_have_it", "rival_count", "priority", "data_caveat"]
write_csv(ctx["catdir"], "UC_PACKSIZE_FORMAT.csv", COLS, shown)
write_csv(ctx["catdir"], "UC_PACKSIZE_FORMAT_HELD.csv", COLS + ["status", "reason"], held)
print(f"[{CAT}] Pack-size & Format GATE: {len(shown)} SHOWN (double-verified) · {len(held)} held "
      f"({len(need_ai)} awaiting AI) → UC_PACKSIZE_FORMAT.csv")
if need_ai: print(f"   → {len(need_ai)} staged in _packsize_verify.json for the AI judges")
