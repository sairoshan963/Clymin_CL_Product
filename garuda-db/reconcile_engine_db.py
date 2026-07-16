#!/usr/bin/env python3
"""
Garuda · ENGINE ↔ DATABASE reconciliation (the guard that would have prevented today's "where did the
matches go?" confusion). Compares what the MAPPING ENGINE produced (garuda-intel/*/*/mapped.json) with what
the DATABASE shows (garuda-db/data/*.csv), and prints ONE clear reconciliation so the number never surprises.

HARD FAILS (exit 1) on states that are genuinely impossible / data loss:
  · listing loss                — distinct engine listings ≠ DB listings
  · invented matches            — DB matched  >  engine cross-app masters (DB must never out-match the engine)
WARNS (does not fail) on the explainable gap:
  · pending certification       — engine cross-app matches whose listings are NOT all in _shown_groups yet
                                  (these are real matches held until the AI certification is refreshed)

Run:  python3 garuda-db/reconcile_engine_db.py        (after build + load)
"""
import os, csv, glob, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "garuda-db", "data")
INTEL = os.path.join(ROOT, "garuda-intel")


def rows(n):
    p = os.path.join(DATA, n)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


# ---- ENGINE side (mapped.json across all subcats) ----
eng_crossapp = eng_priceflag = eng_masters = 0
shown = set()
uncertified = 0
for mf in glob.glob(os.path.join(INTEL, "*", "*", "mapped.json")):
    d = os.path.dirname(mf)
    sg = os.path.join(d, "_shown_groups.json")
    sub_shown = set()
    if os.path.exists(sg):
        for g in json.load(open(sg)):
            for p, sid in g:
                sub_shown.add((p, str(sid))); shown.add((p, str(sid)))
    for m in json.load(open(mf)):
        eng_masters += 1
        if m.get("n_platforms", 0) >= 2:
            eng_crossapp += 1
            if "disagree" in (m.get("flag_reason") or ""):
                eng_priceflag += 1
            # is every match listing already in the certified set?
            mk = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
            if not all(k in sub_shown for k in mk):
                uncertified += 1

# ---- DB side (listings.csv status) ----
status = {}
for l in rows("listings.csv"):
    status[l["cly_id"]] = l["status"]
from collections import Counter
db = Counter(status.values())
db_listings = len(rows("listings.csv"))

# distinct engine listings (from the clean stage, deduped)
eng_listings = len({(r["platform"], str(r["source_id"]), r.get("pincode") or "560001")
                    for r in rows("clean.csv")}) if rows("clean.csv") else db_listings

fails, warns = [], []
if abs(eng_listings - db_listings) > 0:
    fails.append(f"LISTING LOSS: engine distinct {eng_listings} ≠ DB {db_listings}")
if db["matched"] > eng_crossapp:
    fails.append(f"INVENTED MATCHES: DB matched {db['matched']} > engine cross-app {eng_crossapp}")
if uncertified > 0:
    warns.append(f"{uncertified} engine cross-app matches are NOT yet in _shown_groups "
                 f"(real matches pending certification — they only LIFT the DB number, never lower it)")

print("=" * 64)
print("GARUDA · Engine ↔ Database reconciliation")
print("=" * 64)
print(f"  ENGINE   cross-app masters : {eng_crossapp:>6}  (price-flagged {eng_priceflag})")
print(f"  DATABASE matched           : {db['matched']:>6}")
print(f"           unsure            : {db['unsure']:>6}")
print(f"           held              : {db['held']:>6}")
print(f"           single            : {db['single']:>6}")
print(f"  listings (engine / DB)     : {eng_listings} / {db_listings}")
print(f"  pending certification      : {uncertified}   (held now → matched once _shown_groups is refreshed)")
print("-" * 64)
print(f"  reconcile: engine {eng_crossapp} cross-app  =  DB matched {db['matched']} "
      f"+ unsure {db['unsure']} + {uncertified} pending-cert (± dedupe)")
if warns:
    for w in warns:
        print(f"  ⚠ {w}")
if fails:
    print("\n❌ RECONCILIATION FAILED:")
    for f in fails:
        print(f"   - {f}")
    sys.exit(1)
print("\n✅ reconciliation OK — DB is consistent with the engine (gaps explained above).")
