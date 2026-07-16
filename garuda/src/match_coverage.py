#!/usr/bin/env python3
"""
Garuda · MATCH-COVERAGE report — per subcategory, how much of each shelf we match, stated HONESTLY.

Answers Roshan's questions per subcategory:
  1. How many LISTINGS on each platform (Blinkit / Instamart / Zepto) + total.
  2. How many products we MATCHED across apps (certified, double-verified) — the number we stand behind.
  3. How many are UNSURE and WHY — the rule matched them but a signal (big price gap across apps) makes the
     engine hold them for a human/judge instead of trusting them.

HONESTY NOTES (say these out loud, don't let anyone misread the table):
  • "matched" = products we have PROVEN are the same across apps (from the FINAL _shown_groups.json — the only
    source that reflects the double-verify + recall stages; mapped.json / needs_review.csv are earlier-stage and stale).
  • We deliberately do NOT print a "match rate %". That would be RECALL (of all real matches, how many we caught) —
    and recall is NOT measured yet. Printing a fake rate would be a lie. What we CAN say: matching can only happen
    among products that appear on 2+ apps, and the per-platform listing columns SHOW why a shelf matches a lot or a
    little (e.g. a shelf that's 112 listings on Instamart but 0 elsewhere can produce 0 cross-app matches — not a
    failure, just no counterpart to match to).

Writes garuda-intel/<category>/MATCH_COVERAGE.csv and prints a per-category table.
Run: python3 match_coverage.py            (all categories)
     GARUDA_CATEGORY=chocolates python3 match_coverage.py   (one)
"""
import json, os, csv, glob
import subcategories as SC

ROOT = SC.ROOT
CATS = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
only = os.environ.get("GARUDA_CATEGORY")
if only:
    CATS = [only]
APPS = ("blinkit", "instamart", "zepto")

def _load(p): return json.load(open(p)) if os.path.exists(p) else None
def _n(p):
    d = _load(p)
    return len(d) if isinstance(d, list) else 0

COLS = ["category", "subcategory", "blinkit", "instamart", "zepto", "total_listings",
        "matched_across_apps", "unsure_price_gap", "apps_with_stock", "read_this"]

# per-(category, subcategory) counts from the MASTER DB (deduped PRODUCTS) — single source of truth, so
# coverage agrees with the DB/COUNTS (was counting _shown_groups GROUPS → cross-shelf double-count).
_DATA = os.path.join(ROOT, "garuda-db", "data")
def _dbrows(nm):
    p = os.path.join(_DATA, nm); return list(csv.DictReader(open(p))) if os.path.exists(p) else []
_catof = {r["id"]: (r["category"], r["subcategory"]) for r in _dbrows("categories.csv")}
_prodcat = {r["cly_id"]: r["category_id"] for r in _dbrows("products.csv")}
_pstatus = {l["cly_id"]: l["status"] for l in _dbrows("listings.csv")}
_dbcount = {}
for _cly, _cid in _prodcat.items():
    _cs = _catof.get(_cid)
    if not _cs:
        continue
    _d = _dbcount.setdefault(_cs, {"matched": 0, "unsure": 0})
    if _pstatus.get(_cly) in _d:
        _d[_pstatus[_cly]] += 1

for cat in CATS:
    catdir = os.path.join(ROOT, "garuda-intel", cat)
    subdirs = sorted(d for d in glob.glob(os.path.join(catdir, "*")) if os.path.isdir(d))
    rows = []
    for sd in subdirs:
        sub = os.path.basename(sd)
        listings = {a: _n(os.path.join(sd, f"{a}_clean.json")) for a in APPS}
        total = sum(listings.values())
        mapped = _load(os.path.join(sd, "mapped.json")) or []
        if not mapped and total == 0:
            continue
        matched = _dbcount.get((cat, sub), {}).get("matched", 0)   # deduped PRODUCTS from the DB (source of truth)
        unsure = _dbcount.get((cat, sub), {}).get("unsure", 0)
        apps_with = sum(1 for a in APPS if listings[a] > 0)
        if apps_with < 2:
            note = "single-platform shelf — no counterpart to match to (matches need a product on 2+ apps)"
        elif matched == 0:
            note = "little overlap across apps on this shelf"
        elif unsure > 0:
            note = f"{unsure} held: price gap across apps too large — verify match/data before trusting"
        else:
            note = "all cross-app pairs the engine found were double-verified"
        rows.append({"category": cat, "subcategory": sub,
                     "blinkit": listings["blinkit"], "instamart": listings["instamart"], "zepto": listings["zepto"],
                     "total_listings": total, "matched_across_apps": matched, "unsure_price_gap": unsure,
                     "apps_with_stock": apps_with, "read_this": note})
    if not rows:
        continue
    # category TOTAL row (was only printed to console — now written into the file)
    tot = {"category": cat, "subcategory": "═ TOTAL ═",
           "blinkit": sum(r["blinkit"] for r in rows), "instamart": sum(r["instamart"] for r in rows),
           "zepto": sum(r["zepto"] for r in rows), "total_listings": sum(r["total_listings"] for r in rows),
           "matched_across_apps": sum(r["matched_across_apps"] for r in rows),
           "unsure_price_gap": sum(r["unsure_price_gap"] for r in rows), "apps_with_stock": "",
           "read_this": f"{sum(r['matched_across_apps'] for r in rows)} certified cross-app matches in this category"}
    out = os.path.join(catdir, "MATCH_COVERAGE.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows + [tot])
    tl = sum(r["total_listings"] for r in rows); mc = sum(r["matched_across_apps"] for r in rows)
    un = sum(r["unsure_price_gap"] for r in rows)
    print(f"\n═══ {cat} ═══   listings={tl}   matched(certified)={mc}   unsure(price-gap)={un}")
    print(f"{'subcategory':26} {'BL':>4} {'IN':>4} {'ZE':>4} {'tot':>5} {'matched':>8} {'unsure':>7}  read this")
    print("-" * 120)
    for r in sorted(rows, key=lambda x: -x["matched_across_apps"]):
        print(f"{r['subcategory'][:26]:26} {r['blinkit']:>4} {r['instamart']:>4} {r['zepto']:>4} "
              f"{r['total_listings']:>5} {r['matched_across_apps']:>8} {r['unsure_price_gap']:>7}  {r['read_this'][:52]}")
    print(f"→ wrote {out}")
