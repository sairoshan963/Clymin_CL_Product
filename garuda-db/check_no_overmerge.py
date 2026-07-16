#!/usr/bin/env python3
"""
Master-DB integrity guard — runs on the BUILT output (garuda-db/data/*.csv).
Fails (exit 1) on any of:
  1. empty build          — products.csv has 0 rows (catches a silent empty build)
  2. listing conflict      — a physical listing (platform, source_id, pincode) maps to >1 product
  3. orphan listing        — a listing points to a cly_id not in products
  4. orphan/duplicate id   — a cly_id appears twice, or a product owns no listing
Run after build/load.  python3 check_no_overmerge.py
"""
import csv, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def rows(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        print(f"❌ missing {name} — run build_master_db.py first"); sys.exit(1)
    return list(csv.DictReader(open(p)))


products = rows("products.csv")
listings = rows("listings.csv")
fail = []

# 1. empty build
if not products:
    print("❌ EMPTY BUILD: products.csv has 0 rows (source data missing?)"); sys.exit(1)

prod_ids = [p["cly_id"] for p in products]
prod_set = set(prod_ids)

# 2. one physical listing → one product
by_key = defaultdict(set)
for l in listings:
    by_key[(l["platform_id"], l["source_id"], l["pincode"])].add(l["cly_id"])
conflicts = {k: v for k, v in by_key.items() if len(v) > 1}
if conflicts:
    fail.append(f"{len(conflicts)} physical listings map to >1 product (e.g. {list(conflicts)[:3]})")

# 3. orphan listings
orphans = [l["lst_id"] for l in listings if l["cly_id"] not in prod_set]
if orphans:
    fail.append(f"{len(orphans)} orphan listings (cly_id not in products)")

# 4. duplicate product ids / products with no listing
if len(prod_ids) != len(prod_set):
    fail.append("duplicate cly_id in products.csv")
owned = {l["cly_id"] for l in listings}
noown = prod_set - owned
if noown:
    fail.append(f"{len(noown)} products own no listing")

# 5. over-grouping: a SHOWN product must not own 2+ genuinely-different listings on the same platform.
# Basis = word-SET of the core name (MUST match build_master_db's `wset`): word-order variants of the same
# product share a word-set and are NOT over-grouping; genuinely different SKUs have different word-sets.
import re
STOP = {"of", "combo", "the", "with", "and", "&", "a"}   # MUST match build_master_db's wset()
def core(nm):
    txt = re.sub(r"\s+", " ", re.sub(r"\s*·.*$", "", (nm or "").lower())).strip()
    return frozenset(t for t in txt.split() if t and t not in STOP)
status_of = {}
for l in listings:
    status_of[l["cly_id"]] = l["status"]
plat_names = defaultdict(lambda: defaultdict(set))     # cly -> platform -> {name word-sets}
for l in listings:
    plat_names[l["cly_id"]][l["platform_id"]].add(core(l["listing_name"]))
overgrouped = [c for c, pn in plat_names.items()
               if status_of.get(c) in ("matched", "single")
               and any(len({n for n in names if n}) > 1 for names in pn.values())]
if overgrouped:
    fail.append(f"{len(overgrouped)} SHOWN products own 2+ different-named listings on one platform (over-grouping)")

if fail:
    print("❌ INTEGRITY FAIL:")
    for f in fail:
        print("   -", f)
    sys.exit(1)
print(f"✅ integrity OK — {len(products)} products, {len(listings)} listings, "
      f"1 product per physical listing, 0 orphans")
