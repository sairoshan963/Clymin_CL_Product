#!/usr/bin/env python3
"""
UC GUARDS — automated validators that ENCODE every audit lesson (thresholds in garuda-veda/uc_rules.json).
Used two ways: (1) uc1_benchmark.py calls spread()/rules() to SUPPRESS+flag suspect comparisons at build time;
(2) garuda/tests/ calls the audit_* functions to ASSERT the shipped output has no violation (regression tests).
So a fixed bug can NEVER silently recur — for THIS category or any future one. See feedback-audit-every-lesson-into-veda.
"""
import json, os, re
from collections import defaultdict
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")

def rules():
    return json.load(open(os.path.join(SC.ROOT, "garuda-veda", "uc_rules.json")))

def spread(vals):
    v = [x for x in vals if x]
    return (max(v) / min(v)) if len(v) >= 2 and min(v) > 0 else 1.0

def thresholds_for(uc, category=None):
    """Per-UC verdict cutoffs from veda (audit P1#11) — per-category override if present, else the default.
    e.g. thresholds_for('UC4','biscuits')['deep']."""
    R = rules()
    base = dict(R.get("verdict_thresholds", {}).get(uc, {}))
    if category:
        base.update(R.get("verdict_thresholds_by_category", {}).get(category, {}).get(uc, {}))
    return base

def standards_for(R, category, sub=None):
    """Per-SUBCATEGORY standard pack sizes (each subcat has its own size world — Roshan). Falls back to the
    category-wide union ("_all") when no subcat given or the subcat isn't derived yet. Back-compat: a legacy
    flat list is returned as-is."""
    ss = R.get("size_standards", {}).get(category, [])
    if isinstance(ss, list): return sorted(ss)                 # legacy flat form
    if sub and isinstance(ss.get(sub), list): return sorted(ss[sub])
    return sorted(ss.get("_all", []))

def _f(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def _rival_price(cell):
    m = re.search(r"([\d.]+)\s*$", cell or "")
    return float(m.group(1)) if m else None

# ---- audit #1: the shown %-vs-rivals must reconcile with the BENCHMARK (rival AVERAGE) it's measured against.
# (B3 changed the benchmark from cheapest→average; the cheapest rival is now only shown as CONTEXT.)
def audit_reconcile(rows, in_line):
    bad = []
    for r in rows:
        for a in APPS:
            my, pct, avg = _f(r.get(f"{a}_rs")), _f(r.get(f"{a}_vs_rivals_pct")), _f(r.get(f"{a}_rival_avg"))
            if my is None or pct is None or avg is None or avg == 0: continue
            want = round((my - avg) / avg * 100)
            if abs(want - pct) > 1:
                bad.append(f"{r['cly_id']} {a}: shown {pct:.0f}% ≠ vs-rival-average {want}%")
    return bad

# ---- audit #2/#3: a product's per-app ₹/unit must not vary > intra_row_spread_max (bad match / un-expanded pack) ----
def audit_intra_row_spread(rows, max_ratio):
    bad = []
    for r in rows:
        # check ALL rows (even coverage-limited) — an inconsistent product must be HELD, not shipped.
        # a row correctly held for this reason is exempt (its verdict says so).
        if "per-app price inconsistent" in (r.get("verdict") or ""): continue
        vals = [_f(r.get(f"{a}_rs")) for a in APPS]
        s = spread(vals)
        if s > max_ratio:
            bad.append(f"{r['cly_id']} per-app spread {s:.2f}× > {max_ratio} ({[r.get(a+'_rs') for a in APPS]})")
    return bad

# ---- audit #4/#5: a shipped rival COHORT (group + size-band + format, i.e. products that actually compare)
# must not span > group_spread_max in ₹/unit — else it mixes TIERS (Sting ₹80 vs Predator ₹200). Keyed at the
# cohort granularity (NOT the whole label across sizes — a 300ml cola vs 2L cola differ by size, not tier). ----
def audit_group_spread(rows, max_ratio):
    byg = defaultdict(list)
    for r in rows:
        for a in APPS:
            if _f(r.get(f"{a}_vs_rivals_pct")) is None: continue     # only SHIPPED comparisons
            v = _f(r.get(f"{a}_rs"))
            grp = r.get("rival_group") or r.get("segment")     # load_all UCs key by segment, not rival_group
            # cohort = the products that ACTUALLY compare = same group + same EXACT size (unit×pack) + format.
            # (size_band alone is too coarse — it lumps 330ml×6 with 750ml×2, whose ₹/L differ by unit size, not tier.)
            sz = (r.get("unit_size"), r.get("pack_count")) if r.get("unit_size") else r.get("size_band")
            if v: byg[(grp, sz, r.get("format"), a)].append(v)
    bad = []
    for (g, sb, fmt, a), vs in byg.items():
        s = spread(vs)
        if s > max_ratio:
            bad.append(f"cohort '{g}' [{sb}/{fmt}] on {a}: spread {s:.2f}× > {max_ratio}")
    return bad

# ---- audit (coconut premium-tier, web): a premium cold-pressed/HPP brand must not be compared to a mass
# tetra/UHT brand in the SAME subcategory — different product a shopper doesn't cross-shop, even at close price
# (a price-spread guard can't catch it: Raw Pressery ₹325/L vs Only Earth ₹248/L = only 1.3×). Scoped brand rule. ----
def audit_tier_mix(rows, prem_map):
    bad = []
    for r in rows:
        prem = set(prem_map.get(r.get("subcategory", ""), []))
        if not prem: continue
        me_prem = r.get("brand") in prem
        for a in APPS:
            cell = r.get(f"{a}_cheapest_rival", "")
            if not cell: continue
            rb = re.sub(r"\s*[\d.]+\s*$", "", cell).strip()
            if (rb in prem) != me_prem:
                bad.append(f"{r['cly_id']} {a}: {r['brand']} ({'premium' if me_prem else 'mass'}) vs "
                           f"{rb} ({'premium' if rb in prem else 'mass'}) — tier mix")
    return bad

# ---- match-level (Roshan, real-CI-PM): a comparison labelled "category" (flavour varies) must be a genuine
# FALLBACK — i.e. no same-flavour rival was available. If the named rival actually SHARES the product's flavour,
# it should have been "exact"; catching that stops flavour-tag noise (Thums Up "regular" vs Coke "cola") from
# falsely down-labelling a tight comparison. "regular"/blank flavour inherits the segment (mainstream = flavour). ----
def _norm_flav(r):
    f = (r.get("flavour") or "").strip().lower()
    return f if f and f != "regular" else (r.get("segment") or "")

def audit_match_level(rows):
    # size-aware: a same-flavour variant only counts as an "exact" option if it's the SAME size+format
    # (a brand's lemon-lime at another size is NOT a valid same-size rival). Key by brand+segment+size+format.
    # SUGAR-aware (hydration lesson): the build buckets by sugar, so a same-flavour twin in a DIFFERENT sugar
    # bucket (Gatorade lemon ZERO vs Fast&Up lemon REGULAR) is NOT an eligible exact rival — must not down-flag
    # a correct "category" row (Gatorade lemon-zero vs Fast&Up orange-zero). Include sugar in the key.
    # key mirrors the BUILD's exact-peer filter: same segment + size + format + sugar + TIER (mass≠premium).
    # (omitting tier gave a false positive: Bru mass vs Sleepy Owl premium cold-coffee flagged as should-be-exact.)
    # NOTE: include SUBCATEGORY — UC1 matches rivals only WITHIN a subcategory (build_sub loops per-sub), so the
    # guard must too. Without it, a segment-type that spans two subcats (tea-coffee: kids-nutrition in milk-drinks
    # AND adult-nutrition; instant-tea in premixes AND cold-coffee-rtd) yields a false "should be exact" for a pair
    # the build correctly never compares (2026-07-14). Key mirrors the build's exact-peer scope.
    def k(r): return (str(r.get("brand", "")).lower(), r.get("subcategory"), r.get("segment"), r.get("unit_size"), r.get("pack_count"), r.get("format"), r.get("sugar"), r.get("tier"))
    idx = {}
    for r in rows:
        idx.setdefault(k(r), set()).add(_norm_flav(r))
    bad = []
    for r in rows:
        if r.get("match_level") != "category": continue
        for a in APPS:
            cell = r.get(f"{a}_cheapest_rival", "")
            if not cell: continue
            rb = re.sub(r"\s*[\d.]+\s*$", "", cell).strip().lower()
            rk = (rb, r.get("subcategory"), r.get("segment"), r.get("unit_size"), r.get("pack_count"), r.get("format"), r.get("sugar"), r.get("tier"))
            if _norm_flav(r) in idx.get(rk, set()):
                bad.append(f"{r.get('cly_id')} {a}: 'category' but rival {rb} shares flavour '{_norm_flav(r)}' at same size — should be exact")
    return bad

# ---- data-integrity (QA uc7-instamart-clone): a platform's clean.json must NOT be identical across two
# subcategories — that means the scrape/clean step cloned the whole-category catalog into each subcat folder
# (chips/biscuits Instamart), fabricating per-subcat presence. Preflight check on the raw data, per category. ----
def audit_duplicate_platform_catalog(category):
    import glob
    base = os.path.join(SC.ROOT, "garuda-intel", category)
    bad = []
    for app in APPS:
        sig = {}
        for f in glob.glob(os.path.join(base, "*", f"{app}_clean.json")):
            try: ids = tuple(sorted(str(r["source_id"]) for r in json.load(open(f))))
            except Exception: continue
            if ids: sig.setdefault(ids, []).append(os.path.basename(os.path.dirname(f)))
        for ids, subs in sig.items():
            if len(subs) > 1:
                bad.append(f"{category}/{app}: identical {len(ids)}-item catalog cloned across {sorted(subs)} (data bug)")
    return bad

# ---- UC2 parity: gap math must reconcile + cheapest_app must be the argmin over the in-stock price columns
# (QA verified UC2 clean by re-deriving exactly this — codify it so a future change can't silently break it). ----
def audit_uc2_parity(rows):
    bad = []
    for r in rows:
        pr = {a: _f(r.get(a)) for a in APPS if _f(r.get(a)) is not None}
        if len(pr) < 2:
            bad.append(f"{r['cly_id']}: <2 in-stock prices (shouldn't be a parity row)"); continue
        lo, hi = min(pr.values()), max(pr.values())
        grs, gpc = _f(r.get("gap_rs")), _f(r.get("gap_pct"))
        if grs is not None and round(hi - lo, 1) != round(grs, 1):
            bad.append(f"{r['cly_id']}: gap_rs {grs} ≠ {round(hi-lo,1)}")
        if gpc is not None and lo > 0 and abs(round((hi - lo) / lo * 100) - gpc) > 1:
            bad.append(f"{r['cly_id']}: gap_pct {gpc} ≠ {round((hi-lo)/lo*100)}")
        # only check cheapest_app when the minimum is UNIQUE (on a price tie, cheapest_app is arbitrary)
        if list(pr.values()).count(lo) == 1 and r.get("cheapest_app") and r["cheapest_app"] != min(pr, key=pr.get):
            bad.append(f"{r['cly_id']}: cheapest_app {r['cheapest_app']} ≠ {min(pr, key=pr.get)}")
    return bad

# ---- UC11 availability: the in_stock_on / out_of_stock_on lists must exactly match the per-app *_stock cells;
# a not-listed app (blank cell) must appear in NEITHER list (not-listed ≠ OOS). ----
def audit_uc11_availability(rows):
    bad = []
    for r in rows:
        ins = {x.strip() for x in (r.get("in_stock_on") or "").split(",") if x.strip()}
        oos = {x.strip() for x in (r.get("out_of_stock_on") or "").split(",") if x.strip()}
        for a in APPS:
            cell = (r.get(f"{a}_stock") or "").strip().upper()
            if cell == "OOS":
                if a not in oos: bad.append(f"{r['cly_id']}: {a} cell OOS but not in out_of_stock_on")
            elif cell == "":
                if a in oos or a in ins: bad.append(f"{r['cly_id']}: {a} not-listed (blank) but appears in a stock list")
            else:                                              # in-stock
                if a not in ins: bad.append(f"{r['cly_id']}: {a} cell in-stock but not in in_stock_on")
    return bad

# ---- price-proximity (replaces cohort tier logic): every SHIPPED comparison must be between products within
# price_proximity_max× on ₹/unit — i.e. my ₹/unit vs the named cheapest rival's ₹/unit stays inside the band.
# This is the pairwise check that supersedes the invented tier (a ₹150 never ships against a ₹500). ----
def audit_price_proximity(rows, prox):
    bad = []
    for r in rows:
        for a in APPS:
            my, rp = _f(r.get(f"{a}_rs")), _rival_price(r.get(f"{a}_cheapest_rival"))
            if my is None or rp is None or rp <= 0: continue
            ratio = my / rp
            if ratio > prox or ratio < 1 / prox:
                bad.append(f"{r.get('cly_id')} {a}: ₹/unit {my} vs rival {rp} = {ratio:.2f}× (>{prox} apart — not price-proximate)")
    return bad

def audit_all(rows):
    R = rules()
    loadall = any("match_level" in r for r in rows[:1])       # load_all UC1 → pairwise price-proximity model
    out = {
        "reconcile": audit_reconcile(rows, R["in_line_pct"]),
        "intra_row_spread": audit_intra_row_spread(rows, R["intra_row_spread_max"]),
        "tier_mix": audit_tier_mix(rows, R.get("premium_process_brands", {})),
    }
    if loadall:
        out["price_proximity"] = audit_price_proximity(rows, R.get("price_proximity_max", 2.5))
        out["match_level"] = audit_match_level(rows)
    else:                                                     # certified path keeps the cohort group-spread check
        out["group_spread"] = audit_group_spread(rows, R["group_spread_max"])
    return out
