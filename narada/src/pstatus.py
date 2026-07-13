#!/usr/bin/env python3
"""
Narada · Platform-Status resolver.
An empty cell tells a buyer NOTHING. This turns every missing platform into a
LABELED reason — the way real competitive-intelligence tools do it. Uses only
data we already have (no fabricated prices, precision-first):

  matched + in stock   -> price (int)
  matched + OOS        -> "OOS (₹X)"
  platform has 0 items -> "not carried"            (subcategory absent on platform)
  brand absent here    -> "not found · brand absent"   (whole-brand white-space)
  brand here, SKU not  -> "not found · SKU gap"        (size/variant gap / OOS / scrape)

The brand-present check separates a distribution WHITE-SPACE (brand missing
entirely) from a SKU gap (brand sold, this pack/variant not) — a real insight.
Fully splitting "not listed" vs "not scraped" needs Akash's coverage manifest.
"""
import json, os

PLATFORMS = ("blinkit", "instamart", "zepto")

def platform_index(out_dir):
    """Per-platform: how many products, and which (normalized) brands appear."""
    try:
        items = json.load(open(os.path.join(out_dir, "normalized.json")))
    except FileNotFoundError:
        items = []
    idx = {p: {"count": 0, "brands": set()} for p in PLATFORMS}
    for it in items:
        p = it.get("platform")
        if p not in idx:
            continue
        idx[p]["count"] += 1
        b = it.get("norm_brand")
        if b:
            idx[p]["brands"].add(b)
    return idx

def cell(platform, master, idx):
    """Return the display value for master × platform (price int OR status str)."""
    e = master["matches"].get(platform)
    if e:
        price = e.get("price")
        if e.get("in_stock", True) is False:
            return f"OOS (₹{price})"
        return price
    info = idx.get(platform, {"count": 0, "brands": set()})
    if info["count"] == 0:
        return "not carried"
    brand = (master.get("brand") or "").strip().lower()
    if brand and brand not in info["brands"]:
        return "not found · brand absent"
    return "not found · SKU gap"
