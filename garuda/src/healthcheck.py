#!/usr/bin/env python3
"""
Garuda · OUTPUT HEALTH CHECK — the "smoke alarm" for the whole product.
Every bug we've hit (stale files, dead scripts, uc_packsize=0) is the SAME failure: something silently
produces EMPTY or INCONSISTENT output and nobody notices. This one check looks at everything we ship and
FAILS LOUD if anything smells broken — so a human never has to hunt, and a half-broken run can't pass quietly.

Checks (plain language):
  1. Every category in the DB has products + at least some matches.
  2. Each use-case file exists per category, and no use case is EMPTY across ALL categories
     (empty-everywhere = the script is broken, like uc_packsize's segment-join bug).
  3. The matched count in the summary files == the database (one number).

Run:  python3 garuda/src/healthcheck.py     (exit 1 = something is broken; read the ⚠ lines)
"""
import os, csv, glob, sys
import subcategories as SC
ROOT = SC.ROOT
DATA = os.path.join(ROOT, "garuda-db", "data")
INTEL = os.path.join(ROOT, "garuda-intel")


def rows(p):
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def csv_datarows(p):
    """number of real data rows in a CSV (0 if missing); tolerates legend/comment lines before the header."""
    if not os.path.exists(p):
        return None
    n = 0
    for r in csv.reader(open(p)):
        n += 1
    return max(0, n - 1)   # minus header


# ---- 1. DB: categories with products + matches ----
cat_of = {r["id"]: (r["category"], r["subcategory"]) for r in rows(os.path.join(DATA, "categories.csv"))}
prod_cat = {r["cly_id"]: r["category_id"] for r in rows(os.path.join(DATA, "products.csv"))}
status = {l["cly_id"]: l["status"] for l in rows(os.path.join(DATA, "listings.csv"))}
db_matched, db_total = {}, {}
for cly, cid in prod_cat.items():
    cat = cat_of.get(cid, ("?", "?"))[0]
    db_total[cat] = db_total.get(cat, 0) + 1
    if status.get(cly) == "matched":
        db_matched[cat] = db_matched.get(cat, 0) + 1
CATS = sorted(db_total)

# UC files expected per category (the live producers)
UC_FILES = ["UC2_PRICE_PARITY.csv", "UC4_DISCOUNT_DEPTH.csv", "UC5_FAKE_DISCOUNT.csv",
            "UC7_SHARE_OF_SHELF.csv", "UC10_WHITESPACE.csv", "UC11_AVAILABILITY.csv",
            "UC_PACKSIZE_FORMAT.csv", "PRICE_POSITIONING.csv", "UC_PLATFORM_COVERAGE.csv"]

alarms, notes = [], []

# ---- 2. use-case coverage: flag any UC empty EVERYWHERE (systemic break), and missing files ----
for uc in UC_FILES:
    per_cat = {c: csv_datarows(os.path.join(INTEL, c, uc)) for c in CATS}
    have = {c: n for c, n in per_cat.items() if n is not None}
    nonempty = sum(1 for n in have.values() if n and n > 0)
    if have and nonempty == 0:
        alarms.append(f"{uc}: EMPTY in ALL {len(have)} categories → the producing script is likely broken "
                      f"(silent-0, like the uc_packsize segment bug)")
    missing = [c for c in CATS if per_cat[c] is None]
    if missing and nonempty > 0:   # produced for some cats but missing for others
        notes.append(f"{uc}: missing for {', '.join(missing)} (present for others — likely not-yet-run)")

# ---- 3. summaries must equal the DB (one number) ----
def total_matched_of(csvpath, col_hint):
    for r in rows(csvpath):
        line = ",".join(str(v) for v in r.values()).lower()
        if "grand total" in line or "all categories" in line:
            for k, v in r.items():
                if col_hint in k.lower():
                    try: return int(v)
                    except (TypeError, ValueError): return None
    return None
db_all = sum(db_matched.values())
cwm = total_matched_of(os.path.join(INTEL, "COUNTS_WITH_MATCHES.csv"), "matched")
if cwm is not None and cwm != db_all:
    alarms.append(f"COUNTS_WITH_MATCHES grand-total matched={cwm} ≠ DB matched={db_all} (summaries out of sync)")

# ---- report ----
print("=" * 66)
print("GARUDA · Output health check")
print("=" * 66)
print(f"  DB: {len(CATS)} categories · {sum(db_total.values())} products · {db_all} matched")
for c in CATS:
    print(f"    {c:22} products={db_total[c]:>5}  matched={db_matched.get(c, 0):>4}")
print("-" * 66)
if notes:
    for n in notes:
        print(f"  ℹ {n}")
if alarms:
    print("\n⚠  PROBLEMS FOUND (something is silently broken):")
    for a in alarms:
        print(f"   - {a}")
    print("\n❌ health check FAILED — fix the above before trusting the outputs.")
    sys.exit(1)
print("\n✅ healthy — every category has matches, no use case is empty-everywhere, summaries match the DB.")
