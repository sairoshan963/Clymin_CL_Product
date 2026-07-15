#!/usr/bin/env python3
"""
Garuda master DB — BUILD step (no database needed) — DIMENSIONAL model.

Reads mapped + normalized JSON across ALL subcategories, mints LST listing ids,
attaches each product's SEGMENT (rival type, reconstructed from the use-case
grouping), and writes 8 CSVs the loader COPYs into Postgres:

  dimensions : categories.csv brands.csv segments.csv platforms.csv snapshots.csv
  core       : products.csv listings.csv observations.csv   (with integer FK ids)

Source of truth stays the JSON in garuda-intel/. LST ids persist in
garuda-intel/listing_catalog.json; CLY ids come from the matcher as-is.

Run:  python3 build_master_db.py
"""
import json, os, csv, glob, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
OUT = os.path.join(os.path.dirname(__file__), "data")
LST_CATALOG = os.path.join(INTEL, "listing_catalog.json")
sys.path.insert(0, os.path.join(ROOT, "garuda", "src"))

SNAPSHOT_DATE = os.environ.get("GARUDA_SNAPSHOT_DATE", "2026-06-29")
CITY = "Bangalore"
PLATFORM_CODE = {"blinkit": "BL", "instamart": "IN", "zepto": "ZE"}
CATEGORIES = ["cold-drinks-juices", "biscuits", "chips-namkeen", "chocolates", "tea-coffee"]


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def sugar_bucket(sugar, name=""):
    s = (sugar or "").lower()
    b = "sugar-free" if s in ("zero", "diet", "light") else "regular"
    n = (name or "").lower()
    if any(k in n for k in ("no added sugar", "no sugar", "unsweetened", "without sugar",
                            "sugar free", "sugar-free", "zero sugar")):
        b = "sugar-free"
    return b


def build_segment_lookup():
    """Reconstruct segment type from uc_common's grouping joined to the verified
    _segments_*.json files. Returns lookups at 3 granularities (exact → looser) so
    out-of-stock products (absent from the in-stock-only grouping) can still inherit a
    segment from the same brand+flavour. Each level picks the most common type on a tie."""
    import uc_common as U
    from collections import Counter, defaultdict
    exact, mid, loose = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for cat in CATEGORIES:
        catdir = os.path.join(INTEL, cat)
        seg = {}
        for f in glob.glob(os.path.join(catdir, "_segments_*.json")):
            for e in (load(f) or []):
                seg[e["id"]] = e.get("type")
        try:
            res = U.load_all(cat)
        except Exception as e:
            print(f"  [segment] skipped {cat}: {e}")
            continue
        for p in res["products"]:
            stype = seg.get(p["cly_id"])
            if not stype or stype == "exclude":
                continue
            b = (p["brand"] or "").lower()
            exact[(p["subcategory"], b, p["flavour"], p["sugar"], p["pack_size"], p["pack_count"])][stype] += 1
            mid[(p["subcategory"], b, p["flavour"], p["sugar"])][stype] += 1
            loose[(p["subcategory"], b, p["flavour"])][stype] += 1
    top = lambda d: {k: c.most_common(1)[0][0] for k, c in d.items()}
    return top(exact), top(mid), top(loose)


def build_veda_csvs(w):
    """Mirror the veda dictionary (garuda-veda/*.json) into reference CSVs. Files stay the source."""
    VD = os.path.join(ROOT, "garuda-veda")
    vc = load(os.path.join(VD, "data", "variant-config.json")) or {}
    w("veda_flavours.csv", [{"flavour": f} for f in vc.get("flavours", [])], ["flavour"])
    w("veda_forms.csv", [{"form": ("glass" if f == "glass bottle" else f)} for f in vc.get("forms", [])], ["form"])
    ax = (load(os.path.join(VD, "data", "formulation-axis.json")) or {}).get("axes", {})
    w("veda_add_ins.csv",
      [{"token": t, "axis": axis} for axis, toks in ax.items() for t in toks], ["token", "axis"])
    w("veda_flavour_synonyms.csv",
      [{"synonym": s, "flavour": f} for s, f in (vc.get("flavour_synonyms") or {}).items()],
      ["synonym", "flavour"])
    sugar = ([("zero", t) for t in vc.get("zerosugar_tokens", []) + vc.get("zerosugar_phrases", [])]
             + [("diet", t) for t in vc.get("diet_tokens", [])]
             + [("light", t) for t in vc.get("light_tokens", [])])
    w("veda_sugar_tokens.csv", [{"token": t, "sugar_class": c} for c, t in sugar], ["token", "sugar_class"])
    aliases = load(os.path.join(VD, "data", "brand-aliases.json")) or {}
    w("veda_brand_aliases.csv",
      [{"alias": a, "canonical_brand": b} for a, b in aliases.items() if not a.startswith("_")],
      ["alias", "canonical_brand"])
    fam = (load(os.path.join(VD, "segment_families.json")) or {}).get("families", {})
    w("veda_segment_families.csv",
      [{"segment_type": s, "family": f} for s, f in fam.items()], ["segment_type", "family"])
    cats = (load(os.path.join(VD, "usecase-config.json")) or {}).get("categories", {})
    w("veda_category_config.csv",
      [{"category": c, "benchmark_unit": v.get("benchmark_unit"), "unit_mult": v.get("unit_mult")}
       for c, v in cats.items()], ["category", "benchmark_unit", "unit_mult"])
    print(f"veda: {len(vc.get('flavours',[]))} flavours · {len(aliases)-1} brand aliases · {len(fam)} segment families")


def load_listing_catalog():
    return load(LST_CATALOG) or {"next": {"BL": 1, "IN": 1, "ZE": 1}, "map": {}}


def mint_lst(cat, platform, source_id, pincode):
    code = PLATFORM_CODE.get(platform)
    if not code:
        return None
    key = f"{platform}|{source_id}|{pincode}"
    if key in cat["map"]:
        return cat["map"][key]
    n = cat["next"][code]
    lst = f"LST-{code}-{n:06d}"
    cat["map"][key] = lst
    cat["next"][code] = n + 1
    return lst


def status_of(master, shown):
    items = [(p, str(e["source_id"])) for p, e in master["matches"].items()]
    if master.get("n_platforms", 0) == 1:
        return "single"
    if all(it in shown for it in items):
        return "matched"
    if "prices disagree" in (master.get("flag_reason") or ""):
        return "unsure"
    return "held"


class Dim:
    """assigns a stable integer id to each distinct key, in insertion order."""
    def __init__(self):
        self.ids, self.rows = {}, []
    def get(self, key, row):
        if key not in self.ids:
            self.ids[key] = len(self.ids) + 1
            self.rows.append({"id": self.ids[key], **row})
        return self.ids[key]


def main():
    os.makedirs(OUT, exist_ok=True)
    lstcat = load_listing_catalog()
    print("reconstructing segments from the use-case grouping ...")
    seg_exact, seg_mid, seg_loose = build_segment_lookup()
    print(f"  segment lookup keys: {len(seg_exact)} exact / {len(seg_mid)} mid / {len(seg_loose)} loose")

    d_cat, d_brand, d_seg, d_plat, d_snap = Dim(), Dim(), Dim(), Dim(), Dim()
    for p, code in PLATFORM_CODE.items():           # seed platforms deterministically
        d_plat.get(p, {"platform": p, "code": code})

    products, listings, observations = {}, [], []
    seg_hit = seg_miss = 0

    for mf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "mapped.json"))):
        subdir = os.path.dirname(mf)
        subcategory = os.path.basename(subdir)
        category = os.path.basename(os.path.dirname(subdir))
        masters = load(mf) or []
        if not masters:
            continue
        norm = {(r["platform"], str(r["source_id"])): r
                for r in (load(os.path.join(subdir, "normalized.json")) or [])}
        shown = set()
        for g in (load(os.path.join(subdir, "_shown_groups.json")) or []):
            for p, sid in g:
                shown.add((p, str(sid)))

        cat_id = d_cat.get((category, subcategory),
                           {"category": category, "subcategory": subcategory})

        for m in masters:
            cly = m["master_id"]
            st = status_of(m, shown)
            rep = None
            for p, e in m["matches"].items():
                rep = norm.get((p, str(e["source_id"])))
                if rep:
                    break
            rep = rep or {}

            if cly not in products:
                brand = m.get("brand", "") or ""
                flavour = rep.get("flavour") or "regular"
                sbucket = sugar_bucket(rep.get("sugar"), m.get("display_name"))
                pack_size = (m.get("qty_ml_or_g") or 0) * (m.get("pack_count") or 1)
                bl = brand.lower(); pc = m.get("pack_count") or 1
                stype = (seg_exact.get((subcategory, bl, flavour, sbucket, pack_size, pc))
                         or seg_mid.get((subcategory, bl, flavour, sbucket))
                         or seg_loose.get((subcategory, bl, flavour)))
                if stype and stype != "exclude":
                    seg_id = d_seg.get(stype, {"segment_type": stype}); seg_hit += 1
                else:
                    seg_id = ""; seg_miss += 1
                products[cly] = dict(
                    cly_id=cly, display_name=m.get("display_name", ""),
                    category_id=cat_id, brand_id=d_brand.get(brand or "(unknown)", {"brand": brand or "(unknown)"}),
                    segment_id=seg_id, variant=m.get("variant", ""),
                    flavour=rep.get("flavour", ""), sugar=rep.get("sugar", ""),
                    add_in=rep.get("add_in", ""), form=rep.get("form", ""),
                    qty_ml_or_g=m.get("qty_ml_or_g", ""), pack_count=m.get("pack_count", ""),
                    confidence=m.get("confidence", ""), review_status=m.get("review_status", ""),
                    flag_reason=m.get("flag_reason", ""),
                )

            entries = [(p, e) for p, e in m["matches"].items()]
            for ex in m.get("extras", []):
                if ex.get("platform") and ex.get("source_id"):
                    entries.append((ex["platform"], ex))
            for platform, e in entries:
                if platform not in PLATFORM_CODE:
                    continue
                sid = str(e["source_id"])
                rec = norm.get((platform, sid), {})
                pincode = rec.get("pincode") or "560001"
                lst = mint_lst(lstcat, platform, sid, pincode)
                snap_id = d_snap.get((SNAPSHOT_DATE, pincode),
                                     {"snapshot_date": SNAPSHOT_DATE, "pincode": pincode, "city": CITY})
                listings.append(dict(lst_id=lst, cly_id=cly, platform_id=d_plat.ids[platform],
                                     source_id=sid, pincode=pincode,
                                     image_url=rec.get("image_url", ""), status=st))
                observations.append(dict(lst_id=lst, snapshot_id=snap_id,
                                         price=e.get("price", ""), mrp=e.get("mrp", ""),
                                         in_stock=e.get("in_stock", "")))

    # de-dup listings/observations on their natural keys
    seen, ul = set(), []
    for r in listings:
        if r["lst_id"] in seen:
            continue
        seen.add(r["lst_id"]); ul.append(r)
    seen_o, uo = set(), []
    for r in observations:
        k = (r["lst_id"], r["snapshot_id"])
        if k in seen_o:
            continue
        seen_o.add(k); uo.append(r)

    # prune phantom products: a product whose only listing was a cross-shelf duplicate
    # (kept under another identical product) ends up with no surviving listing → drop it.
    kept_cly = {r["cly_id"] for r in ul}
    phantoms = [c for c in products if c not in kept_cly]
    for c in phantoms:
        del products[c]

    def w(name, rows, fields):
        with open(os.path.join(OUT, name), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=fields); wr.writeheader()
            for r in rows:
                wr.writerow({k: ("" if r.get(k) is None else r.get(k, "")) for k in fields})

    w("categories.csv", d_cat.rows, ["id", "category", "subcategory"])
    w("brands.csv", d_brand.rows, ["id", "brand"])
    w("segments.csv", d_seg.rows, ["id", "segment_type"])
    w("platforms.csv", d_plat.rows, ["id", "platform", "code"])
    w("snapshots.csv", d_snap.rows, ["id", "snapshot_date", "pincode", "city"])
    w("products.csv", list(products.values()),
      ["cly_id", "display_name", "category_id", "brand_id", "segment_id", "variant",
       "flavour", "sugar", "add_in", "form", "qty_ml_or_g", "pack_count",
       "confidence", "review_status", "flag_reason"])
    w("listings.csv", ul, ["lst_id", "cly_id", "platform_id", "source_id", "pincode", "image_url", "status"])
    w("observations.csv", uo, ["lst_id", "snapshot_id", "price", "mrp", "in_stock"])

    # ---- Stage 1 (clean) + Stage 2 (normalized): every listing, lst_id resolved from the catalog ----
    def lst_for(r):
        return lstcat["map"].get(f"{r['platform']}|{r['source_id']}|{r.get('pincode') or '560001'}", "")

    clean_rows, norm_rows = [], []
    for cf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "*_clean.json"))):
        for r in (load(cf) or []):
            clean_rows.append(dict(lst_id=lst_for(r), **{k: r.get(k) for k in
                ["platform", "source_id", "category", "subcategory", "name", "brand", "pack_text",
                 "price", "mrp", "in_stock", "image_url", "manufacturer", "net_weight_g", "pincode", "raw_ref"]}))
    NORM_FIELDS = ["platform", "source_id", "subcategory", "name", "norm_name", "brand", "norm_brand",
                   "pack_text", "qty_ml_or_g", "qty_unit", "pack_count", "is_multipack", "flavour",
                   "add_in", "sugar", "form", "net_weight_g", "manufacturer", "price", "mrp",
                   "in_stock", "card_confidence"]
    for nf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "normalized.json"))):
        for r in (load(nf) or []):
            norm_rows.append(dict(lst_id=lst_for(r), **{k: r.get(k) for k in NORM_FIELDS}))

    w("clean.csv", clean_rows,
      ["lst_id", "platform", "source_id", "category", "subcategory", "name", "brand", "pack_text",
       "price", "mrp", "in_stock", "image_url", "manufacturer", "net_weight_g", "pincode", "raw_ref"])
    w("normalized.csv", norm_rows, ["lst_id"] + NORM_FIELDS)
    print(f"clean rows : {len(clean_rows)}   normalized rows : {len(norm_rows)}")

    build_veda_csvs(w)   # mirror the veda dictionary into reference CSVs

    json.dump(lstcat, open(LST_CATALOG, "w"), indent=2)

    print(f"\ncategories : {len(d_cat.rows)}   brands : {len(d_brand.rows)}   "
          f"segments : {len(d_seg.rows)}   platforms : {len(d_plat.rows)}   snapshots : {len(d_snap.rows)}")
    print(f"products   : {len(products)}   (pruned {len(phantoms)} phantom/dup products; segment set on {seg_hit}, none on {seg_miss})")
    print(f"listings   : {len(ul)}")
    print(f"observations: {len(uo)}  (snapshot {SNAPSHOT_DATE})")


if __name__ == "__main__":
    main()
