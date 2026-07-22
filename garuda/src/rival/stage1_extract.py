#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 1 — EXTRACT + CLEAN  (one row per LISTING)

The rival pipeline:
    STAGE 1  extract + clean   (raw listing facts, deterministic — no AI)     <-- THIS FILE
    STAGE 2  enrich            (type, flavour, form — AI + CLIP + web)
    STAGE 3  map               (mint cly_riv_id + find rivals — the ONE job)
    STAGE 4  gate + review

SETTLED DECISIONS this file encodes (Roshan, 2026-07-22):
  1. RIVAL WORKS ON LISTINGS, NOT the engine's products. The engine's cly_id is the ENGINE's id and
     it COLLIDES across different products (measured: Mountain Dew Black shares a cly_id with Blue
     Shock; one cly_id held Coca-Cola Zero + Cherry Zero + Cherry Float). Rival must not inherit that.
     So Stage 1 emits one row per raw LISTING and stays independent.
  2. THE LISTING KEY IS platform|source_id — already unique, stable, universal. We do NOT invent a
     new per-listing id (that would just rename an existing key and need a lookup table for no gain).
     riv_listing_id = platform|source_id.
  3. cly_riv_id (the rival PRODUCT grouping) is MINTED LATER, in Stage 3, because grouping same-brand
     listings into one product is the SAME work as finding rivals — you cannot know it before mapping.
     No product id here.
  4. THE ENGINE'S ONE JOB IS THE MAPPING. Price is CARRIED AS A FACT only — never analysed or
     filtered on, here or downstream in Stage 3.

WHAT IT READS (engine OUTPUT — never engine CODE):
    garuda-intel/<cat>/<sub>/normalized.json     per-listing attributes (brand, size, sugar, photo)
  (products_global.json is deliberately NOT used — that is the engine's product view.)

WHAT IT WRITES (rival's own tree, one file):
    garuda-rival-intel/<cat>/<sub>/rival_clean.csv    one clean row per listing

CLEANING done here:
    - IMAGE URLS: Instamart/Zepto store a BARE id, not a URL; prefix them to real CDN URLs so the
      photo loads (the broken-photo bug). Blinkit already stores full URLs.
    - price/size presence flagged (a listing with neither can never be a usable rival).
    - drop exact duplicate rows of the SAME listing (same platform|source_id) if the scrape repeated one.

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage1_extract.py
"""
import json, os, sys, csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP           # OUR config — zero engine imports

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")


def clean_image(platform, url):
    """Raw platform image reference -> a real, loadable URL. Blinkit = full URL already; Instamart =
    bare Cloudinary id; Zepto = bare path. Missing prefix = the broken-photo bug. Fixed at the source."""
    if not url:
        return ""
    if url.startswith("http"):
        return url
    if platform == "instamart":
        return f"https://media-assets.swiggy.com/swiggy/image/upload/{url}"
    if platform == "zepto":
        return f"https://cdn.zeptonow.com/production/{url}"
    return url


rows_in = json.load(open(RP.normalized(SUB)))
outdir = RP.rivals_dir(SUB)
snap = RP.SNAPSHOT_DATE

# riv_listing_id = the natural key (nothing invented). type/flavour/form are BLANK here — Stage 2 fills them.
# 8 engine fields carried even if unused NOW — cheap to keep, a full re-run to recover later
# (Roshan 2026-07-22): norm_name (Stage-3 grouping safety net), net_weight_g (size fallback),
# manufacturer (future company/rival signal), add_in (could refine the segment), qty_family +
# qty_unit (size sanity), brand_core (grouping aid).
# The 6 pure engine internals stay dropped (dedupe_key, raw_ref, prov_brand, prov_size, card_flags,
# single_product_brand) — they mean nothing outside the engine.
# COLUMN ORDER (Roshan 2026-07-22): the RIVAL-DECISION fields lead — they are what mapping runs on
# and what a reviewer scans first. Identity + brand, then the decision block (type/flavour/form/
# sugar/size/pack), then provenance, then price facts. Secondary carried fields (manufacturer,
# net_weight_g, qty_*) and the long image_url go LAST so they never split the important columns.
# Stage 1 has no type/flavour/form values yet (it only copies the engine's) — Stage 2 fills them,
# but the column POSITIONS are set here so both files line up.
COLS = ["riv_listing_id", "platform", "source_id", "name", "norm_name",
        "norm_brand", "brand_core", "company", "sub_brand",
        # --- the rival-decision block (most important, up front) ---
        "type", "flavour", "form", "sugar", "qty_ml_or_g", "pack_count", "is_multipack", "add_in",
        # --- provenance of the decision fields ---
        "type_source", "flavour_source", "form_source",
        # --- price facts ---
        "price", "mrp", "in_stock", "has_price", "has_size",
        # --- secondary / audit fields, kept at the end ---
        "manufacturer", "net_weight_g", "qty_family", "qty_unit", "image_url",
        "pincode", "city", "snapshot_date"]

rows, seen = [], set()
for r in rows_in:
    key = (r["platform"], str(r["source_id"]))
    if key in seen:                          # same physical listing scraped twice -> keep one
        continue
    seen.add(key)
    size = r.get("qty_ml_or_g")
    pack = r.get("pack_count") or 1
    price = r.get("price")
    rows.append({
        "riv_listing_id": f"{r['platform']}|{r['source_id']}",
        "platform": r["platform"], "source_id": r["source_id"], "name": r.get("name"),
        "norm_name": r.get("norm_name") or "",
        "norm_brand": r.get("norm_brand"), "brand_core": r.get("brand_core") or "",
        "company": r.get("company") or "", "sub_brand": r.get("sub_brand") or "",
        "manufacturer": r.get("manufacturer") or "",
        "qty_ml_or_g": size, "net_weight_g": r.get("net_weight_g") or "",
        "qty_family": r.get("qty_family") or "", "qty_unit": r.get("qty_unit") or "",
        "pack_count": pack, "is_multipack": pack > 1,
        "sugar": r.get("sugar") or "", "add_in": r.get("add_in") or "",
        "price": price if isinstance(price, (int, float)) else "",
        "mrp": r.get("mrp") if isinstance(r.get("mrp"), (int, float)) else "",
        "in_stock": r.get("in_stock"),
        "image_url": clean_image(r["platform"], r.get("image_url")),
        # COPY what the engine already has (collector, not deriver). type: engine has no such field yet.
        "type": r.get("type") or "", "type_source": "engine" if r.get("type") else "",
        "flavour": r.get("flavour") or "", "flavour_source": "engine" if r.get("flavour") else "",
        "form": r.get("form") or "", "form_source": "engine" if r.get("form") else "",
        "has_price": isinstance(price, (int, float)), "has_size": bool(size),
        "pincode": RP.PINCODE, "city": RP.CITY, "snapshot_date": snap,
    })

# hard guarantee: the listing key is unique
assert len({r["riv_listing_id"] for r in rows}) == len(rows), "duplicate riv_listing_id — key not unique"

outp = os.path.join(outdir, "rival_clean.csv")
with open(outp, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)

fixed = sum(1 for r in rows if "swiggy.com" in r["image_url"] or "zeptonow" in r["image_url"])
from collections import Counter
byapp = Counter(r["platform"] for r in rows)
print(f"RIVAL STAGE 1 · EXTRACT+CLEAN · {SUB}   (one row per LISTING)")
print(f"  listings (deduped by platform|source_id) : {len(rows)}   {dict(byapp)}")
print(f"  cleaned image URLs (bare -> CDN)         : {fixed}")
print(f"  no photo : {sum(1 for r in rows if not r['image_url'])}   "
      f"no price : {sum(1 for r in rows if not r['has_price'])}   "
      f"no size : {sum(1 for r in rows if not r['has_size'])}  (flagged, kept)")
_ft = sum(1 for r in rows if r["flavour"]); _fm = sum(1 for r in rows if r["form"]); _ty = sum(1 for r in rows if r["type"])
print(f"  COPIED from engine  ->  flavour {_ft}/{len(rows)} · form {_fm}/{len(rows)} · type {_ty}/{len(rows)}")
print(f"  (Stage 2 enriches + re-verifies these)")
print(f"  → {os.path.relpath(outp, RP.ROOT)}")
