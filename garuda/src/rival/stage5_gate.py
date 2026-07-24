#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 5 (part A) — GATE  ("safe to show Yash?")

    STAGE 1 clean · 2 enrich · 3 group · 4 map · STAGE 5 gate + review  <-- THIS FILE (gate)

Nothing reaches a stakeholder unless this is GREEN. It re-verifies the rival output INDEPENDENTLY —
it does NOT trust stage4_map.py; it re-derives every pair with its own copy of the rules, so a bug
in the mapper cannot pass its own homework (same idea as the engine's publish gate + the 2-judge
design). The pairing is DEFINITIONAL, so re-deriving the rule IS the verification — no AI needed on
the pairs (the inputs — type/flavour/form — were AI-verified upstream in Stage 2).

CHECKS
  G1 FRESH        rivals.json newer than the rival_products.csv it was built from
  G2 RULES HOLD   re-derive every emitted pair; each must satisfy different-brand + same
                  type/flavour/sugar-tier + size ±delta (SYMMETRIC: max/min<=1+δ) + pack exact
                  + STRICT form (both known, equal)
  G3 NO SELF      no product is its own rival; no rival shares the product's brand
  G4 NO DUP       no rival product appears twice in one product's list
  G5 NO SILENT DROP every Stage-3 product appears in the output (incl. zero-rival)
  G6 IDS          cly_riv_id unique across products
  G7 UNCONTESTED EARNED  no emitted pair has a blank form on either side; AND no product claimed
                  'uncontested' while (a) its own form is blank, (b) a same-slot counterpart's form is
                  unread [2026-07-22 tin-vs-carton guard], or (c) a fully-valid same-KNOWN-form rival
                  actually exists [2026-07-23: re-derive the 'only you' claim — kills the asymmetric-size
                  false single]. This is the guard the money-critical 'single must be earned' rides on.

Exit 0 = GREEN, 1 = RED (failures listed).
Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage5_gate.py
"""
import json, os, sys, csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
DELTA = RP.size_delta(SUB)             # data-derived size band (bands.json)
PRICE_RATIO = RP.price_ratio(SUB)      # data-derived price tier cutoff (bands.json)
FORM_MATTERS = RP.form_matters(SUB)    # does form separate products on this shelf? (per-shelf toggle)


_FACET_CFG = RP.name_facets(SUB)          # NAME-FACETS declared for this shelf (cocoa% etc.) — mirror stage4's gate
def _facets_differ(a, b):
    """True when a declared name-facet (cocoa%...) puts a and b in DIFFERENT bands, both stated. Keeps this
    INDEPENDENT re-derivation consistent with stage4 (gate only when BOTH sides state the attribute)."""
    for _f, _cfg in _FACET_CFG.items():
        _ba = RP.facet_band(a["product_name"], _cfg)
        _bb = RP.facet_band(b["product_name"], _cfg)
        if _ba is not None and _bb is not None and _ba != _bb:
            return True
    return False


def _price_tier_ok(a_price, b_price):
    try:
        pa, pb = float(a_price or 0), float(b_price or 0)
    except (TypeError, ValueError):
        return True
    if pa <= 0 or pb <= 0:
        return True
    return max(pa, pb) / min(pa, pb) <= PRICE_RATIO


fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(f"{name}: {detail}")

print(f"Garuda · RIVAL GATE · {SUB}\n" + "=" * 46)

jpath = os.path.join(outdir, "rivals.json")
ppath = os.path.join(outdir, "rival_products.csv")
if not (os.path.exists(jpath) and os.path.exists(ppath)):
    print("❌ RED — run stages 3 and 4 first."); sys.exit(1)
rj = json.load(open(jpath))
products = {p["cly_riv_id"]: p for p in rj["products"]}

# our OWN copy of the segment rules (independent re-derivation)
_seg = json.load(open(os.path.join(RP.RIVAL_VEDA, "segment_rules.json")))
SUGAR_TIER = _seg["sugar_tiers"]["map"]
def tier(s): return SUGAR_TIER.get((s or "").strip().lower(), s or "")

# ---- G1 FRESH ----
fresh = os.path.getmtime(jpath) >= os.path.getmtime(ppath)
check("G1. fresh (rivals newer than grouped products)", fresh,
      "rivals.json older than rival_products.csv — re-run stage4_map.py")

# ---- G2 RULES HOLD (re-derive every emitted pair independently) ----
prod_by_id = products
broken = []
for p in rj["products"]:
    for v in p["rivals"]:
        o = prod_by_id.get(v["rival_id"])
        if not o:
            broken.append(f"{p['cly_riv_id']} -> {v['rival_id']} (rival not a known product)"); continue
        why = None
        if not p.get("resolved") or not o.get("resolved"):                    why = "missing-data (per-unit not resolved — should not pair)"
        elif RP.same_family(p["product_name"], p.get("canonical_brand") or p["norm_brand"], p.get("company"),
                            o["product_name"], o.get("canonical_brand") or o["norm_brand"], o.get("company")): why = "same brand/family"
        elif not p["type"] or p["type"] != o["type"]:                         why = "type"
        elif p["flavour"] != o["flavour"]:                                    why = "flavour"
        elif tier(p["sugar"]) != tier(o["sugar"]):                            why = "sugar tier"
        elif _facets_differ(p, o):                                            why = "name-facet band (e.g. cocoa%)"
        elif bool(p.get("is_multi")) != bool(o.get("is_multi")):             why = "pack occasion (single vs multi)"
        else:
            a = float(p.get("unit_size") or 0); b = float(o.get("unit_size") or 0)   # PER-UNIT size
            pf = (p["form"] or "").strip(); of = (o["form"] or "").strip()
            if not a or not b or not (max(a, b) / min(a, b) <= 1 + DELTA):    why = "size"
            elif FORM_MATTERS and (not pf or not of or pf != of):            why = "form not confirmed same"
            elif not _price_tier_ok(p.get("unit_price"), o.get("unit_price")): why = "price tier (cross-tier)"
        if why:
            broken.append(f"{p['product_name'][:22]} -> {v['rival_name'][:22]} ({why})")
check("G2. rules hold (re-derived independently)", not broken,
      f"{len(broken)} pair(s) violate the rules: " + " | ".join(broken[:3]))

# ---- G3 NO SELF / SAME-BRAND ----
selfs = sum(1 for p in rj["products"] for v in p["rivals"] if v["rival_id"] == p["cly_riv_id"])
sameb = sum(1 for p in rj["products"] for v in p["rivals"]
            if RP.same_family(p["product_name"], p.get("canonical_brand") or p["norm_brand"], p.get("company"),
                              v["rival_name"], v.get("rival_canonical_brand") or v["rival_brand"], v.get("rival_company")))
check("G3. no self / same-brand rival", selfs == 0 and sameb == 0,
      f"{selfs} self, {sameb} same-brand rival pairs")

# ---- G4 NO DUPLICATE rivals within a list ----
dups = 0
for p in rj["products"]:
    ids = [v["rival_id"] for v in p["rivals"]]
    dups += len(ids) - len(set(ids))
check("G4. no duplicate rivals in a list", dups == 0, f"{dups} duplicate rival rows")

# ---- G5 NO SILENT DROP (every grouped product present) ----
group_ids = {r["cly_riv_id"] for r in csv.DictReader(open(ppath))}
out_ids = set(products)
missing = group_ids - out_ids
check("G5. no silent drop (every product present, incl. zero-rival)", not missing,
      f"{len(missing)} grouped product(s) missing from the rival output")

# ---- G6 IDS unique ----
check("G6. cly_riv_id unique", len(out_ids) == len(rj["products"]),
      "duplicate cly_riv_id in the output")

# ---- G7 FORM CONFIRMED (independent guard for the strict-form fix) ----
# (a) no emitted rival pair may carry a blank form on either side;
# (b) no product labelled 'uncontested' may have a same-slot counterpart whose form is unread —
#     that product should have been HELD ('single must be earned'). Re-derived independently.
plist = list(rj["products"])
def _core(a, b):
    if a is b: return False
    if not a.get("resolved") or not b.get("resolved"): return False   # missing-data never a rival
    if RP.same_family(a["product_name"], a.get("canonical_brand") or a["norm_brand"], a.get("company"),
                      b["product_name"], b.get("canonical_brand") or b["norm_brand"], b.get("company")): return False
    if not a["type"] or a["type"] != b["type"]: return False
    if a["flavour"] != b["flavour"]: return False
    if tier(a["sugar"]) != tier(b["sugar"]): return False
    if _facets_differ(a, b): return False   # NAME-FACET band (cocoa% etc.) — mirror stage4
    if bool(a.get("is_multi")) != bool(b.get("is_multi")): return False   # single vs multi occasion
    x = float(a.get("unit_size") or 0); y = float(b.get("unit_size") or 0)   # PER-UNIT size
    if not (x and y and (max(x, y) / min(x, y) <= 1 + DELTA)): return False   # SYMMETRIC size band
    return _price_tier_ok(a.get("unit_price"), b.get("unit_price"))     # same PER-UNIT price tier
# when form matters, no rival pair may carry a blank form; when it doesn't, blank form is fine
blank_pairs = sum(1 for p in plist for v in p["rivals"]
                  if not (p["form"] or "").strip() or not (v["rival_form"] or "").strip()) if FORM_MATTERS else 0
bad_unc = []
if FORM_MATTERS:   # a blank form only compromises 'uncontested' when form is a competitive distinction
    for p in plist:
        if p.get("bucket") != "uncontested":
            continue
        if not (p["form"] or "").strip():
            bad_unc.append(f"{p['product_name'][:24]} (own form blank)")
            continue
        if any(_core(p, o) and not (o["form"] or "").strip() for o in plist):
            bad_unc.append(f"{p['product_name'][:24]} (blank-form counterpart)")
        # (c) independently RE-DERIVE the 'only you' claim: if a fully-valid, same-KNOWN-form rival
        #     actually exists, this product was NEVER uncontested (the asymmetric-size bug produced
        #     exactly this). With the symmetric size test, GREEN now truly guards 'single must be earned'.
        elif any(_core(p, o) and (o["form"] or "").strip() == (p["form"] or "").strip() for o in plist):
            bad_unc.append(f"{p['product_name'][:24]} (real same-form rival exists)")
check("G7. form confirmed (no blank mixed; uncontested earned)", blank_pairs == 0 and not bad_unc,
      f"{blank_pairs} rival pair(s) with a blank form; {len(bad_unc)} over-claimed uncontested: "
      + " | ".join(bad_unc[:3]))

# ---- SURFACE the PRICE BAND (GREEN != CLEAN) ----
# The price cutoff is a JUDGMENT, and the gate cannot INDEPENDENTLY verify it (G2 reads the SAME
# bands.json PRICE_RATIO that stage 4 used — GREEN only proves it was applied consistently, not that
# the value is right). So we do NOT pretend to verify it — we SHOW it for a human/Yash sanity-check,
# and flag when the cutoff sits in a dense region (many borderline drops = likely too aggressive).
ct_ratios = [float(v["price_ratio"]) for p in rj["products"] for v in p.get("cross_tier", [])
             if str(v.get("price_ratio") or "").strip()]
n_ct = len(ct_ratios)
border = sum(1 for r in ct_ratios if PRICE_RATIO <= r < PRICE_RATIO * 1.2)

print("=" * 46)
pairs = sum(p["n_rivals"] for p in rj["products"])
zero = sum(1 for p in rj["products"] if p["n_rivals"] == 0)
print(f"   {len(rj['products'])} products · {pairs} rival pairs · {zero} with no rival · size ±{int(DELTA*100)}%")
_flag = f"  ⚠ {border} borderline — cutoff may be too aggressive, review" if n_ct and border > 0.3 * n_ct else ""
print(f"   PRICE band {PRICE_RATIO:.2f}x (not gate-verified — a judgment) · {n_ct} cross-tier held out{_flag}")
# write a status marker the dashboard reads (so it doesn't re-run the gate for every shelf)
json.dump({"status": "RED" if fails else "GREEN", "products": len(rj["products"]), "pairs": pairs,
           "zero": zero, "fails": fails},
          open(os.path.join(outdir, "gate_status.json"), "w"), indent=1)
if fails:
    print(f"❌ RED — do NOT show ({len(fails)} check(s) failed):")
    for f in fails: print("   -", f)
    sys.exit(1)
print("✅ GREEN — rival output is fresh, rule-consistent and complete.")
sys.exit(0)
