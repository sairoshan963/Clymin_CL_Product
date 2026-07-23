#!/usr/bin/env python3
"""
Garuda · Zepto Extractor (Prototype 3)
Reads Akash's raw Zepto soft-drinks HTML (READ-ONLY). Zepto uses Next.js RSC
streaming: product JSON is embedded (escaped) in the page. NO BeautifulSoup —
we unescape and brace-match the product item objects. Prices are in PAISE (÷100).
"""
import re, json, os, csv

import subcategories as SC
ROOT = SC.ROOT
TARGET, C = SC.cfg()
RAW_FILE = C["zepto_file"]
OUT_DIR = SC.out_dir(TARGET)
PINCODE = SC.PINCODE
CATEGORY = C["category"]

import sys
_COLS_HDR = "platform,category,subcategory,source_id,name,brand,pack_text,platform_type,platform_form,product_id,price,mrp,in_stock,image_url,raw_ref,pincode\n"
RAW_FILES = [f for f in (RAW_FILE if isinstance(RAW_FILE, list) else [RAW_FILE]) if f and os.path.exists(f)]
if not RAW_FILES:   # Zepto doesn't carry this subcategory
    json.dump([], open(os.path.join(OUT_DIR, "zepto_clean.json"), "w"))
    open(os.path.join(OUT_DIR, "zepto_clean.csv"), "w").write(_COLS_HDR)
    print(f"GARUDA · Zepto {TARGET}: not carried on this platform → 0 products")
    sys.exit(0)

def enclosing_object(s, pos):
    """Return the {...} object that encloses position `pos` (brace-matched)."""
    depth = 0; i = pos; start = None
    while i >= 0:
        c = s[i]
        if c == '}': depth += 1
        elif c == '{':
            if depth == 0: start = i; break
            depth -= 1
        i -= 1
    if start is None: return None
    depth = 0; j = start
    while j < len(s):
        c = s[j]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return s[start:j+1]
        j += 1
    return None

def paise_to_rupee(v):
    try: return round(int(v) / 100) if v not in (None, "") else None
    except Exception: return None

def first_image(pv):
    imgs = pv.get("images") or []
    if not imgs: return None
    f = imgs[0]
    if isinstance(f, dict): return f.get("path") or f.get("id")
    return str(f)

# --- NEW (2026-07-23): the 3 signals the platform HANDS us instead of guessing ---
_FORMWORD = re.compile(r"\b(pouch|tetra ?pak|tetra|carton|bottle|can|jar|tin|box|packet|sachet|cup|tub|bar|blister)\b", re.I)

def zep_form(prod, pv):
    """Packaging word Zepto states (only ~10%, inside the name/pack text); blank -> vision fills downstream."""
    for src in ((prod.get("name") or ""), (pv.get("formattedPacksize") or "")):
        m = _FORMWORD.search(src)
        if m:
            w = m.group(1).lower().replace(" ", "")
            return "tetra" if w in ("tetra", "tetrapak") else w
    return ""

raw = "\n".join(open(f, encoding="utf-8", errors="ignore").read() for f in RAW_FILES)
txt = raw.replace('\\"', '"')

records = {}
raw_seen = 0
for m in re.finditer(r'"baseProductId"', txt):
    obj = enclosing_object(txt, m.start())
    if not obj: continue
    try:
        d = json.loads(obj)
    except Exception:
        continue
    if "discountedSellingPrice" not in d and "sellingPrice" not in d:
        continue
    raw_seen += 1
    prod = d.get("product") or {}
    pv = d.get("productVariant") or {}
    sid = str(d.get("id") or d.get("objectId") or d.get("baseProductId"))
    selling = paise_to_rupee(d.get("discountedSellingPrice") or d.get("sellingPrice"))
    if selling is None:
        continue
    rec = {
        "platform": "zepto",
        "category": CATEGORY,
        "subcategory": TARGET,
        "source_id": sid,
        "name": prod.get("name"),
        "brand": prod.get("brand") or None,
        "pack_text": pv.get("formattedPacksize") or None,
        "price": selling,
        "mrp": paise_to_rupee(d.get("mrp") or pv.get("mrp")),
        "in_stock": bool((d.get("availableQuantity") or 0) > 0) and not d.get("outOfStock", False),
        "image_url": first_image(pv),
        "net_weight_g": pv.get("weightInGms"),      # net weight (matters for solids)
        "manufacturer": prod.get("manufacturerName"),  # who really makes it (brand-alias help)
        # --- 3 signals extracted from the platform (2026-07-23) — read, don't guess ---
        "platform_type": ((prod.get("l3CategoryDetails") or {}).get("name") or "").strip(),  # platform's type (~89%)
        "platform_form": zep_form(prod, pv),                     # packaging word if stated (~10%)
        "product_id": str(d.get("baseProductId") or sid),        # master product id (100%)
        "raw_ref": f"{TARGET}#{sid}",
        "pincode": PINCODE,
    }
    records.setdefault(sid, rec)

clean = list(records.values())

json_path = os.path.join(OUT_DIR, "zepto_clean.json")
json.dump(clean, open(json_path, "w"), indent=2, ensure_ascii=False)

csv_path = os.path.join(OUT_DIR, "zepto_clean.csv")
cols = ["platform","category","subcategory","source_id","name","brand","pack_text","net_weight_g","manufacturer","platform_type","platform_form","product_id","price","mrp","in_stock","image_url","raw_ref","pincode"]
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in clean: w.writerow(r)

print("="*60)
print(f"GARUDA · Zepto {TARGET} extractor")
print("="*60)
print(f"raw product items seen   : {raw_seen}")
print(f"clean products (deduped) : {len(clean)}")
ins = sum(1 for r in clean if r['in_stock'])
wm = sum(1 for r in clean if r['mrp'] is not None)
wb = sum(1 for r in clean if r['brand'])
print(f"in stock                 : {ins}   | out of stock: {len(clean)-ins}")
print(f"have MRP                 : {wm}   | missing MRP : {len(clean)-wm}")
print(f"have brand               : {wb}   | missing brand: {len(clean)-wb}")
print(f"\nwrote: {os.path.relpath(json_path, ROOT)}")
print(f"wrote: {os.path.relpath(csv_path, ROOT)}")
print("\n--- 8 sample rows ---")
for r in clean[:8]:
    mrp = f"mrp ₹{r['mrp']}" if r['mrp'] else "mrp —"
    stock = "in-stock" if r['in_stock'] else "OOS"
    brand = (r['brand'] or "-")[:12]
    print(f"  {(r['name'] or '')[:40]:<40} | {brand:<12} | {(r['pack_text'] or '')[:14]:<14} | ₹{r['price']:<4} | {mrp:<8} | {stock}")
