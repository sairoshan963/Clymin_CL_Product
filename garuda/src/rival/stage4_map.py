#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 4 — MAP  (find each product's rivals)

    STAGE 1  extract + clean   (listings)              done
    STAGE 2  enrich            (type, flavour, form)   done
    STAGE 3  group             (distinct products)     done
    STAGE 4  MAP               (find rivals)            <-- THIS FILE
    STAGE 5  gate + review

For each distinct product (from Stage 3), find the products it competes with. Because Stage 3 already
made distinct products, rivals are DE-DUPLICATED for free — each rival is one product with its own
platform tags + per-app prices.

THE LOCKED RULES (decided with Roshan one at a time):
  rival  = DIFFERENT BRAND          (same-company siblings ALLOWED for POC — tagged same_company)
  TYPE     must match               (a cola never rivals a mixer / juice / water)
  FLAVOUR  must match               (cola != orange)
  SUGAR    same TIER                (zero/diet/light = one 'no_sugar' tier; regular separate)
                                     -> garuda-rival-veda/segment_rules.json (6-web-check settled)
  SIZE     within +/- BAND of the PER-UNIT size (qty_ml_or_g)
                                     -> DATA-DERIVED per shelf by stage 3.5 (bands.json), from the
                                        natural break in that shelf's size ladder
  PACK     EXACT match              (single<->single, 2<->2, 6<->6; a single never rivals a multipack)
  FORM     STRICT gate              (pair ONLY when BOTH forms known AND equal — 2026-07-22, Roshan)
                                     A blank form is UNCONFIRMED; we never mix it in. "A wrong rival
                                     costs more than a missing one" — showing a TIN competing with a
                                     blank that is really a POUCH/CARTON already cost us trust. So an
                                     unconfirmed-form product is HELD in its own bucket, shown SEPARATELY,
                                     never anyone's rival and never claimed 'uncontested'.
  PRICE    TIER cutoff              (rivals must be same price tier: max/min price <= ratio — kills the
                                     "₹100 vs ₹300" cross-tier wrong rival. DATA-DERIVED per shelf by
                                     stage 3.5, conservative: floored at 2x so MODERATE gaps stay — a
                                     30%-cheaper rival is the INSIGHT, never hidden. Unknown price =
                                     don't filter. Cross-tier drops are COUNTED, never silent.)
  no rivals -> KEPT (a real finding); but the reason is split three ways:
    matched         product has >=1 CONFIRMED same-form rival
    uncontested     form KNOWN, and no counterpart at all (a true 'only you' claim)
    form-unconfirmed form BLANK, or a same-everything-else counterpart whose form we could not read
                     (held — 'single must be earned', never claimed uncontested)

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage4_map.py
"""
import json, os, sys, csv, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
pcsv = os.path.join(outdir, "rival_products.csv")
if not os.path.exists(pcsv):
    sys.exit(f"no rival_products.csv for {SUB!r} — run stage3_group.py first")

DELTA = RP.size_delta(SUB)            # SIZE band — data-derived per shelf (stage 3.5 band setter)
PRICE_RATIO = RP.price_ratio(SUB)     # PRICE tier cutoff — max/min price ratio (kills ₹100-vs-₹300)
FORM_MATTERS = RP.form_matters(SUB)   # does form separate products on this shelf? (per-shelf toggle)

# sugar TIER map (segment_rules.json) — settled by 6 web checks: zero/diet/light compete, regular apart
_seg_path = os.path.join(RP.RIVAL_VEDA, "segment_rules.json")
_seg = json.load(open(_seg_path)) if os.path.exists(_seg_path) else {}
SUGAR_TIER = (_seg.get("sugar_tiers") or {}).get("map", {})


def tier(sugar):
    return SUGAR_TIER.get((sugar or "").strip().lower(), sugar or "")


prods = list(csv.DictReader(open(pcsv)))
# PER-UNIT truth from the pack resolver (pack_units.json): unit_size + unit_price + count. This is what
# makes multipacks scorable apples-to-apples — a 12-pack and a 6-pack of the same product compare on the
# same per-unit size & price. A product the resolver could not resolve -> _resolved False -> missing-data.
_pu = {}
_pu_path = os.path.join(outdir, "pack_units.json")
if os.path.exists(_pu_path):
    _pu = json.load(open(_pu_path))
_facet_cfg = RP.name_facets(SUB)          # NAME-FACETS declared for this shelf (cocoa% for chocolate, SPF/ABV..., config-driven, no engine if)
for p in prods:
    u = _pu.get(p["cly_riv_id"], {})
    p["_facets"] = RP.extract_facets(p["product_name"], SUB, _facet_cfg)   # {facet: band or None}; None where the name doesn't state it
    p["_resolved"] = bool(u.get("resolved"))
    p["_ucount"] = int(u.get("unit_count") or 1)
    p["_ismulti"] = bool(u.get("is_multi"))
    p["_size"] = float(u["unit_size"]) if u.get("unit_size") else (float(p["qty_ml_or_g"]) if p["qty_ml_or_g"] else 0.0)
    p["_tier"] = tier(p["sugar"])
    try:
        p["_price"] = float(u["unit_price"]) if u.get("unit_price") is not None else float(p["min_price"])
    except (TypeError, ValueError):
        p["_price"] = 0.0

# BRAND CANONICALIZER (IMP-8c): the engine's norm_brand splits one brand into umbrella variants
# ('kitkat'/'nestle kitkat', 'red label'/'brooke bond red label') → a product rivalled ITSELF. Strip the
# data-detected umbrella prefix so same-brand collapses to one canonical value, WITHOUT merging different
# brands (3 Roses ≠ Red Label — measured 0 over-block). Data-driven → generalises to any FMCG shelf.
_cmap = RP.load_canonical_map()          # AI-clustered canonical brands (garuda-veda/brand_canonical.json)
_nb_by_co = collections.defaultdict(set)  # heuristic fallback for brands the AI map doesn't cover
for p in prods:
    _nb_by_co[(p.get("company") or "").strip().lower()].add(" ".join(RP._canon_tokens(p["norm_brand"])))
_umbrella = RP.build_brand_umbrella(_nb_by_co)
for p in prods:
    _co = (p.get("company") or "").strip().lower()
    _c = RP.map_canonical(p["norm_brand"], _co, _cmap)
    if not _c or _c == _co:                                       # unmapped, or degenerate (brand == company) → recover from NAME
        _c = RP.recover_brand_from_name(p["product_name"], _co, _cmap) or _c
    p["_canon"] = _c or RP.canonical_brand(p["norm_brand"], _co, _umbrella)


def _slot_size(me, o):
    """Same competitive SLOT — every rule EXCEPT form and price: different brand, same type/flavour/
    sugar-tier/pack, size within the derived band."""
    if o is me:
        return False
    if not me["_resolved"] or not o["_resolved"]:
        return False                                             # per-unit size/price not resolved → missing-data, never a rival
    if RP.same_family(me["product_name"], me["_canon"], me.get("company"),
                      o["product_name"], o["_canon"], o.get("company")):
        return False                                             # DIFFERENT brand (canonical+family+name — IMP-8b/8c)
    if not me["type"] or me["type"] != o["type"]:
        return False                                             # TYPE must match
    if me["flavour"] != o["flavour"]:
        return False                                             # FLAVOUR must match
    if me["_tier"] != o["_tier"]:
        return False                                             # SUGAR tier must match
    for _f, _mb in me["_facets"].items():                        # NAME-FACET gate (config-declared per shelf): cocoa% 99 vs 70, SPF, ABV...
        _ob = o["_facets"].get(_f)
        if _mb is not None and _ob is not None and _mb != _ob:   # gate ONLY when BOTH state it → the unlabelled are never over-separated
            return False
    if me["_ismulti"] != o["_ismulti"]:
        return False                                             # OCCASION: single-vs-single, multi-vs-multi (per-unit size handles the rest — Roshan 2026-07-23)
    if not me["_size"] or not o["_size"]:
        return False
    if not (max(me["_size"], o["_size"]) / min(me["_size"], o["_size"]) <= 1 + DELTA):
        return False                                             # SIZE ± band — SYMMETRIC (order-independent), mirrors the price test
    return True


def _price_ok(a, b):
    """Same PRICE tier — max/min price within the shelf's derived ratio. Kills the ₹100-vs-₹300
    cross-tier wrong rival. Unknown price on either side = DON'T filter (blank beats wrong)."""
    pa, pb = a["_price"], b["_price"]
    if pa <= 0 or pb <= 0:
        return True
    return max(pa, pb) / min(pa, pb) <= PRICE_RATIO


def _core_match(me, o):
    """Same competitive slot AND same price tier. Shared by CONFIRMED-rival and UNCONFIRMED-counterpart
    detection, so both differ only on form."""
    return _slot_size(me, o) and _price_ok(me, o)


def is_rival(me, o):
    """A CONFIRMED rival: same competitive slot AND (if form matters on this shelf) both forms KNOWN
    and EQUAL. On a shelf where form does NOT separate products (form_matters=False), the form gate is
    OFF — a same-slot pair is a rival regardless of form."""
    if not _core_match(me, o):
        return False
    if not FORM_MATTERS:
        return True
    return bool((me["form"] or "").strip()) and (me["form"] or "").strip() == (o["form"] or "").strip()


def unconfirmed_counterpart(me, o):
    """Same competitive slot on everything else, but a form is BLANK — we CANNOT confirm same form,
    so it is neither a rival nor proof of 'only you' (the held bucket). Only when form MATTERS: if form
    is irrelevant on this shelf, nothing is ever held for form."""
    if not FORM_MATTERS:
        return False
    if not _core_match(me, o):
        return False
    return not (me["form"] or "").strip() or not (o["form"] or "").strip()


def is_cross_tier(me, o):
    """Would be a CONFIRMED rival (same slot + same KNOWN form, when form matters) but the PRICE is a
    different TIER. Kept VISIBLE (never silently dropped) so we see the premium/budget landscape."""
    if not _slot_size(me, o):
        return False
    if FORM_MATTERS:
        mf, of = (me["form"] or "").strip(), (o["form"] or "").strip()
        if not (mf and mf == of):
            return False
    return not _price_ok(me, o)


def rival_view(me, o):
    return {
        "rival_id": o["cly_riv_id"], "rival_name": o["product_name"],
        "rival_brand": o["norm_brand"], "rival_company": o["company"], "rival_canonical_brand": o["_canon"],
        "same_company": bool(o["company"]) and o["company"].strip().lower() == (me["company"] or "#").strip().lower(),
        "rival_type": o["type"], "rival_flavour": o["flavour"], "rival_sugar": o["sugar"],
        "rival_form": o["form"], "rival_size_ml_g": o["qty_ml_or_g"], "rival_qty_unit": o.get("qty_unit", ""), "rival_pack_count": o["pack_count"],
        "rival_unit_size": o["_size"], "rival_unit_count": o["_ucount"], "rival_unit_price": round(o["_price"], 2) if o["_price"] else None,
        "rival_platforms": o["platforms"], "rival_price_by_app": o["price_by_app"], "rival_min_price": o["min_price"],
        "rival_mrp": o.get("mrp", ""),
    }


def cross_tier_view(me, o):
    """A rival_view + WHY it was split off: the price ratio and whether o is the pricier/cheaper tier."""
    v = rival_view(me, o)
    mp, op = me["_price"], o["_price"]
    v["price_ratio"] = round(max(mp, op) / min(mp, op), 2) if mp > 0 and op > 0 else ""
    v["tier"] = "pricier" if op > mp else "cheaper"     # o relative to me
    return v


results = []
for me in prods:
    riv = sorted((rival_view(me, o) for o in prods if is_rival(me, o)),
                 key=lambda r: (r["rival_min_price"] in ("", None), r["rival_min_price"]))
    # bucket the product (single must be earned; a wrong rival costs more than a missing one):
    #   matched         -> has a CONFIRMED same-form rival
    #   form-unconfirmed -> its own form is blank, OR a same-slot counterpart's form we could not read
    #   uncontested     -> form KNOWN and NOT a single same-slot counterpart exists (a true 'only you')
    # a blank/unread form only HOLDS a product when form MATTERS on this shelf; if form is irrelevant
    # (form_matters=false), a blank form is fine and never holds — the product is matched or uncontested.
    has_unconf = FORM_MATTERS and ((not (me["form"] or "").strip()) or any(unconfirmed_counterpart(me, o) for o in prods))
    # cross-tier: same product + form, DIFFERENT price tier (the band dropped these — kept VISIBLE)
    ct = sorted((cross_tier_view(me, o) for o in prods if is_cross_tier(me, o)),
                key=lambda r: (r["rival_min_price"] in ("", None), r["rival_min_price"]))
    if not me["_resolved"]:
        bucket = "missing-data"        # pack resolver could not derive a reliable per-unit size/price → don't score (Roshan 2026-07-23)
    elif riv:
        bucket = "matched"
    elif has_unconf:
        bucket = "form-unconfirmed"
    elif ct:
        bucket = "cross-tier-only"     # has a DIFFERENT-tier peer → NOT 'only you' (single must be earned)
    else:
        bucket = "uncontested"
    results.append({
        "cly_riv_id": me["cly_riv_id"], "product_name": me["product_name"],
        "norm_brand": me["norm_brand"], "company": me["company"], "canonical_brand": me["_canon"],
        "type": me["type"], "flavour": me["flavour"], "form": me["form"], "sugar": me["sugar"],
        "qty_ml_or_g": me["qty_ml_or_g"], "qty_unit": me.get("qty_unit", ""), "pack_count": me["pack_count"],
        "is_multipack": me.get("is_multipack", ""),
        "unit_size": me["_size"], "unit_count": me["_ucount"], "unit_price": round(me["_price"], 2) if me["_price"] else None,
        "is_multi": me["_ismulti"], "resolved": me["_resolved"],
        "platforms": me["platforms"], "price_by_app": me["price_by_app"], "min_price": me["min_price"],
        "n_rivals": len(riv), "bucket": bucket, "rivals": riv,
        "n_cross_tier": len(ct), "cross_tier": ct,
    })

# ---- R1 GUARD · "single must be earned": demote a FALSE 'only you' that is really an under-grouped DUPLICATE ----
# is_rival is symmetric (verified: 0 asymmetric edges), so a false 'only you' is NOT a gate bug — it's a product
# split into near-duplicates where one copy matched and the twin narrowly missed the same rivals. A product marked
# 'uncontested' that has a near-DUP twin (same canonical_brand + type + flavour + ~same per-unit size) which is
# CONTESTED (matched / cross-tier) has NOT earned the only-you claim → demote to 'duplicate' (held) so a false single
# is never shown. ROOT is grouping/brand-norm (tracked upstream M1/M2); this is the honest client-facing guard. (2026-07-24)
def _dupsig(r):
    cb = (r.get("canonical_brand") or r.get("norm_brand") or "").strip().lower()
    return (cb, r.get("type"), r.get("flavour"), round(float(r.get("unit_size") or 0) / 50))
_bysig = collections.defaultdict(list)
for r in results:
    _bysig[_dupsig(r)].append(r)
_dupd = 0
for r in results:
    if r["bucket"] != "uncontested":
        continue
    if any(q["cly_riv_id"] != r["cly_riv_id"] and q["bucket"] in ("matched", "cross-tier-only")
           for q in _bysig[_dupsig(r)]):
        r["bucket"] = "duplicate"
        _dupd += 1

# ---- rivals.json (nested: product -> its rival list) ----
json.dump({"subcategory": SUB, "size_delta": DELTA, "n_products": len(results),
           "products": results}, open(os.path.join(outdir, "rivals.json"), "w"),
          indent=1, ensure_ascii=False)

# ---- THREE CSV files (Roshan 2026-07-22): keep competitive sets, true 'only you', and
#      HELD (form-unconfirmed) products in SEPARATE files, so an unconfirmed form is NEVER
#      mixed into a rival list and NEVER masquerades as a proven 'uncontested' claim.
#        rivals_matched.csv          — one row per product-rival PAIR (confirmed same-form rivals)
#        rivals_uncontested.csv      — form KNOWN, no counterpart at all ("only you sell this")
#        rivals_form_unconfirmed.csv — form BLANK or a counterpart's form unread (HELD, shown apart)
PAIR_COLS = ["cly_riv_id", "product_name", "norm_brand", "company", "type", "flavour", "form", "sugar",
             "qty_ml_or_g", "pack_count", "platforms", "price_by_app",
             "rival_id", "rival_name", "rival_brand", "rival_company", "same_company",
             "rival_form", "rival_size_ml_g", "rival_pack_count", "rival_platforms", "rival_price_by_app",
             "n_rivals", "pincode", "city", "snapshot_date"]
UNC_COLS = ["cly_riv_id", "product_name", "norm_brand", "company", "type", "flavour", "form", "sugar",
            "qty_ml_or_g", "pack_count", "platforms", "price_by_app", "pincode", "city", "snapshot_date"]
HELD_COLS = ["cly_riv_id", "product_name", "norm_brand", "company", "type", "flavour", "form", "sugar",
             "qty_ml_or_g", "pack_count", "platforms", "price_by_app", "held_reason",
             "pincode", "city", "snapshot_date"]
CT_COLS = ["cly_riv_id", "product_name", "norm_brand", "form", "qty_ml_or_g", "pack_count", "price_by_app",
           "rival_id", "rival_name", "rival_brand", "rival_form", "rival_size_ml_g", "rival_pack_count",
           "rival_price_by_app", "price_ratio", "tier", "pincode", "city", "snapshot_date"]

# CROSS-TIER file: pairs the PRICE band dropped (same product + form, different price tier). VISIBLE, not
# silent — the premium/budget landscape around each product. Not rivals (a shopper won't cross tiers),
# but shown so nothing the band removed disappears without a trace.
ct_rows = []
for r in results:
    ctbase = {"cly_riv_id": r["cly_riv_id"], "product_name": r["product_name"], "norm_brand": r["norm_brand"],
              "form": r["form"], "qty_ml_or_g": r["qty_ml_or_g"], "pack_count": r["pack_count"],
              "price_by_app": r["price_by_app"], "pincode": RP.PINCODE, "city": RP.CITY,
              "snapshot_date": RP.SNAPSHOT_DATE}
    for v in r["cross_tier"]:
        row = dict(ctbase); row.update(v); ct_rows.append(row)

matched_rows, uncontested_rows, held_rows = [], [], []
for r in results:
    base = {k: r[k] for k in ("cly_riv_id", "product_name", "norm_brand", "company", "type",
                              "flavour", "form", "sugar", "qty_ml_or_g", "pack_count",
                              "platforms", "price_by_app", "n_rivals")}
    base.update({"pincode": RP.PINCODE, "city": RP.CITY, "snapshot_date": RP.SNAPSHOT_DATE})
    if r["bucket"] in ("form-unconfirmed", "duplicate"):
        hb = dict(base)
        hb["held_reason"] = ("duplicate of a contested twin (only-you not earned)" if r["bucket"] == "duplicate"
                             else ("own form blank" if not (r["form"] or "").strip() else "counterpart form unread"))
        held_rows.append(hb)                                     # HELD file (shown separately)
    elif r["bucket"] == "uncontested":
        uncontested_rows.append(base)                            # true NO-RIVAL file
    else:
        for v in r["rivals"]:
            row = dict(base); row.update(v); matched_rows.append(row)   # WITH-RIVAL file

with open(os.path.join(outdir, "rivals_matched.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=PAIR_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(matched_rows)
with open(os.path.join(outdir, "rivals_uncontested.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=UNC_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(uncontested_rows)
with open(os.path.join(outdir, "rivals_form_unconfirmed.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=HELD_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(held_rows)
with open(os.path.join(outdir, "rivals_cross_tier.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=CT_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(ct_rows)

# no silent drops: the cross-tier pairs the PRICE band removed are SAVED (rivals_cross_tier.csv), not lost
price_dropped = sum(r["n_cross_tier"] for r in results)
n_ct_prods = sum(1 for r in results if r["n_cross_tier"] > 0)

nr = sorted(r["n_rivals"] for r in results)
pairs = sum(r["n_rivals"] for r in results)
n_unc = sum(1 for r in results if r["bucket"] == "uncontested")
n_held = sum(1 for r in results if r["bucket"] == "form-unconfirmed")
sib = sum(1 for r in results for v in r["rivals"] if v["same_company"])
print(f"RIVAL STAGE 4 · MAP · {SUB}")
print(f"  {len(results)} products · size band ±{int(DELTA*100)}% · price tier <= {PRICE_RATIO:.2f}x · form gate {'STRICT' if FORM_MATTERS else 'OFF (form-irrelevant shelf)'}")
print(f"  rivals per product: min {nr[0]} · median {nr[len(nr)//2]} · max {nr[-1]}")
print(f"  {pairs} rival pairs · {n_unc} truly uncontested · {n_held} HELD (form) · {_dupd} DUP-held (R1: false only-you suppressed) · {sib} sibling")
print(f"  {price_dropped} cross-tier pairs across {n_ct_prods} products (different price tier — kept VISIBLE)")
print(f"  → rivals_matched.csv          ({len(matched_rows)} pair rows — CONFIRMED same-form rivals)")
print(f"  → rivals_uncontested.csv      ({len(uncontested_rows)} rows — true 'only you')")
print(f"  → rivals_form_unconfirmed.csv ({len(held_rows)} rows — HELD, form not confirmed)")
print(f"  → rivals_cross_tier.csv       ({len(ct_rows)} rows — different price tier, VISIBLE)")
print(f"  → rivals.json                 (nested, for the review page)")
