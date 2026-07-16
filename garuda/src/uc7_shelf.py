#!/usr/bin/env python3
"""
USE CASE UC7 · Share-of-Shelf.
Yash: "Count your live products per platform vs the whole category — how much shelf you own."
Data: Brand, SKU count, platform, category total. Buyer: E-commerce / Key-accounts.
Brand-level (not product-level, so no cly_id). Share% per platform + overall, per subcategory.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc7_shelf.py
"""
import json, os, csv
from collections import defaultdict
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
PINCODE = SC.PINCODE; CITY = "Bangalore"
SNAPSHOT_DATE = SC.SNAPSHOT.split("@")[-1] if "@" in SC.SNAPSHOT else SC.SNAPSHOT
_UCFG = json.load(open(os.path.join(SC.ROOT, "garuda-veda", "usecase-config.json")))["categories"]
if CATEGORY not in _UCFG:
    raise SystemExit(f"[usecase-config] '{CATEGORY}' not configured — read Yash's sheet + add it first.")

PLATS = ("blinkit", "instamart", "zepto")
CATDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY)
# AI brand-normalization (prep -> AI agent -> apply). Apps spell one brand many ways
# ("Coca-Cola"/"Coca Cola"/"Coke Zero"); this map (built by the brand-judge agent) collapses
# them to ONE canonical consumer brand so share-of-shelf counts a brand ONCE across apps.
_af = os.path.join(CATDIR, "_brand_aliases.json")
if not os.path.exists(_af):                                    # WARN (not crash) — consistent with uc1/uc10 (audit P1#10)
    print(f"⚠️  [UC7] no _brand_aliases.json — brands NOT normalized, share-of-shelf may split a brand. Run uc7_brand_prep + brand-normalize agent.")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}

def canon(raw):
    key = (raw or "").strip().lower()
    if not key or key == "(unknown)": key = "(unbranded/unknown)"
    return ALIAS.get(key, (raw or "").strip() or "(unbranded/unknown)")

# Cloned-catalog detection: some platforms' whole catalog was copied into every subcategory folder
# (Instamart chips/biscuits). We dedupe (count once) below, but that means the cloned app's PER-SUBCATEGORY
# split isn't real — flag it so nobody over-reads it. Fix is upstream (Akash scrape).
import uc_guards
_cloned_apps = sorted({w.split("/")[1].split(":")[0] for w in uc_guards.audit_duplicate_platform_catalog(CATEGORY)})
_clone_note = (f"; ⚠ {'/'.join(_cloned_apps)} catalog cloned across subcategories in this scrape → that app's "
               f"per-subcategory share is NOT attributable (counted once, first-subcategory) — read it category-level only"
               if _cloned_apps else "")

rows = []
seen_src = set()   # (platform, source_id) already counted — guards the cloned-catalog bug where a platform's
                   # whole catalog was copied into every subcategory folder (Instamart chips/biscuits). First
                   # subcategory wins; later clones skipped → no double-count. Matches uc_common.load_all's guard.
for sub in SUBS:
    D = SC.out_dir(sub)
    # WORKER: count listings per (platform, CANONICAL brand); total per platform
    cnt = defaultdict(lambda: defaultdict(int)); ptot = defaultdict(int)
    for p in PLATS:
        f = os.path.join(D, f"{p}_clean.json")
        if not os.path.exists(f): continue
        for r in json.load(open(f)):
            sid = (p, str(r.get("source_id")))
            if sid in seen_src: continue          # cloned-catalog dup → count once
            seen_src.add(sid)
            b = canon(r.get("brand"))
            cnt[p][b] += 1; ptot[p] += 1
    grand = sum(ptot.values())
    if grand == 0: continue
    brands = set().union(*[set(cnt[p]) for p in PLATS if cnt[p]]) if any(cnt[p] for p in PLATS) else set()
    for b in brands:
        tot = sum(cnt[p][b] for p in PLATS)
        rows.append({
            "pincode": PINCODE, "city": CITY, "snapshot_date": SNAPSHOT_DATE,
            "subcategory": sub, "brand": b,
            "blinkit_skus": cnt["blinkit"][b], "instamart_skus": cnt["instamart"][b], "zepto_skus": cnt["zepto"][b],
            "total_skus": tot,
            # DENOMINATOR — total SKUs in this subcategory on each app, so every share % is verifiable (8 of 44 = 18.2%)
            "blinkit_cat_skus": ptot["blinkit"], "instamart_cat_skus": ptot["instamart"], "zepto_cat_skus": ptot["zepto"],
            "total_cat_skus": grand,
            "blinkit_share_pct": round(cnt["blinkit"][b]/ptot["blinkit"]*100,1) if ptot["blinkit"] else 0,
            "instamart_share_pct": round(cnt["instamart"][b]/ptot["instamart"]*100,1) if ptot["instamart"] else 0,
            "zepto_share_pct": round(cnt["zepto"][b]/ptot["zepto"]*100,1) if ptot["zepto"] else 0,
            "total_share_pct": round(tot/grand*100,1),
            # honesty guard (rule, not AI): share = % of SCRAPED listings by COUNT (not sales), and a brand present
            # on only one app is sensitive to scrape depth. State both so nobody over-reads the share.
            "data_caveat": ("count-based share (SKU count, not sales)"
                            + ("; based on 1 app only — sensitive to scrape depth"
                               if sum(1 for p in PLATS if cnt[p][b]) == 1 else "")
                            + _clone_note),
        })

rows.sort(key=lambda r: (r["subcategory"], -r["total_share_pct"]))
os.makedirs(CATDIR, exist_ok=True)
COLS = ["pincode","city","snapshot_date","subcategory","brand","blinkit_skus","instamart_skus","zepto_skus","total_skus",
        "blinkit_cat_skus","instamart_cat_skus","zepto_cat_skus","total_cat_skus",
        "blinkit_share_pct","instamart_share_pct","zepto_share_pct","total_share_pct","data_caveat"]
with open(os.path.join(CATDIR, "UC7_SHARE_OF_SHELF.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

nb = len(set(r["brand"] for r in rows))
print(f"[{CATEGORY}] UC7: {len(rows)} brand×subcategory rows · {nb} distinct brands → UC7_SHARE_OF_SHELF.csv")
