#!/usr/bin/env python3
"""
Garuda · Blinkit Extractor (Prototype 1)
Reads Akash's raw Blinkit soft-drinks JSON (READ-ONLY) and writes a clean product
list per Garuda's CLEAN PRODUCT schema. No outside data. No modifying raw files.
"""
import json, glob, os, csv, re

# --- paths (relative to project root) ---
import subcategories as SC
ROOT = SC.ROOT
TARGET, C = SC.cfg()
RAW_DIR = C["blinkit_dir"]
OUT_DIR = SC.out_dir(TARGET)
PINCODE = SC.PINCODE
CATEGORY = C["category"]

import sys
_COLS_HDR = "platform,category,subcategory,source_id,name,brand,pack_text,platform_type,platform_form,product_id,price,mrp,in_stock,image_url,raw_ref,pincode\n"
RAW_DIRS = [d for d in (RAW_DIR if isinstance(RAW_DIR, list) else [RAW_DIR]) if d and os.path.isdir(d)]
if not RAW_DIRS:   # Blinkit doesn't carry this subcategory
    json.dump([], open(os.path.join(OUT_DIR, "blinkit_clean.json"), "w"))
    open(os.path.join(OUT_DIR, "blinkit_clean.csv"), "w").write(_COLS_HDR)
    print(f"GARUDA · Blinkit {TARGET}: not carried on this platform → 0 products")
    sys.exit(0)

def to_int_price(text):
    """'₹125' / '₹1,250' -> 125 / 1250 ; None-safe."""
    if not text:
        return None
    m = re.findall(r"[\d,]+", str(text))
    if not m:
        return None
    return int(m[0].replace(",", ""))

def iter_products(obj):
    """Walk the widget tree; a product = a dict whose 'data' has name.text AND a price.
    Yield the SNIPPET (parent of 'data') so we can also read its sibling 'tracking' (carries ptype).
    Same match condition as before -> identical product set, just more reach."""
    if isinstance(obj, dict):
        d = obj.get("data")
        if isinstance(d, dict) and isinstance(d.get("name"), dict) and d["name"].get("text") \
           and isinstance(d.get("normal_price"), dict):
            yield obj
        for v in obj.values():
            yield from iter_products(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_products(v)


# --- NEW (2026-07-23): mine the 3 signals the platform HANDS us instead of guessing them ---
_FORMWORD = re.compile(r"\b(pouch|tetra ?pak|tetra|carton|bottle|can|jar|tin|box|packet|sachet|cup|tub|bar|blister)\b", re.I)

def blinkit_ptype(prod):
    """Blinkit's OWN product-type label (tracking.common_attributes.ptype) — e.g. 'Toned Milk'. ~100%."""
    tr = prod.get("tracking") or {}
    return ((tr.get("common_attributes") or {}).get("ptype") or "").strip()

def blinkit_form(d):
    """Packaging word the platform states in the variant-sheet HEADER (the card name usually drops it):
    'Nandini Toned Milk Pouch' -> pouch. Present ~18-36%; blank otherwise (vision fills the gap downstream)."""
    try:
        snaps = d["group_actions"]["atc_actions"]["default"][0]["open_variant_bottom_sheet"]["data"]["response"]["snippets"]
        for s in snaps:
            t = ((s.get("data") or {}).get("title") or {}).get("text", "") or ""
            m = _FORMWORD.search(t)
            if m:
                w = m.group(1).lower().replace(" ", "")
                return "tetra" if w in ("tetra", "tetrapak") else w
    except Exception:
        pass
    return ""

records = {}          # source_id -> record (dedupe)
raw_seen = 0

for path in sorted(p for d in RAW_DIRS for p in glob.glob(os.path.join(d, "page_*.json"))):
    fname = os.path.basename(path)
    try:
        data = json.load(open(path))
    except Exception as e:
        print(f"  ! skip {fname}: {e}")
        continue
    for idx, prod in enumerate(iter_products(data)):
        d = prod.get("data") or {}
        raw_seen += 1
        sid = str(d.get("identity", {}).get("id")) if isinstance(d.get("identity"), dict) else None
        if not sid:
            continue
        price = to_int_price(d.get("normal_price", {}).get("text"))
        if price is None:
            continue
        mrp = to_int_price(d.get("mrp", {}).get("text")) if isinstance(d.get("mrp"), dict) else None
        rec = {
            "platform": "blinkit",
            "category": CATEGORY,
            "subcategory": TARGET,
            "source_id": sid,
            "name": d.get("name", {}).get("text"),
            # Blinkit DOES provide brand_name (it's a dict with .text, or a string).
            "brand": (lambda bn: bn.get("text") if isinstance(bn, dict) else (bn or None))(d.get("brand_name")),
            "pack_text": d.get("variant", {}).get("text") if isinstance(d.get("variant"), dict) else None,
            "price": price,
            "mrp": mrp,
            "in_stock": bool(d.get("inventory", 0) and d.get("inventory", 0) > 0),
            "image_url": d.get("image", {}).get("url") if isinstance(d.get("image"), dict) else None,
            "net_weight_g": None,          # blinkit feed carries no net weight
            "manufacturer": None,          # blinkit feed carries no manufacturer
            # --- 3 signals extracted from the platform (2026-07-23) — read, don't guess ---
            "platform_type": blinkit_ptype(prod),   # platform's own product-type label (~100%)
            "platform_form": blinkit_form(d),        # packaging word from the variant header (~18-36%)
            "product_id": sid,                       # stable id (blinkit's product id == source_id)
            "raw_ref": f"{TARGET}/{fname}#{idx}",
            "pincode": PINCODE,
        }
        records.setdefault(sid, rec)   # keep first occurrence (dedupe)

clean = list(records.values())

# --- write JSON ---
json_path = os.path.join(OUT_DIR, "blinkit_clean.json")
with open(json_path, "w") as f:
    json.dump(clean, f, indent=2, ensure_ascii=False)

# --- write CSV (for eyeballing) ---
csv_path = os.path.join(OUT_DIR, "blinkit_clean.csv")
cols = ["platform","category","subcategory","source_id","name","brand","pack_text","net_weight_g","manufacturer","platform_type","platform_form","product_id","price","mrp","in_stock","image_url","raw_ref","pincode"]
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in clean:
        w.writerow(r)

# --- summary ---
print("="*60)
print(f"GARUDA · Blinkit {TARGET} extractor")
print("="*60)
print(f"raw product-widgets seen : {raw_seen}")
print(f"clean products (deduped) : {len(clean)}")
in_stock = sum(1 for r in clean if r['in_stock'])
with_mrp = sum(1 for r in clean if r['mrp'] is not None)
print(f"in stock                 : {in_stock}   | out of stock: {len(clean)-in_stock}")
print(f"have MRP                 : {with_mrp}   | missing MRP : {len(clean)-with_mrp}")
print(f"\nwrote: {os.path.relpath(json_path, ROOT)}")
print(f"wrote: {os.path.relpath(csv_path, ROOT)}")
print("\n--- 8 sample rows ---")
for r in clean[:8]:
    mrp = f"mrp ₹{r['mrp']}" if r['mrp'] else "mrp —"
    stock = "in-stock" if r['in_stock'] else "OOS"
    print(f"  [{r['source_id']:>7}] {r['name'][:42]:<42} | ₹{r['price']:<4} | {mrp:<8} | {stock}")
