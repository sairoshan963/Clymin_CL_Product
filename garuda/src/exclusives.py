#!/usr/bin/env python3
"""
Garuda · Single-Platform / Exclusives export.
71% of extracted products live on only ONE platform. They're not waste — they're
either a distribution WHITE-SPACE (brand truly exclusive to that platform) or a
RECALL-MISS (same product IS elsewhere, matching failed to connect it). Either way
they must land SOMEWHERE (Principle #39: no silent drops). This writes them to
single_platform.csv with a signal label, keeping verified.csv pure (x-platform only).

Run:  GARUDA_SUBCAT=<sub> python3 garuda/src/exclusives.py
Out:  garuda-intel/<sub>/single_platform.csv
"""
import json, os, csv
from collections import Counter
import subcategories as SC
import pstatus

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)
PLATS = ["blinkit", "instamart", "zepto"]

def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""

def link(p, sid):
    sid = str(sid)
    if p == "blinkit":   return f"https://blinkit.com/prn/x/prid/{sid}"
    if p == "instamart": return f"https://www.swiggy.com/instamart/item/{sid}"
    if p == "zepto":     return f"https://www.zeptonow.com/pn/x/pvid/{sid}"
    return ""

IMG = {}
for p in PLATS:
    try:
        rows = json.load(open(os.path.join(OUT, f"{p}_clean.json")))
    except FileNotFoundError:
        rows = []
    IMG[p] = {str(r["source_id"]): img_url(p, r.get("image_url")) for r in rows}

PIDX = pstatus.platform_index(OUT)
masters = json.load(open(os.path.join(OUT, "mapped.json")))
singles = [m for m in masters if m["n_platforms"] == 1]

rows = []
for m in singles:
    p = m["platforms"][0]
    e = m["matches"][p]
    brand = (m.get("brand") or "").strip().lower()
    elsewhere = [q for q in PLATS if q != p and brand and brand in PIDX.get(q, {}).get("brands", set())]
    if elsewhere:
        signal = f"only on {p} · brand also on {'/'.join(elsewhere)} (recall-miss or SKU-exclusive?)"
    else:
        signal = f"only on {p} · brand exclusive to {p} (white-space)"
    price = e.get("price")
    stock = "in-stock" if e.get("in_stock", True) else "OOS"
    rows.append([m["master_id"], m["display_name"], m["brand"], f"{m['qty_ml_or_g']}ml x{m['pack_count']}",
                 p, f"₹{price}" if price is not None else "—", stock, signal,
                 IMG[p].get(str(e["source_id"]), ""), link(p, e["source_id"])])
rows.sort(key=lambda r: (r[4], r[2] or ""))    # group by platform, then brand

with open(os.path.join(OUT, "single_platform.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["master_id", "product", "brand", "size", "platform", "price", "stock", "signal", "image", "link"])
    w.writerows(rows)

byp = Counter(r[4] for r in rows)
whitespace = sum(1 for r in rows if "white-space" in r[7])
print(f"{TARGET:22} : {len(rows):4} single-platform | by platform {dict(byp)} | brand-exclusive(white-space) {whitespace}")
