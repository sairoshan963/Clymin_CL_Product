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
  SIZE     within +/- delta of the PER-UNIT size (qty_ml_or_g)
                                     -> per-subcategory delta in garuda-rival-veda/rival_config.json
  PACK     EXACT match              (single<->single, 2<->2, 6<->6; a single never rivals a multipack)
  FORM     soft gate                (can != bottle only when BOTH known; blank does not block)
  PRICE    carried as a fact, NEVER used to filter
  no rivals -> KEPT as a zero-rival row (a real finding: nobody competes here)

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage4_map.py
"""
import json, os, sys, csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
pcsv = os.path.join(outdir, "rival_products.csv")
if not os.path.exists(pcsv):
    sys.exit(f"no rival_products.csv for {SUB!r} — run stage3_group.py first")

DELTA = RP.size_delta(SUB)

# sugar TIER map (segment_rules.json) — settled by 6 web checks: zero/diet/light compete, regular apart
_seg_path = os.path.join(RP.RIVAL_VEDA, "segment_rules.json")
_seg = json.load(open(_seg_path)) if os.path.exists(_seg_path) else {}
SUGAR_TIER = (_seg.get("sugar_tiers") or {}).get("map", {})


def tier(sugar):
    return SUGAR_TIER.get((sugar or "").strip().lower(), sugar or "")


prods = list(csv.DictReader(open(pcsv)))
for p in prods:
    p["_size"] = float(p["qty_ml_or_g"]) if p["qty_ml_or_g"] else 0.0
    p["_tier"] = tier(p["sugar"])


def is_rival(me, o):
    if o is me:
        return False
    if (me["norm_brand"] or "").strip().lower() == (o["norm_brand"] or "").strip().lower():
        return False                                             # DIFFERENT brand
    if not me["type"] or me["type"] != o["type"]:
        return False                                             # TYPE must match
    if me["flavour"] != o["flavour"]:
        return False                                             # FLAVOUR must match
    if me["_tier"] != o["_tier"]:
        return False                                             # SUGAR tier must match
    if me["pack_count"] != o["pack_count"]:
        return False                                             # PACK exact
    if not me["_size"] or not o["_size"]:
        return False
    if not (1 - DELTA <= o["_size"] / me["_size"] <= 1 + DELTA):
        return False                                             # SIZE +/- delta (per-unit)
    # FORM soft gate: block only when BOTH known and different
    if me["form"] and o["form"] and me["form"] != o["form"]:
        return False
    return True


def rival_view(me, o):
    return {
        "rival_id": o["cly_riv_id"], "rival_name": o["product_name"],
        "rival_brand": o["norm_brand"], "rival_company": o["company"],
        "same_company": bool(o["company"]) and o["company"].strip().lower() == (me["company"] or "#").strip().lower(),
        "rival_type": o["type"], "rival_flavour": o["flavour"], "rival_sugar": o["sugar"],
        "rival_form": o["form"], "rival_size_ml_g": o["qty_ml_or_g"], "rival_pack_count": o["pack_count"],
        "rival_platforms": o["platforms"], "rival_price_by_app": o["price_by_app"], "rival_min_price": o["min_price"],
        "rival_mrp": o.get("mrp", ""),
    }


results = []
for me in prods:
    riv = sorted((rival_view(me, o) for o in prods if is_rival(me, o)),
                 key=lambda r: (r["rival_min_price"] in ("", None), r["rival_min_price"]))
    results.append({
        "cly_riv_id": me["cly_riv_id"], "product_name": me["product_name"],
        "norm_brand": me["norm_brand"], "company": me["company"],
        "type": me["type"], "flavour": me["flavour"], "form": me["form"], "sugar": me["sugar"],
        "qty_ml_or_g": me["qty_ml_or_g"], "pack_count": me["pack_count"],
        "platforms": me["platforms"], "price_by_app": me["price_by_app"], "min_price": me["min_price"],
        "n_rivals": len(riv), "rivals": riv,
    })

# ---- rivals.json (nested: product -> its rival list) ----
json.dump({"subcategory": SUB, "size_delta": DELTA, "n_products": len(results),
           "products": results}, open(os.path.join(outdir, "rivals.json"), "w"),
          indent=1, ensure_ascii=False)

# ---- TWO CSV files (Roshan 2026-07-22): keep products WITH rivals and products with NO rival
#      in SEPARATE files, so the competitive sets and the uncontested products are never mixed.
#        rivals_matched.csv     — one row per product-rival PAIR (products that have rivals)
#        rivals_uncontested.csv — one row per product with ZERO rivals ("nobody competes here")
PAIR_COLS = ["cly_riv_id", "product_name", "norm_brand", "company", "type", "flavour", "form", "sugar",
             "qty_ml_or_g", "pack_count", "platforms", "price_by_app",
             "rival_id", "rival_name", "rival_brand", "rival_company", "same_company",
             "rival_form", "rival_size_ml_g", "rival_pack_count", "rival_platforms", "rival_price_by_app",
             "n_rivals", "pincode", "city", "snapshot_date"]
UNC_COLS = ["cly_riv_id", "product_name", "norm_brand", "company", "type", "flavour", "form", "sugar",
            "qty_ml_or_g", "pack_count", "platforms", "price_by_app", "pincode", "city", "snapshot_date"]

matched_rows, uncontested_rows = [], []
for r in results:
    base = {k: r[k] for k in ("cly_riv_id", "product_name", "norm_brand", "company", "type",
                              "flavour", "form", "sugar", "qty_ml_or_g", "pack_count",
                              "platforms", "price_by_app", "n_rivals")}
    base.update({"pincode": RP.PINCODE, "city": RP.CITY, "snapshot_date": RP.SNAPSHOT_DATE})
    if not r["rivals"]:
        uncontested_rows.append(base)                            # NO-RIVAL file
        continue
    for v in r["rivals"]:
        row = dict(base); row.update(v); matched_rows.append(row)   # WITH-RIVAL file

with open(os.path.join(outdir, "rivals_matched.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=PAIR_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(matched_rows)
with open(os.path.join(outdir, "rivals_uncontested.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=UNC_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(uncontested_rows)

nr = sorted(r["n_rivals"] for r in results)
pairs = sum(r["n_rivals"] for r in results)
zero = sum(1 for r in results if r["n_rivals"] == 0)
sib = sum(1 for r in results for v in r["rivals"] if v["same_company"])
print(f"RIVAL STAGE 4 · MAP · {SUB}")
print(f"  {len(results)} products · size delta ±{int(DELTA*100)}%")
print(f"  rivals per product: min {nr[0]} · median {nr[len(nr)//2]} · max {nr[-1]}")
print(f"  {pairs} rival pairs · {zero} products with NO rival · {sib} pairs are same-company siblings")
print(f"  → rivals_matched.csv     ({len(matched_rows)} pair rows — products WITH rivals)")
print(f"  → rivals_uncontested.csv ({len(uncontested_rows)} rows — products with NO rival)")
print(f"  → rivals.json            (nested, for the review page)")
