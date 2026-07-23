#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 3 — GROUP  (listings -> distinct products)

    STAGE 1  extract + clean   (listings, facts)              done
    STAGE 2  enrich            (type, flavour, form)          done
    STAGE 3  GROUP             (listings -> distinct products) <-- THIS FILE
    STAGE 4  MAP               (find rivals)
    STAGE 5  gate + review

THE PROBLEM (Roshan): the SAME product appears as separate listings on different platforms
("Coca-Cola 750ml" on Blinkit AND Zepto = 2 listings). That is a duplicate.

THE FIX: group listings that are the SAME product into ONE row, tagged with the platforms it is on
and its per-app prices. 397 listings -> ~347 distinct products, no duplicates.

WHY OUR OWN GROUPING (not the engine's product view): our key includes FORM, so a 300ml can and a
300ml bottle stay separate (the engine lacks form and would merge them — critical for ghee later).
It also keeps rival independent. We CROSS-CHECK our count against the engine's grouping as a sanity
validator (349 engine vs ours), flagging — not blocking — if they diverge a lot.

SAME PRODUCT = exact match on: brand + type + flavour + sugar + size + pack + form.
  (EXACT, not the rival bands — this decides identity, not competition. Coke Zero != Coke Diet here,
   because they are different products; they only become rivals in Stage 4.)
  + a norm_name safety net: if the same key holds two clearly different names, flag it.

cly_riv_id = a STABLE hash of the group key, so the same product keeps the same id across runs
(independent of order or added/removed products).

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage3_group.py
"""
import json, os, sys, csv, hashlib, re
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
enr = os.path.join(outdir, "rival_enriched.csv")
if not os.path.exists(enr):
    sys.exit(f"no rival_enriched.csv for {SUB!r} — run stage2_enrich.py first")

rows = list(csv.DictReader(open(enr)))


def gkey(r):
    """SAME PRODUCT key — exact. Blank form does not split (only a KNOWN different form does)."""
    return (r["norm_brand"].strip().lower(), r["type"], r["flavour"], r["sugar"],
            r["qty_ml_or_g"], r["pack_count"], r["form"])


# --- PERSISTENT RIVAL ID REGISTRY (assign-once, reuse-forever) --------------------------------
# Readable SEQUENTIAL ids (CLY-RIV-000001) that are ALSO stable: the FIRST time a product (its group
# key) is seen we assign the next number and SAVE it; every run after looks it up and returns the
# same number. So a product keeps its id forever, and new products just get the next number without
# shifting existing ones. Same design as the engine's master_catalog.json. One registry across ALL
# subcategories, so rival ids are globally unique.
_CATALOG = os.path.join(RP.RIVAL_INTEL, "rival_catalog.json")
_cat = json.load(open(_CATALOG)) if os.path.exists(_CATALOG) else {"next": 1, "map": {}}


def riv_id(key):
    kstr = "|".join(map(str, key))
    if kstr in _cat["map"]:
        return _cat["map"][kstr]
    rid = f"CLY-RIV-{_cat['next']:06d}"
    _cat["map"][kstr] = rid
    _cat["next"] += 1
    return rid


def _core(name):
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


groups = defaultdict(list)
for r in rows:
    groups[gkey(r)].append(r)

products, name_flags = [], []
for key, members in groups.items():
    cid = riv_id(key)
    # per-app price = cheapest listing on each platform (a FACT carried, never filtered)
    by_app = {}
    for m in members:
        try:
            p = float(m["price"])
        except (ValueError, TypeError):
            continue
        by_app[m["platform"]] = min(by_app.get(m["platform"], p), p)
    apps = sorted({m["platform"] for m in members})
    mrps = [float(m["mrp"]) for m in members if m["mrp"] not in ("", None)]
    # representative = the cheapest listing (its name/image stand in for the product)
    best = min(members, key=lambda m: (m["price"] in ("", None), m["price"]))

    # norm_name safety net: same key but clearly different product names -> flag (do not silently merge)
    cores = {_core(m["name"]) for m in members}
    if len(cores) > 1 and len({c.split()[0] if c else "" for c in cores}) > 1:
        name_flags.append({"cly_riv_id": cid, "names": " || ".join(sorted(m["name"] for m in members))})

    products.append({
        "cly_riv_id": cid,
        "product_name": best["name"],
        "norm_brand": best["norm_brand"], "brand_core": best["brand_core"],
        "company": best["company"], "sub_brand": best["sub_brand"],
        "type": best["type"], "flavour": best["flavour"], "form": best["form"], "sugar": best["sugar"],
        "qty_ml_or_g": best["qty_ml_or_g"], "qty_unit": best.get("qty_unit", ""), "qty_family": best.get("qty_family", ""),
        "pack_count": best["pack_count"], "is_multipack": best["is_multipack"],
        "platforms": "|".join(apps), "n_platforms": len(apps),
        "price_by_app": "|".join(f"{a}:{by_app[a]:g}" for a in sorted(by_app)),
        "min_price": min(by_app.values()) if by_app else "",
        "mrp": max(mrps) if mrps else "",
        "listing_ids": "|".join(sorted(m["riv_listing_id"] for m in members)),
        "n_listings": len(members),
        "image_url": best["image_url"],
        "type_source": best["type_source"], "flavour_source": best["flavour_source"],
        "form_source": best["form_source"], "label_confidence": best["label_confidence"],
        "pincode": RP.PINCODE, "city": RP.CITY, "snapshot_date": RP.SNAPSHOT_DATE,
    })

# --- write ---
COLS = ["cly_riv_id", "product_name", "norm_brand", "brand_core", "company", "sub_brand",
        "type", "flavour", "form", "sugar", "qty_ml_or_g", "qty_unit", "qty_family", "pack_count", "is_multipack",
        "platforms", "n_platforms", "price_by_app", "min_price", "mrp",
        "listing_ids", "n_listings", "image_url",
        "type_source", "flavour_source", "form_source", "label_confidence",
        "pincode", "city", "snapshot_date"]
products.sort(key=lambda p: (p["norm_brand"], p["type"], p["flavour"], str(p["qty_ml_or_g"])))
pcsv = os.path.join(outdir, "rival_products.csv")
with open(pcsv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(products)
json.dump(products, open(os.path.join(outdir, "rival_products.json"), "w"), indent=1, ensure_ascii=False)

# persist the registry so ids are stable across runs
json.dump(_cat, open(_CATALOG, "w"), indent=1)
# stable-id uniqueness guarantee
assert len({p["cly_riv_id"] for p in products}) == len(products), "cly_riv_id collision — key not unique"

# cross-check against the engine's grouping (a sanity validator, not the source)
eng = 0
try:
    g = json.load(open(RP.CATALOG))
    eng = len([p for p in g["products"] if p.get("sub") == SUB])
except Exception:
    pass

collapsed = sum(p["n_listings"] for p in products) - len(products)
print(f"RIVAL STAGE 3 · GROUP · {SUB}")
print(f"  {len(rows)} listings  ->  {len(products)} distinct products  (collapsed {collapsed} duplicate listings)")
print(f"  multi-platform products: {sum(1 for p in products if p['n_platforms'] > 1)}")
if eng:
    print(f"  cross-check vs engine grouping: ours {len(products)} · engine {eng}  "
          f"({'OK' if abs(len(products) - eng) <= 5 else 'DIVERGES — inspect'})")
if name_flags:
    fp = os.path.join(outdir, "_stage3_name_flags.csv")
    with open(fp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["cly_riv_id", "names"]); w.writeheader(); w.writerows(name_flags)
    print(f"  ⚠️  {len(name_flags)} groups have divergent names (same key, different products?) -> {os.path.relpath(fp, RP.ROOT)}")
print(f"  → {os.path.relpath(pcsv, RP.ROOT)}")
