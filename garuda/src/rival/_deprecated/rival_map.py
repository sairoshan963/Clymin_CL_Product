#!/usr/bin/env python3
"""
Garuda · RIVAL MAPPING  (branch: 2026-07-21-rival-mapping-testing)

For each product: the products it actually competes with.
READ-ONLY on the mapping engine — reads its outputs, writes only under .../rivals/.

THE LOCKED RULES (decided with Roshan, POC — strict first, loosen later):
  rival  = DIFFERENT BRAND            (siblings allowed: Thums Up vs Sprite are rivals for now)
  TYPE     must match                 (cola never rivals wine / water / mixer)
  FLAVOUR  must match                 (cola ≠ orange)
  SUGAR    must match                 (zero ≠ regular)
  SIZE     within ±10% of TOTAL qty   (a can never rivals a bottle)
  PACK     EXACT match                (1↔1, 2↔2, 4↔4)
  PRICE    shown, NEVER used to filter (so an undercutting rival stays visible)
  no rivals -> show empty, do NOT widen

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/rival_map.py
"""
import json, os, sys, hashlib, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rival_paths as RP           # OUR config — zero engine imports (isolation rule)

ROOT = RP.ROOT
SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
SIZE_DELTA = 0.10          # ±10% on total quantity
CATALOG = RP.CATALOG
LABELS = RP.labels(SUB)

cat = json.load(open(CATALOG))
CAT_FP = hashlib.sha1(open(CATALOG, "rb").read()).hexdigest()[:12]   # staleness stamp
labels = json.load(open(LABELS)) if os.path.exists(LABELS) else {}

# Listing attributes are keyed by IDENTITY (platform, source_id) — NEVER by product name.
# BUG THIS FIXES (2026-07-21, caught by Roshan before Yash saw it): the review page joined photos
# on the display name ("Coca-Cola · 750 ml") against the app name ("Coca-Cola Diet Coke Diets &
# Lights"). They never match, so a startswith() fallback grabbed whatever shared a prefix — 0 exact
# matches out of 314, and Coca-Cola 750ml was showing DIET COKE's photo. Names are not identities;
# they get reworded and joins on them rot silently. So rival_map now carries photo/form/sugar
# through on the identity key and the page has nothing left to guess.
# form comes from OUR own classifier (rival_form.py): the app's text where it states the format,
# else read from the product photo. Blank when neither is confident — blank beats wrong.
_FL = os.path.join(RP.rivals_dir(SUB), "form_labels.json")
FORM = json.load(open(_FL)) if os.path.exists(_FL) else {}

listing = {}
for r in json.load(open(RP.normalized(SUB))):
    listing[(r["platform"], str(r["source_id"]))] = {
        "sugar": (r.get("sugar") or "").strip(),
        # prefer our own label (text-or-photo); fall back to whatever the engine parsed
        "form": (FORM.get(f"{r['platform']}_{r['source_id']}", {}).get("form")
                 or (r.get("form") or "").strip()),
        "form_source": FORM.get(f"{r['platform']}_{r['source_id']}", {}).get("source", "engine-text"),
        "image_url": r.get("image_url") or "",
        "name": r.get("name") or "",
    }
sugar = {k: v["sugar"] for k, v in listing.items()}

prods = [p for p in cat["products"] if p.get("sub") == SUB]


def enrich(p):
    names = [l.get("name") or "" for l in p.get("listings", [])]
    lab = next((labels[n] for n in names if n in labels), None)
    p["_type"] = (lab or {}).get("type", "")
    p["_flav"] = (lab or {}).get("flavour", "")
    p["_sugar"] = next((sugar.get((l["platform"], str(l["source_id"])), "")
                        for l in p.get("listings", []) if sugar.get((l["platform"], str(l["source_id"])))), "")
    p["_qty"] = (p.get("qty_ml_or_g") or 0) * (p.get("pack_count") or 1)
    p["_pack"] = p.get("pack_count") or 1
    pr = [l["price"] for l in p.get("listings", []) if isinstance(l.get("price"), (int, float))]
    p["_price"] = min(pr) if pr else None
    # MRP is the printed price — take the max seen, since apps sometimes omit it (None != cheaper)
    mr = [l["mrp"] for l in p.get("listings", []) if isinstance(l.get("mrp"), (int, float))]
    p["_mrp"] = max(mr) if mr else None
    p["_apps"] = sorted({l["platform"] for l in p.get("listings", [])})
    # photo + form by IDENTITY — first listing that actually has one. Never name-matched.
    ids = [(l["platform"], str(l["source_id"])) for l in p.get("listings", [])]
    p["_ids"] = ["|".join(i) for i in ids]
    p["_img"] = next((listing[i]["image_url"] for i in ids
                      if i in listing and listing[i]["image_url"]), "")
    p["_form"] = next((listing[i]["form"] for i in ids
                       if i in listing and listing[i]["form"]), "")
    p["_form_src"] = next((listing[i]["form_source"] for i in ids
                           if i in listing and listing[i]["form"]), "")
    p["_img_src"] = "identity" if p["_img"] else "none"     # never "guessed" — that path is gone
    return p


prods = [enrich(p) for p in prods]


def is_rival(me, o):
    if o is me:
        return False
    if (o.get("brand") or "").strip().lower() == (me.get("brand") or "").strip().lower():
        return False                                     # different BRAND
    if not me["_type"] or me["_type"] != o["_type"]:
        return False                                     # TYPE must match
    if me["_flav"] != o["_flav"]:
        return False                                     # FLAVOUR must match
    if me["_sugar"] != o["_sugar"]:
        return False                                     # SUGAR must match
    if me["_pack"] != o["_pack"]:
        return False                                     # PACK exact
    if not me["_qty"] or not o["_qty"]:
        return False
    if not (1 - SIZE_DELTA <= o["_qty"] / me["_qty"] <= 1 + SIZE_DELTA):
        return False                                     # SIZE ±10%
    return True


MISSES = []   # suspected mapping-engine recall misses, surfaced (not silently swallowed)


def collapse(riv, owner):
    """Two rivals that are the SAME product (same brand+size+pack, no shared app) show as ONE row.

    Decision 2 (2026-07-21, Roshan: "no need of duplicates"): the client must never see the same
    product twice. We collapse for DISPLAY, and log the pair to mapping_misses.csv so the root cause
    (a stage-3 recall miss) is still visible and fixable — hiding it in rival code alone would be
    treating the symptom.
    """
    out, used = [], set()
    for i, a in enumerate(riv):
        if i in used:
            continue
        same = [a]
        for j in range(i + 1, len(riv)):
            b = riv[j]
            if j in used:
                continue
            if ((a.get("brand") or "").strip().lower() == (b.get("brand") or "").strip().lower()
                    and a["_qty"] == b["_qty"] and a["_pack"] == b["_pack"]
                    and not (set(a["_apps"]) & set(b["_apps"]))):
                same.append(b); used.add(j)
                MISSES.append({"subcategory": SUB, "seen_in_rivals_of": owner.get("name"),
                               "brand": a.get("brand"), "size": a["_qty"], "pack": a["_pack"],
                               "product_a": a.get("name"), "apps_a": "|".join(a["_apps"]),
                               "product_b": b.get("name"), "apps_b": "|".join(b["_apps"])})
        if len(same) == 1:
            out.append(a); continue
        # one row for the collapsed product: cheapest name/price, union of apps, all variants listed
        best = min(same, key=lambda x: (x["_price"] is None, x["_price"]))
        m = dict(best)
        m["_apps"] = sorted({p for x in same for p in x["_apps"]})
        m["_also_listed_as"] = [x.get("name") for x in same if x is not best]
        out.append(m)
    return out


results = []
for me in prods:
    riv = collapse([o for o in prods if is_rival(me, o)], me)
    results.append({
        "product": me.get("name"), "brand": me.get("brand"), "company": me.get("company"),
        "type": me["_type"], "flavour": me["_flav"], "sugar": me["_sugar"],
        "size": me["_qty"], "pack": me["_pack"], "price": me["_price"], "mrp": me["_mrp"], "apps": me["_apps"],
        "form": me["_form"], "form_source": me["_form_src"], "image_url": me["_img"], "image_source": me["_img_src"], "listing_ids": me["_ids"],
        "n_rivals": len(riv),
        # same_company flag (decision 1, 2026-07-21): siblings STAY in for POC — 89% of lists already
        # carry a real outside rival — but each row is tagged so a client can filter siblings out later.
        # A rival carries the SAME fields as the product (type/flavour/sugar too, not just price):
        # they must be equal for it to BE a rival, so printing them on both sides is how a reviewer
        # verifies the rule actually held instead of taking the engine's word for it.
        "rivals": sorted([{ "product": r.get("name"), "brand": r.get("brand"), "company": r.get("company"),
                            "type": r["_type"], "flavour": r["_flav"], "sugar": r["_sugar"],
                            "same_company": bool(r.get("company")) and (r.get("company") or "").strip().lower()
                                            == (me.get("company") or "#").strip().lower(),
                            "size": r["_qty"], "pack": r["_pack"], "price": r["_price"], "mrp": r["_mrp"], "apps": r["_apps"],
                            "form": r["_form"], "image_url": r["_img"], "listing_ids": r["_ids"],
                            "also_listed_as": r.get("_also_listed_as", [])}
                          for r in riv], key=lambda x: (x["price"] is None, x["price"])),
    })

outdir = RP.rivals_dir(SUB)
outp = os.path.join(outdir, "rivals.json")
json.dump({"built_from": {"catalog_fingerprint": CAT_FP, "catalog_products": cat.get("distinct_products")},
           "generated_at": time.time(), "subcategory": SUB,
           "rules": {"different_brand": True, "type": "must match", "flavour": "must match",
                     "sugar": "must match", "pack": "exact", "size_delta": SIZE_DELTA,
                     "price": "shown, not filtered", "no_rivals": "show empty"},
           "products": results}, open(outp, "w"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------------------------------------
# RIVAL_INPUT.CSV — the receipt of what rival actually READ, written into our own folder.
# Roshan: "we need it in this folder, why do we have to see the mapping engine file".
# We deliberately do NOT copy normalized.json here: two copies of the same data drift apart, and
# the fix that reaches one would silently miss the other (today's brand repairs reached rivals for
# free precisely because there is ONE copy). So this is an OUTPUT — a receipt, not a source of
# truth — showing every attribute rival used per product, with the identity key beside it, so the
# whole decision is auditable without leaving garuda-intel/<cat>/<sub>/rivals/.
# ---------------------------------------------------------------------------------------------
import csv

_pin, _city, _snap = RP.PINCODE, RP.CITY, RP.SNAPSHOT_DATE

PROD_COLS = ["product_name", "brand", "company", "type", "flavour", "sugar", "form",
           "size_ml_g", "pack_count", "price", "mrp", "apps", "n_apps", "n_rivals",
           "listing_ids", "image_url", "image_source", "label_source", "form_source",
           "pincode", "city", "snapshot_date", "catalog_fingerprint"]
in_rows = []
for me, r in zip(prods, results):
    names = [l.get("name") or "" for l in me.get("listings", [])]
    lab_src = next((n for n in names if n in labels), "")
    in_rows.append({
        "product_name": r["product"], "brand": r["brand"], "company": r["company"],
        "type": r["type"], "flavour": r["flavour"], "sugar": r["sugar"], "form": r["form"],
        "size_ml_g": r["size"], "pack_count": r["pack"], "price": r["price"], "mrp": r["mrp"],
        "apps": "|".join(r["apps"]), "n_apps": len(r["apps"]), "n_rivals": r["n_rivals"],
        "listing_ids": "|".join(r["listing_ids"]), "image_url": r["image_url"],
        "image_source": r["image_source"], "form_source": r.get("form_source", ""),
        # where the type/flavour label came from — blank means UNLABELLED, so this product can
        # never have a rival (type must match) and that is visible rather than mysterious
        "label_source": lab_src or "(no label)",
        "pincode": _pin, "city": _city, "snapshot_date": _snap, "catalog_fingerprint": CAT_FP,
    })
ipath = os.path.join(outdir, "rival_normalisation_products.csv")
with open(ipath, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=PROD_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(in_rows)
_nolab = sum(1 for x in in_rows if x["label_source"] == "(no label)")
_noform = sum(1 for x in in_rows if not x["form"])
print(f"  NORMALISATION (products): {len(in_rows)} rows · {_nolab} unlabelled (can never have a "
      f"rival) · {_noform} without form → {os.path.relpath(ipath, ROOT)}")

# --- the per-LISTING view: what each APP actually said, so the raw data is reviewable here too ---
# 397 app rows vs 349 products — the difference is cross-app matching done by the mapping engine.
LIST_COLS = ["platform", "source_id", "listing_name", "brand", "size_ml_g", "pack_count",
             "flavour", "sugar", "form", "form_source", "price", "mrp", "image_url",
             "pincode", "city", "snapshot_date", "catalog_fingerprint"]
lrows = []
for r in json.load(open(RP.normalized(SUB))):
    k = (r["platform"], str(r["source_id"]))
    li = listing.get(k, {})
    lrows.append({"platform": r["platform"], "source_id": r["source_id"],
                  "listing_name": r.get("name"), "brand": r.get("norm_brand"),
                  "size_ml_g": r.get("qty_ml_or_g"), "pack_count": r.get("pack_count"),
                  "flavour": r.get("flavour"), "sugar": r.get("sugar"),
                  "form": li.get("form", ""), "form_source": li.get("form_source", ""),
                  "price": r.get("price"), "mrp": r.get("mrp"), "image_url": r.get("image_url"),
                  "pincode": _pin, "city": _city, "snapshot_date": _snap,
                  "catalog_fingerprint": CAT_FP})
lpath = os.path.join(outdir, "rival_normalisation_listings.csv")
with open(lpath, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=LIST_COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(lrows)
print(f"  NORMALISATION (listings): {len(lrows)} rows (what each APP said) "
      f"→ {os.path.relpath(lpath, ROOT)}")

# surface the collapsed pairs — they are stage-3 recall misses, NOT rival noise
if MISSES:
    import csv
    seen, uniq = set(), []
    for m in MISSES:
        k = (m["product_a"], m["product_b"])
        if k not in seen:
            seen.add(k); uniq.append(m)
    mp = os.path.join(outdir, "mapping_misses.csv")
    with open(mp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(uniq[0].keys())); w.writeheader(); w.writerows(uniq)
    print(f"  ⚠️  {len(uniq)} suspected mapping-engine misses (collapsed in rivals) → {os.path.relpath(mp, ROOT)}")

# ---------------------------------------------------------------------------------------------
# CSV OUTPUT — decided with Roshan 2026-07-21 (doubt 4, "Option A"): ONE ROW PER PRODUCT-RIVAL PAIR.
# A product with 4 rivals produces 4 rows, NOT one row with rival1..rival4 columns.
#   why: the rival count is unknown and varies by shelf (4 on soft drinks, a biscuit shelf could
#        give 15) so side-by-side columns would be mostly empty; and side-by-side data cannot be
#        sorted or filtered — "show every product where a rival is cheaper" is one filter here and
#        impossible in the wide shape. Glanceability is a VIEW problem, not a data problem.
# A product with ZERO rivals still gets ONE row with the rival columns blank — "nobody competes
# with you here" is a real finding, and dropping it would silently hide most of the shelf.
# ---------------------------------------------------------------------------------------------
import csv

CSV_COLS = [
    # location first — standing rule: every output row carries where/when it was captured
    "pincode", "city", "snapshot_date",
    # the product
    "category", "subcategory", "product_name", "brand", "company",
    "type", "flavour", "sugar", "size_ml_g", "pack_count", "price", "mrp", "apps_listed", "n_apps",
    # the rival (blank when n_rivals = 0)
    "rival_name", "rival_brand", "rival_company", "same_company",
    "rival_size_ml_g", "rival_pack_count", "rival_price", "rival_mrp", "rival_apps",
    # the comparison — BOTH rupees and percent (round for eyes, never for data)
    "price_diff_rs", "price_diff_pct", "n_rivals",
    # provenance — so any single row can be defended later
    "catalog_fingerprint", "rules_version", "generated_at",
]
RULES_VERSION = "rival-v1-strict-2026-07-21"
_gen = time.strftime("%Y-%m-%dT%H:%M:%S")

csv_rows = []
for r in results:
    base = {
        "pincode": _pin, "city": _city, "snapshot_date": _snap,
        "category": prods[0]["cat"], "subcategory": SUB,
        "product_name": r["product"], "brand": r["brand"], "company": r["company"],
        "type": r["type"], "flavour": r["flavour"], "sugar": r["sugar"],
        "size_ml_g": r["size"], "pack_count": r["pack"], "price": r["price"], "mrp": r.get("mrp"),
        "apps_listed": "|".join(r["apps"]), "n_apps": len(r["apps"]),
        "n_rivals": r["n_rivals"],
        "catalog_fingerprint": CAT_FP, "rules_version": RULES_VERSION, "generated_at": _gen,
    }
    if not r["rivals"]:
        csv_rows.append(base)                      # zero-rival row is KEPT, rival columns blank
        continue
    for v in r["rivals"]:
        row = dict(base)
        row.update({
            "rival_name": v["product"], "rival_brand": v["brand"], "rival_company": v["company"],
            "same_company": v.get("same_company"), "rival_size_ml_g": v["size"],
            "rival_pack_count": v["pack"], "rival_price": v["price"], "rival_mrp": v.get("mrp"),
            "rival_apps": "|".join(v["apps"]),
        })
        # price gap: rival minus me. NEGATIVE = the rival is cheaper than me (the row that matters).
        if isinstance(v["price"], (int, float)) and isinstance(r["price"], (int, float)) and r["price"]:
            row["price_diff_rs"] = round(v["price"] - r["price"], 2)
            row["price_diff_pct"] = round(100.0 * (v["price"] - r["price"]) / r["price"], 1)
        csv_rows.append(row)

csv_path = os.path.join(outdir, "rivals.csv")
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=CSV_COLS, extrasaction="ignore")
    w.writeheader()
    w.writerows(csv_rows)
_pairs = sum(1 for x in csv_rows if x.get("rival_name"))
print(f"  CSV: {len(csv_rows)} rows ({_pairs} product-rival pairs + "
      f"{len(csv_rows) - _pairs} zero-rival rows) → {os.path.relpath(csv_path, ROOT)}")

nr = sorted(r["n_rivals"] for r in results)
print(f"RIVAL MAP · {SUB}: {len(results)} products")
print(f"  rivals per product: min {nr[0]} · median {nr[len(nr)//2]} · max {nr[-1]}")
print(f"  products with ZERO rivals: {sum(1 for n in nr if n == 0)}")
print(f"  → {os.path.relpath(outp, ROOT)}")
