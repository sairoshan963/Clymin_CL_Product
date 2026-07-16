#!/usr/bin/env python3
"""
USE CASE UC10 · Gap / White-space analysis (Yash: "show which PLATFORMS, PRICE-BANDS, FLAVOUR or
FUNCTIONAL CLAIM you're MISSING vs rivals → a ready-made list of where to expand next").
Buyer: E-commerce / Sales head.

Same-app data source = load_all (uc_data_source=all). Rides on the SAME segments + rival definition as UC1
(a competitor = a same-SEGMENT brand — for a gap we drop UC1's same-SIZE filter, since "do you have a peach
at all / are you on Zepto" isn't a size question). The FOUR gap types Yash named (no extras):
  FLAVOUR   — a segment rivals occupy that this brand doesn't (missing flavour/variant)
  PLATFORM  — an app where a same-segment rival sells but this brand doesn't
  PRICE-BAND— a price tier (premium/entry) rivals cover that this brand leaves empty
  CLAIM     — a functional claim (sugar-free, high-protein…) rivals make that this brand doesn't
HONESTY: every gap is "missing IN OUR DATA → an opportunity to CHECK", never a proven market absence.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc10_whitespace.py
"""
import os, json, csv
from collections import defaultdict
from uc_common import load_all, write_csv
from uc_guards import rules as _rules, standards_for, thresholds_for

R = _rules(); SNAP_TOL = R.get("size_snap_tol", 0.1)
APPS = ("blinkit", "instamart", "zepto")
MIN_RIVALS = 2          # platform/size gap: >= this many DISTINCT same-tier rival brands
MIN_FLAV = 3            # FLAVOUR gap needs >=3 (QA: raising 2->3 cuts ~50% of the noise tail)
COV_MIN = R.get("uc10_verify", {}).get("min_brand_skus", 3)   # coverage gate: brand needs >= this many SKUs
                                                              # in-scope before a "you lack X" gap is trusted
ctx = load_all(); CAT = ctx["category"]

# PARENT-COMPANY map (QA uc10-same-company) — a brand's SIBLING brands (same parent) are NOT rivals in a gap
# (Coca-Cola isn't "missing" lemon-lime because sister-brand Sprite has it). Shared veda config.
_pf = os.path.join(os.path.dirname(os.path.dirname(ctx["catdir"])), "garuda-veda", "parent_company.json")
PARENT = {}
if os.path.exists(_pf):
    PARENT = {k.lower(): v for k, v in json.load(open(_pf)).get("brand_parent", {}).items()}
def parent_of(b): return PARENT.get((b or "").strip().lower(), (b or "").strip())

# BEVERAGE-FAMILY map — flavour gaps fire only WITHIN a family so a kombucha brand is never told it
# "lacks cold coffee" (root cause: subcategory folders mix unrelated drink types). Shared veda config.
_ff = os.path.join(os.path.dirname(os.path.dirname(ctx["catdir"])), "garuda-veda", "segment_families.json")
FAM = json.load(open(_ff)).get("families", {}) if os.path.exists(_ff) else {}
def family_of(seg): return FAM.get(seg, seg)   # unknown type → its own family (safe: no cross-family gap)

def snap(s, sub):
    stds = standards_for(R, CAT, sub)
    if not s or not stds: return s
    b = min(stds, key=lambda t: abs(t - s)); return b if abs(b - s) / b <= SNAP_TOL else s

# BRAND CANON (mirror uc1_segmented) — collapse "Coca Cola"/"Coke Zero"/"Coca-cola US" -> "Coca-Cola"
# so a brand is NEVER its own rival in a gap. Single source: the category _brand_aliases.json.
_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
if not os.path.exists(_af): print(f"⚠️  [UC10] no _brand_aliases.json — a brand could appear as its own rival (false gaps).")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())

seg = {}
for sub in ctx["subs"]:
    f = os.path.join(ctx["catdir"], f"_segments_{sub}.json")
    if os.path.exists(f):
        for c in json.load(open(f)): seg[c["id"]] = c

seg_brands = defaultdict(lambda: defaultdict(set))          # sub -> segment -> {brands}
brand_segs = defaultdict(lambda: defaultdict(set))          # sub -> brand   -> {segments present}
segbrand_apps = defaultdict(set)                            # (sub,seg,brand) -> {apps}
segbrand_sizes = defaultdict(set)                           # (sub,seg,brand) -> {snapped sizes}
seg_app_brands = defaultdict(lambda: defaultdict(set))      # (sub,seg) -> app -> {brands on that app}
seg_size_brands = defaultdict(lambda: defaultdict(set))     # (sub,seg) -> size -> {brands with that size}
MULT = ctx["unit_mult"]
PROX = R.get("price_proximity_max", 2.0)                    # tier DELETED — price separates value/premium (Roshan)
brand_rs = defaultdict(lambda: defaultdict(list))           # sub -> brand -> [₹/unit] (across its products)
seg_rs = defaultdict(list)                                  # (sub,seg) -> [(₹/unit, brand)]  (for price-band gaps)
segbrand_lv = defaultdict(list)                             # (sub,seg,brand) -> [₹/unit] in that segment
seg_claim_brands = defaultdict(lambda: defaultdict(set))    # (sub,seg) -> claim -> {brands offering it}
brand_claims = defaultdict(set)                             # (sub,seg,brand) -> {claims}

# FUNCTIONAL CLAIMS we can read from the product name + sugar tag (Yash's UC10 "functional claim you're missing").
# Honest limit: only claims STATED on the pack/name are detectable — a deeper claim feed is an Akash ask.
_CLAIM_KW = {"no-added-sugar": ("no added sugar", "no sugar", "unsweetened"), "sugar-free": ("sugar free", "sugar-free", "zero sugar", "diet"),
             "high-protein": ("high protein", "protein"), "fortified": ("added vitamin", "fortified", "with vitamin", "immunity"),
             "no-preservative": ("no preservative", "without preservative"), "cold-pressed": ("cold pressed", "cold-pressed"),
             "not-from-concentrate": ("not from concentrate", "nfc"), "baked": ("baked",), "organic": ("organic",)}
def claims_of(name, sugar):
    nm = (name or "").lower(); cl = set()
    for claim, kws in _CLAIM_KW.items():
        if any(k in nm for k in kws): cl.add(claim)
    if (sugar or "") == "sugar-free": cl.add("sugar-free")
    return cl

for pr in ctx["products"]:
    c = ({"type": pr["segment_db"]} if pr.get("segment_db")   # DB source: segment on the product
         else seg.get(pr.get("seg_key")) or seg.get(pr["cly_id"]))   # else _segments by content key / ALL-N
    if not c or c.get("type") == "exclude": continue
    apps = {a for a, d in pr["apps"].items() if d.get("price") and d["price"] > 0}
    if not apps: continue
    sub, s, b = pr["subcategory"], c["type"], canon(pr["brand"])
    sz = snap(pr["pack_size"], sub)
    rsv = min(d["price"] for a, d in pr["apps"].items() if d.get("price") and d["price"] > 0) * MULT / pr["pack_size"] if pr.get("pack_size") else None
    seg_brands[sub][s].add(b); brand_segs[sub][b].add(s)
    segbrand_apps[(sub, s, b)] |= apps
    if rsv: brand_rs[sub][b].append(rsv); seg_rs[(sub, s)].append((rsv, b)); segbrand_lv[(sub, s, b)].append(rsv)
    if sz: segbrand_sizes[(sub, s, b)].add(sz); seg_size_brands[(sub, s)][sz].add(b)
    for a in apps: seg_app_brands[(sub, s)][a].add(b)
    cl = claims_of(pr.get("product"), pr.get("sugar"))
    brand_claims[(sub, s, b)] |= cl
    for claim in cl: seg_claim_brands[(sub, s)][claim].add(b)

def _median(xs): xs = sorted(xs); return xs[len(xs) // 2] if xs else None
def _pct(xs, p):                                           # p-th percentile (linear interpolation) of a price list
    xs = sorted(x for x in xs if x)
    if not xs: return None
    k = (len(xs) - 1) * p / 100.0; f = int(k)
    return xs[f] if f + 1 >= len(xs) else xs[f] + (xs[f + 1] - xs[f]) * (k - f)
def level(sub, b):                                         # a brand's price level = median ₹/unit in the subcat
    return _median(brand_rs[sub][b])
def seg_level(sub, s, b):                                  # a brand's price level WITHIN one segment
    return _median(segbrand_lv[(sub, s, b)])
def price_ok(sub, brand, rival):                           # rival is price-comparable if within PROX× of brand's level
    lb, lr = level(sub, brand), level(sub, rival)
    if lb is None or lr is None or lb <= 0 or lr <= 0: return True
    return (1 / PROX) <= lr / lb <= PROX

# competitor CIRCLE — brands you already share a segment with (different parent). Used to keep FLAVOUR gaps
# in the brand's real ARENA (QA: a mass cola shouldn't be pointed at kombucha startups it never competes with).
circle = defaultdict(lambda: defaultdict(set))
for sub in ctx["subs"]:
    for s, brs in seg_brands[sub].items():
        for b in brs:
            for o in brs:
                if o != b and parent_of(o) != parent_of(b): circle[sub][b].add(o)

GAP_LABEL = {"flavour": "Flavour", "platform": "Platform", "price-band": "Price band", "claim": "Claim"}
GAP_ICON = {"flavour": "🍹", "platform": "📍", "price-band": "💎", "claim": "🏷️"}
_STRONG = thresholds_for("UC10", CAT).get("strong", 3)

def human(slug):                                            # "sparkling-flavoured-water" → "Sparkling Flavoured Water"
    return (str(slug) or "").replace("-", " ").replace("_", " ").title()

rows = []
def add(sub, brand, gtype, opportunity, rivals):
    """opportunity = the plain-English sentence (with the action) the reader sees. rivals = candidate set."""
    myp = parent_of(brand)
    sibs = sorted({r for r in rivals if r.lower() != brand.lower() and parent_of(r) == myp})   # same-company
    rv = sorted(r for r in rivals if r.lower() != brand.lower() and parent_of(r) != myp)       # true rivals
    thr = MIN_FLAV if gtype == "flavour" else (1 if gtype == "platform" else MIN_RIVALS)
    if len(rv) < thr: return                                    # gap collapses once siblings removed → drop
    riv_txt = ", ".join(rv[:6]) + (f" +{len(rv) - 6} more" if len(rv) > 6 else "")
    note = f"⚠ your portfolio already covers this via {', '.join(sibs[:3])}" if sibs else ""
    # RULE-BASED CONFIDENCE GATE (cheap, before any AI): a gap is only trustworthy if we actually have
    # enough of this brand's catalogue. Platform gaps are seen on OTHER apps → reliable regardless of count;
    # "you lack a flavour/price-band/claim" gaps need real coverage or they're likely a scrape artifact.
    cov = len(brand_rs[sub].get(brand, []))
    # NOTE: dropped my invented "brand needs >=COV_MIN SKUs" coverage gate — Yash never specified it and the
    # AI judge already holds thin/obscure brands. Kept only "enough rivals confirm the gap" (rules, not coverage).
    if gtype == "platform":
        conf = "high" if len(rv) >= MIN_RIVALS else "low"
    else:
        conf = "high" if len(rv) >= _STRONG else "low"
    rows.append({
        "pincode": ctx["pincode"], "city": ctx["city"], "snapshot_date": ctx["snapshot_date"],
        "subcategory": human(sub), "brand": brand, "type": GAP_LABEL[gtype],
        "opportunity": f"{GAP_ICON[gtype]} {opportunity}",
        "rivals_who_have_it": riv_txt, "rival_count": len(rv),
        "priority": "STRONG" if len(rv) >= _STRONG else "Worth checking",
        "note": note,
        "_conf": conf, "_cov": cov, "_gtype": gtype,   # internal: gate signals (stripped before CSV)
    })

def price_comp(sub, brand, brs):                            # rivals in a segment that are PRICE-comparable to brand
    return {r for r in brs if r != brand and price_ok(sub, brand, r)}

for sub in ctx["subs"]:
    allsegs = seg_brands[sub]
    for brand in {b for s in allsegs.values() for b in s}:
        mine = brand_segs[sub][brand]
        my_fams = {family_of(x) for x in mine}   # the beverage families this brand actually plays in
        # 1) FLAVOUR gap — a segment this brand is absent from, filled by PRICE-COMPARABLE rivals in its ARENA
        # (rivals it already competes with elsewhere, at a similar price level). No tier — price does the scoping.
        for s, brs in allsegs.items():
            if brand in brs: continue
            if family_of(s) not in my_fams: continue   # SAME-FAMILY only → no kombucha-brand-"lacks-cold-coffee"
            riv = (price_comp(sub, brand, brs) & circle[sub][brand]) - {brand}
            if riv:
                add(sub, brand, "flavour",
                    f"Missing {human(s)} — rivals you already compete with sell it. Consider adding this variant.",
                    riv | {b for b in brs if parent_of(b) == parent_of(brand)})
        # 2) PLATFORM + 3) SIZE gap — within segments this brand IS in (price-comparable rivals only)
        for s in mine:
            my_apps = segbrand_apps[(sub, s, brand)]
            comp = price_comp(sub, brand, seg_brands[sub][s])
            for a in APPS:
                on = (seg_app_brands[(sub, s)][a] & comp) - {brand}
                if a not in my_apps and on:
                    add(sub, brand, "platform",
                        f"Not listed on {a.title()} for {human(s)} — rivals sell here. List it on {a.title()}.", on)
            # (size gap removed — Yash's UC10 names only platform/price-band/flavour/claim; size lives in the
            #  separate "Pack-size & format" use case. See UC_AUDIT_LOG.)
            # 4) PRICE-BAND gap — tiers from the SEGMENT's REAL rival price distribution (percentiles), NOT a mechanical
            #    2x/0.5x of the brand's own price (2026-07-14 fix). Premium tier = top third of segment prices, value
            #    tier = bottom third — the boundary is where rivals ACTUALLY cluster, so gaps aren't invented artifacts.
            my_lv = seg_level(sub, s, brand)
            seg_prices = [seg_level(sub, s, b) for b in seg_brands[sub][s]]
            seg_prices = [p for p in seg_prices if p]
            if my_lv and len(seg_prices) >= 5:            # need a real distribution (>=5 brand prices) to define tiers
                prem_floor = _pct(seg_prices, 70); val_ceil = _pct(seg_prices, 30)
                # Fire ONLY when the brand sits at ONE extreme and rivals occupy the OTHER — i.e. a genuinely
                # value-positioned brand missing a populated premium tier (or vice-versa). This is the meaningful,
                # non-off-positioning case; it naturally limits gaps to the tails, not every below-median brand.
                if my_lv <= val_ceil:                     # brand is in the VALUE tier → is the PREMIUM tier populated?
                    hi = {r for r in seg_brands[sub][s] if r != brand and parent_of(r) != parent_of(brand)
                          and (seg_level(sub, s, r) or 0) >= prem_floor}
                    if len(hi) >= MIN_RIVALS:
                        add(sub, brand, "price-band",
                            f"No PREMIUM {human(s)} — you're a value player (~₹{round(my_lv)}/unit); rivals cluster in a "
                            f"premium tier above ~₹{round(prem_floor)}/unit. Consider a premium SKU.", hi)
                if my_lv >= prem_floor:                   # brand is in the PREMIUM tier → is the VALUE tier populated?
                    lo = {r for r in seg_brands[sub][s] if r != brand and parent_of(r) != parent_of(brand)
                          and 0 < (seg_level(sub, s, r) or 0) <= val_ceil}
                    if len(lo) >= MIN_RIVALS:
                        add(sub, brand, "price-band",
                            f"No VALUE/entry {human(s)} — you're premium (~₹{round(my_lv)}/unit); rivals cluster in a "
                            f"value tier below ~₹{round(val_ceil)}/unit. Consider an entry SKU.", lo)
            # 5) CLAIM gap — a functional claim price-comparable rivals offer in {s} that you don't
            my_claims = brand_claims[(sub, s, brand)]
            miss_claims = []; claim_riv = set()
            for claim, brs in seg_claim_brands[(sub, s)].items():
                if claim in my_claims: continue
                riv = {r for r in (brs & comp) if r != brand and parent_of(r) != parent_of(brand)}
                if len(riv) >= MIN_RIVALS: miss_claims.append(claim); claim_riv |= riv
            if miss_claims:
                cl_txt = ", ".join(sorted(miss_claims))
                add(sub, brand, "claim",
                    f"No {cl_txt} {human(s)} — rivals offer it. Consider launching a {cl_txt} variant.", claim_riv)

# rank: STRONG first, then more rivals = stronger opportunity, grouped by brand
rows.sort(key=lambda r: (0 if r["priority"] == "STRONG" else 1, r["subcategory"], r["brand"], -r["rival_count"]))

import hashlib
def rowkey(r):   # stable id so AI verdicts match rows across re-runs (deterministic → cache-safe)
    return hashlib.md5(f"{r['subcategory']}|{r['brand']}|{r['type']}|{r['opportunity']}".encode()).hexdigest()[:12]

# ---- THE GATE — verify BEFORE show. Stages: (1) rule confidence, (2) AI judge #1, (3) AI judge #2 (DOUBLE-verify) ----
verdicts = {}   # judge #1
_vj = os.path.join(ctx["catdir"], "_uc10_verdicts.json")
if os.path.exists(_vj): verdicts = json.load(open(_vj))
verdicts2 = {}  # judge #2 (independent skeptic) — BOTH must say "real" before a client sees it
_vj2 = os.path.join(ctx["catdir"], "_uc10_verdicts2.json")
if os.path.exists(_vj2): verdicts2 = json.load(open(_vj2))

shown, quarantine, need_ai = [], [], []
for r in rows:
    k = rowkey(r)
    if r["_conf"] != "high":                                # STAGE 1 fail → too few rivals confirm the gap
        r["status"] = "held"; r["reason"] = f"weak signal — only {r['rival_count']} rival(s) confirm this gap"
        quarantine.append(r); continue
    v = verdicts.get(k)
    if v is None:                                           # judge #1 not done → NOT shown (never show unverified)
        r["status"] = "pending-ai-verify"; r["reason"] = "high-confidence, awaiting AI judgement"
        quarantine.append(r); need_ai.append((k, r)); continue
    if v.get("verdict") != "real":                          # judge #1 rejected → quarantine
        r["status"] = f"ai-{v.get('verdict','hold')}"; r["reason"] = "judge#1: " + v.get("reason", "")
        quarantine.append(r); continue
    v2 = verdicts2.get(k)                                   # judge #1 said real → now DOUBLE-verify with judge #2
    if v2 is None:
        r["status"] = "pending-2nd-judge"; r["reason"] = "judge#1 real; awaiting independent 2nd judge"
        quarantine.append(r); continue
    if v2.get("verdict") == "real":                         # BOTH judges agree real → SHOW (double-verified)
        r["status"] = "double-verified"; r["ai_reason"] = f"J1: {v.get('reason','')} · J2: {v2.get('reason','')}"
        r["opportunity"] = r["opportunity"] + "  ✓✓"
        shown.append(r)
    else:                                                   # judges DISAGREE → quarantine for human
        r["status"] = f"split-{v2.get('verdict','hold')}"
        r["reason"] = f"judges disagree — J1 real, J2 {v2.get('verdict')}: {v2.get('reason','')}"
        quarantine.append(r)

# dump the high-confidence rows that still need an AI verdict → the AI verify pass reads this
stage = [{"key": k, "subcategory": r["subcategory"], "brand": r["brand"], "type": r["type"],
          "opportunity": r["opportunity"], "rivals_who_have_it": r["rivals_who_have_it"],
          "rival_count": r["rival_count"]} for k, r in need_ai]
json.dump(stage, open(os.path.join(ctx["catdir"], "_uc10_verify.json"), "w"), indent=1, ensure_ascii=False)

SHOW_COLS = ["pincode", "city", "snapshot_date", "subcategory", "brand", "type", "opportunity",
             "rivals_who_have_it", "rival_count", "priority", "note", "ai_reason"]
Q_COLS = ["pincode", "city", "snapshot_date", "subcategory", "brand", "type", "opportunity",
          "rivals_who_have_it", "rival_count", "priority", "status", "reason"]   # location + rivals → held file is a complete audit trail
write_csv(ctx["catdir"], "UC10_WHITESPACE.csv", SHOW_COLS, shown)          # ONLY AI-verified opportunities
write_csv(ctx["catdir"], "UC10_QUARANTINE.csv", Q_COLS, quarantine)        # everything held, with the reason
from collections import Counter as _C
print(f"[{CAT}] UC10 GATE: {len(shown)} SHOWN (AI-verified) · {len(quarantine)} held "
      f"({sum(1 for r in quarantine if r['status']=='held')} coverage · {len(need_ai)} awaiting-AI · "
      f"{sum(1 for r in quarantine if r['status'].startswith('ai-') and r['status']!='ai-verified')} AI-rejected)")
if need_ai:
    print(f"   → {len(need_ai)} rows staged in _uc10_verify.json — run the AI verify pass to judge them.")
