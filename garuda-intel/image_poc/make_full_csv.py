#!/usr/bin/env python3
"""FULL verification CSV — one row per product/card with EVERY field, per-app columns.
For deep cross-checking before review (open in Excel: filter by category, count, verify live).
Source of truth = master DB + certified pairs.  → garuda-intel/FULL_VERIFY.csv"""
import csv, json, collections, psycopg

conn = psycopg.connect("postgresql://garuda:garuda@localhost:5435/garuda")
CITY = "Bangalore"; PIN = "560001"; SNAP = "2026-06-29"
PLATS = ["blinkit", "instamart", "zepto"]

def fmt_qty(qty, unit, pcount):
    if not qty: return ""
    q = int(qty) if float(qty) == int(qty) else qty
    s = f"{q} {unit}".strip()
    return s + (f" x{pcount}" if pcount and int(pcount) > 1 else "")

# ---- every listing with full detail, grouped by product ----
rows = conn.execute("""
  SELECT p.cly_id, l.status, c.category, c.subcategory, p.display_name,
         pl.platform, l.source_id, l.listing_name,
         n.pack_text, n.qty_ml_or_g, n.qty_unit, n.pack_count, n.is_multipack,
         o.price, o.mrp
  FROM listings l
  JOIN platforms  pl ON pl.platform_id=l.platform_id
  JOIN products   p  ON p.cly_id=l.cly_id
  JOIN categories c  ON c.category_id=p.category_id
  LEFT JOIN normalized   n ON n.lst_id=l.lst_id
  LEFT JOIN observations o ON o.lst_id=l.lst_id""").fetchall()

prod = collections.OrderedDict()
detail = {}   # (platform, source_id) -> dict for recovered lookup
for (cly, status, cat, sub, mname, plat, sid, lname, pack, qty, unit, pc, mp, price, mrp) in rows:
    d = prod.setdefault(cly, dict(status=status, cat=cat, sub=sub, mname=mname or "", apps={}))
    d["apps"][plat] = dict(name=lname or "", pack=pack or "", size=fmt_qty(qty, unit, pc),
                           mp=("yes" if str(mp).lower() in ("true", "t", "1") else ""),
                           price=price if price is not None else "", mrp=mrp if mrp is not None else "")
    detail[(plat, str(sid))] = dict(cat=cat, sub=sub, mname=mname or "", name=lname or "",
                                    pack=pack or "", size=fmt_qty(qty, unit, pc),
                                    price=price if price is not None else "", mrp=mrp if mrp is not None else "")

COLS = ["pincode", "city", "snapshot_date", "category", "subcategory", "type", "n_apps",
        "master_cly_name", "image_sim"]
for p in PLATS:
    COLS += [f"{p}_name", f"{p}_pack", f"{p}_size", f"{p}_multipack", f"{p}_price", f"{p}_mrp"]

def base(cat, sub, typ, napps, master, sim=""):
    r = dict.fromkeys(COLS, "")
    r.update(pincode=PIN, city=CITY, snapshot_date=SNAP, category=cat, subcategory=sub,
             type=typ, n_apps=napps, master_cly_name=master, image_sim=sim)
    return r

out_rows = []
# ---- matched / single / unsure / held (one row per product) ----
cnt = collections.Counter()
for cly, d in prod.items():
    typ = d["status"]; cnt[typ] += 1
    r = base(d["cat"], d["sub"], typ, len(d["apps"]), d["mname"])
    for p, a in d["apps"].items():
        r[f"{p}_name"] = a["name"]; r[f"{p}_pack"] = a["pack"]; r[f"{p}_size"] = a["size"]
        r[f"{p}_multipack"] = a["mp"]; r[f"{p}_price"] = a["price"]; r[f"{p}_mrp"] = a["mrp"]
    out_rows.append(r)

# ---- image-recovered PRODUCTS (union-find + split-verified; one row per product, 2- or 3-app) ----
RF = json.load(open("scratchpad/recovered_final.json"))
for prod in RF:
    members = prod["members"]; na = prod["n_apps"]
    m0 = members[0]; sid0 = m0["key"].split("_", 1)[1]
    d0 = detail.get((m0["platform"], sid0), {})
    cat = d0.get("cat", ""); sub = d0.get("sub", "")
    r = base(cat, sub, "recovered", na, d0.get("mname", ""))
    for m in members:                       # fill each app column (last write per app wins if intra-app dupe)
        sid = m["key"].split("_", 1)[1]; dd = detail.get((m["platform"], sid), {}); p = m["platform"]
        r[f"{p}_name"] = dd.get("name", ""); r[f"{p}_pack"] = dd.get("pack", "")
        r[f"{p}_size"] = dd.get("size", ""); r[f"{p}_price"] = dd.get("price", ""); r[f"{p}_mrp"] = dd.get("mrp", "")
    out_rows.append(r); cnt["recovered"] += 1

out = "garuda-intel/FULL_VERIFY.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(out_rows)
print(f"wrote {out} · {len(out_rows)} rows")
for t, n in sorted(cnt.items(), key=lambda x: -x[1]): print(f"   {t:10} {n}")
