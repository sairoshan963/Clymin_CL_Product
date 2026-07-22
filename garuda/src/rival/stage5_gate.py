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
                  type/flavour/sugar-tier + size ±delta + pack exact + form soft-gate
  G3 NO SELF      no product is its own rival; no rival shares the product's brand
  G4 NO DUP       no rival product appears twice in one product's list
  G5 NO SILENT DROP every Stage-3 product appears in the output (incl. zero-rival)
  G6 IDS          cly_riv_id unique across products

Exit 0 = GREEN, 1 = RED (failures listed).
Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage5_gate.py
"""
import json, os, sys, csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
DELTA = RP.size_delta(SUB)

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
        if p["norm_brand"].strip().lower() == o["norm_brand"].strip().lower(): why = "same brand"
        elif not p["type"] or p["type"] != o["type"]:                         why = "type"
        elif p["flavour"] != o["flavour"]:                                    why = "flavour"
        elif tier(p["sugar"]) != tier(o["sugar"]):                            why = "sugar tier"
        elif p["pack_count"] != o["pack_count"]:                              why = "pack"
        else:
            a = float(p["qty_ml_or_g"] or 0); b = float(o["qty_ml_or_g"] or 0)
            if not a or not b or not (1 - DELTA <= b / a <= 1 + DELTA):       why = "size"
            elif p["form"] and o["form"] and p["form"] != o["form"]:          why = "form (both known, differ)"
        if why:
            broken.append(f"{p['product_name'][:22]} -> {v['rival_name'][:22]} ({why})")
check("G2. rules hold (re-derived independently)", not broken,
      f"{len(broken)} pair(s) violate the rules: " + " | ".join(broken[:3]))

# ---- G3 NO SELF / SAME-BRAND ----
selfs = sum(1 for p in rj["products"] for v in p["rivals"] if v["rival_id"] == p["cly_riv_id"])
sameb = sum(1 for p in rj["products"] for v in p["rivals"]
            if (v["rival_brand"] or "").strip().lower() == (p["norm_brand"] or "").strip().lower())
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

print("=" * 46)
pairs = sum(p["n_rivals"] for p in rj["products"])
zero = sum(1 for p in rj["products"] if p["n_rivals"] == 0)
print(f"   {len(rj['products'])} products · {pairs} rival pairs · {zero} with no rival · delta ±{int(DELTA*100)}%")
if fails:
    print(f"❌ RED — do NOT show ({len(fails)} check(s) failed):")
    for f in fails: print("   -", f)
    sys.exit(1)
print("✅ GREEN — rival output is fresh, rule-consistent and complete.")
sys.exit(0)
