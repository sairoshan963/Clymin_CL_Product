#!/usr/bin/env python3
"""
Garuda master DB — BUILD step (no database needed).

Reads the mapped + normalized JSON across ALL subcategories, mints our own
LST listing ids, and writes 3 CSVs the loader bulk-imports into Postgres:
  data/products.csv      one row per real product (CLY)
  data/listings.csv      one row per app listing (LST)
  data/observations.csv  one row per listing per snapshot (price/stock/date)

Source of truth stays the JSON in garuda-intel/. LST ids persist in
garuda-intel/listing_catalog.json so re-runs are stable (same listing → same LST).
CLY ids are taken as-is from the matcher (master_id) — never re-minted here.

Run:  python3 build_master_db.py
"""
import json, os, csv, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
OUT = os.path.join(os.path.dirname(__file__), "data")
LST_CATALOG = os.path.join(INTEL, "listing_catalog.json")

# This snapshot (Bangalore 560001). No date field in the scrape → set here.
# When we add new dates/cities, this is the only knob that changes per load.
SNAPSHOT_DATE = os.environ.get("GARUDA_SNAPSHOT_DATE", "2026-06-29")

PLATFORM_CODE = {"blinkit": "BL", "instamart": "IN", "zepto": "ZE"}


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def load_listing_catalog():
    d = load(LST_CATALOG)
    if not d:
        d = {"next": {"BL": 1, "IN": 1, "ZE": 1}, "map": {}}
    return d


def mint_lst(cat, platform, source_id, pincode):
    """Stable LST id keyed on platform|source_id|pincode (date excluded on purpose)."""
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


def main():
    os.makedirs(OUT, exist_ok=True)
    cat = load_listing_catalog()

    products = {}       # cly_id -> row (dedupe across subcats, just in case)
    listings = []
    observations = []

    mapped_files = sorted(glob.glob(os.path.join(INTEL, "*", "*", "mapped.json")))
    n_sub = 0
    for mf in mapped_files:
        subdir = os.path.dirname(mf)
        subcategory = os.path.basename(subdir)
        category = os.path.basename(os.path.dirname(subdir))
        masters = load(mf) or []
        if not masters:
            continue
        n_sub += 1

        # enrichment: normalized record by (platform, source_id)
        norm = {}
        for r in (load(os.path.join(subdir, "normalized.json")) or []):
            norm[(r["platform"], str(r["source_id"]))] = r

        # certified (matched) set
        shown = set()
        for g in (load(os.path.join(subdir, "_shown_groups.json")) or []):
            for p, sid in g:
                shown.add((p, str(sid)))

        for m in masters:
            cly = m["master_id"]
            st = status_of(m, shown)

            # representative normalized record → flavour/sugar/add_in/form
            rep = None
            for p, e in m["matches"].items():
                rep = norm.get((p, str(e["source_id"])))
                if rep:
                    break

            if cly not in products:
                products[cly] = dict(
                    cly_id=cly,
                    display_name=m.get("display_name", ""),
                    brand=m.get("brand", ""),
                    variant=m.get("variant", ""),
                    flavour=(rep or {}).get("flavour", ""),
                    sugar=(rep or {}).get("sugar", ""),
                    add_in=(rep or {}).get("add_in", ""),
                    form=(rep or {}).get("form", ""),
                    qty_ml_or_g=m.get("qty_ml_or_g", ""),
                    pack_count=m.get("pack_count", ""),
                    category=category,
                    subcategory=subcategory,
                )

            # one listing (+ observation) per platform match, plus any extras
            entries = [(p, e) for p, e in m["matches"].items()]
            for ex in m.get("extras", []):
                if ex.get("platform") and ex.get("source_id"):
                    entries.append((ex["platform"], ex))

            for platform, e in entries:
                source_id = str(e["source_id"])
                rec = norm.get((platform, source_id), {})
                pincode = rec.get("pincode") or "560001"
                lst = mint_lst(cat, platform, source_id, pincode)
                if not lst:
                    continue
                listings.append(dict(
                    lst_id=lst, cly_id=cly, platform=platform, source_id=source_id,
                    pincode=pincode, image_url=rec.get("image_url", ""), status=st,
                ))
                observations.append(dict(
                    lst_id=lst, snapshot_date=SNAPSHOT_DATE,
                    price=e.get("price", ""), mrp=e.get("mrp", ""),
                    in_stock=e.get("in_stock", ""),
                ))

    # de-dup listings on lst_id (same listing can appear once; keep first)
    seen, uniq_listings = set(), []
    for r in listings:
        if r["lst_id"] in seen:
            continue
        seen.add(r["lst_id"])
        uniq_listings.append(r)
    # de-dup observations on (lst_id, date)
    seen_o, uniq_obs = set(), []
    for r in observations:
        k = (r["lst_id"], r["snapshot_date"])
        if k in seen_o:
            continue
        seen_o.add(k)
        uniq_obs.append(r)

    def write_csv(name, rows, fields):
        with open(os.path.join(OUT, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow({k: ("" if r.get(k) is None else r.get(k, "")) for k in fields})

    write_csv("products.csv", list(products.values()),
              ["cly_id", "display_name", "brand", "variant", "flavour", "sugar",
               "add_in", "form", "qty_ml_or_g", "pack_count", "category", "subcategory"])
    write_csv("listings.csv", uniq_listings,
              ["lst_id", "cly_id", "platform", "source_id", "pincode", "image_url", "status"])
    write_csv("observations.csv", uniq_obs,
              ["lst_id", "snapshot_date", "price", "mrp", "in_stock"])

    json.dump(cat, open(LST_CATALOG, "w"), indent=2)

    print(f"subcategories loaded : {n_sub}")
    print(f"products (CLY)       : {len(products)}")
    print(f"listings (LST)       : {len(uniq_listings)}")
    print(f"observations         : {len(uniq_obs)}  (snapshot {SNAPSHOT_DATE})")
    print(f"LST catalog          : {LST_CATALOG}")
    print(f"CSVs                 : {OUT}/")


if __name__ == "__main__":
    main()
