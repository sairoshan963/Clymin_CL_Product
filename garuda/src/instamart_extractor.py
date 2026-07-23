#!/usr/bin/env python3
"""
Garuda · Instamart Extractor (Prototype 2)
Reads Akash's raw Instamart soft-drinks JSON (Swiggy "Gandalf" format, READ-ONLY)
and writes a clean product list per Garuda's CLEAN PRODUCT schema.
Products are deeply nested; each SKU is a 'variation' dict with skuId+displayName+price.
"""
import json, glob, os, csv, re

import subcategories as SC
ROOT = SC.ROOT
TARGET, C = SC.cfg()
RAW_DIR = C["instamart_dir"]
OUT_DIR = SC.out_dir(TARGET)
PINCODE = SC.PINCODE
CATEGORY = C["category"]

import sys
_COLS_HDR = "platform,category,subcategory,source_id,name,brand,pack_text,platform_type,platform_form,product_id,price,mrp,in_stock,image_url,raw_ref,pincode\n"
RAW_DIRS = [d for d in (RAW_DIR if isinstance(RAW_DIR, list) else [RAW_DIR]) if d and os.path.isdir(d)]
if not RAW_DIRS:   # Instamart doesn't carry this subcategory
    json.dump([], open(os.path.join(OUT_DIR, "instamart_clean.json"), "w"))
    open(os.path.join(OUT_DIR, "instamart_clean.csv"), "w").write(_COLS_HDR)
    print(f"GARUDA · Instamart {TARGET}: not carried on this platform → 0 products")
    sys.exit(0)

def price_units(price_obj, key):
    """price['offerPrice']['units'] -> int, None-safe."""
    try:
        v = price_obj.get(key, {}).get("units")
        return int(str(v).replace(",", "")) if v not in (None, "") else None
    except Exception:
        return None

# --- NEW (2026-07-23): the 3 signals the platform HANDS us instead of guessing ---
_FORMWORD = re.compile(r"\b(pouch|tetra ?pak|tetra|carton|bottle|can|jar|tin|box|packet|sachet|cup|tub|bar|blister)\b", re.I)

def ist_form(p):
    """Packaging word Instamart states (mostly inside subCategoryType like 'Tetra Milk', else the name).
    Partial (~16%); blank otherwise -> vision fills it downstream."""
    for src in (p.get("subCategoryType") or "", p.get("displayName") or ""):
        m = _FORMWORD.search(src)
        if m:
            w = m.group(1).lower().replace(" ", "")
            return "tetra" if w in ("tetra", "tetrapak") else w
    return ""

def iter_products(obj, parent_pid=""):
    """A product SKU = a dict with skuId + displayName + a price dict. Thread the nearest
    parentProductId (the master id grouping a product's size-variants) down to each SKU."""
    if isinstance(obj, dict):
        pid = obj.get("parentProductId") or parent_pid
        if obj.get("skuId") and obj.get("displayName") and isinstance(obj.get("price"), dict):
            yield obj, pid
        for v in obj.values():
            yield from iter_products(v, pid)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_products(v, parent_pid)

records = {}
raw_seen = 0

for path in sorted(p for d in RAW_DIRS for p in glob.glob(os.path.join(d, "page_*.json"))):
    fname = os.path.basename(path)
    try:
        data = json.load(open(path))
    except Exception as e:
        print(f"  ! skip {fname}: {e}")
        continue
    for idx, (p, parent_pid) in enumerate(iter_products(data)):
        raw_seen += 1
        sid = str(p.get("skuId"))
        price_obj = p.get("price", {})
        offer = price_units(price_obj, "offerPrice")
        mrp = price_units(price_obj, "mrp")
        if offer is None:            # need a selling price
            continue
        imgs = p.get("imageIds") or []
        rec = {
            "platform": "instamart",
            "category": CATEGORY,
            "subcategory": TARGET,
            "source_id": sid,
            "name": p.get("displayName"),
            "brand": p.get("brandName") or None,
            "pack_text": p.get("quantityDescription") or None,
            "price": offer,
            "mrp": mrp,
            "in_stock": bool(p.get("inventory", {}).get("inStock", False)),
            "image_url": imgs[0] if imgs else None,   # raw Swiggy imageId (from data)
            "net_weight_g": p.get("weightInGrams"),   # net weight (matters for solids: biscuits/chips/rice)
            "manufacturer": None,                      # instamart feed carries no manufacturer
            # --- 3 signals extracted from the platform (2026-07-23) — read, don't guess ---
            "platform_type": (p.get("subCategoryType") or "").strip(),   # platform's own product-type (~100%)
            "platform_form": ist_form(p),                                # packaging word if stated (~16%)
            "product_id": parent_pid or sid,                             # master product id (groups variants)
            "raw_ref": f"{TARGET}/{fname}#{idx}",
            "pincode": PINCODE,
        }
        records.setdefault(sid, rec)

clean = list(records.values())

json_path = os.path.join(OUT_DIR, "instamart_clean.json")
json.dump(clean, open(json_path, "w"), indent=2, ensure_ascii=False)

csv_path = os.path.join(OUT_DIR, "instamart_clean.csv")
cols = ["platform","category","subcategory","source_id","name","brand","pack_text","net_weight_g","manufacturer","platform_type","platform_form","product_id","price","mrp","in_stock","image_url","raw_ref","pincode"]
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in clean:
        w.writerow(r)

print("="*60)
print(f"GARUDA · Instamart {TARGET} extractor")
print("="*60)
print(f"raw SKU dicts seen       : {raw_seen}")
print(f"clean products (deduped) : {len(clean)}")
in_stock = sum(1 for r in clean if r['in_stock'])
with_mrp = sum(1 for r in clean if r['mrp'] is not None)
with_brand = sum(1 for r in clean if r['brand'])
print(f"in stock                 : {in_stock}   | out of stock: {len(clean)-in_stock}")
print(f"have MRP                 : {with_mrp}   | missing MRP : {len(clean)-with_mrp}")
print(f"have brand               : {with_brand}   | missing brand: {len(clean)-with_brand}")
print(f"\nwrote: {os.path.relpath(json_path, ROOT)}")
print(f"wrote: {os.path.relpath(csv_path, ROOT)}")
print("\n--- 8 sample rows ---")
for r in clean[:8]:
    mrp = f"mrp ₹{r['mrp']}" if r['mrp'] else "mrp —"
    stock = "in-stock" if r['in_stock'] else "OOS"
    brand = (r['brand'] or "-")[:14]
    print(f"  [{r['source_id']:>10}] {(r['name'] or '')[:34]:<34} | {brand:<14} | {(r['pack_text'] or '')[:12]:<12} | ₹{r['price']:<4} | {mrp:<8} | {stock}")
