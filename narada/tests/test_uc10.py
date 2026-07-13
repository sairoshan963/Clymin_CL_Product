#!/usr/bin/env python3
"""Regression: UC10 white-space — a brand's SIBLING brands (same parent) must NEVER be 'rivals' in a gap,
and flavour gaps must clear the MIN_FLAV threshold. Guards the QA lesson uc10-same-company (Coca-Cola was
told it was 'missing' lemon-lime with rival Sprite — which is Coca-Cola Co)."""
import csv, glob, os, json

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
PAR = {k.lower(): v for k, v in json.load(open(os.path.join(ROOT, "narada-veda", "parent_company.json")))["brand_parent"].items()}
def par(b): return PAR.get((b or "").strip().lower(), (b or "").strip())

files = glob.glob(os.path.join(ROOT, "narada-intel", "*", "UC10_WHITESPACE.csv"))
assert files, "no UC10 output found — run uc10_whitespace.py first"
total = 0; sameco = 0; flav_thin = 0
coke_sibling = 0
for f in files:
    for r in csv.DictReader(open(f)):
        total += 1
        rivs = [x.strip() for x in r["rivals_who_have_it"].split(",") if x.strip() and "more" not in x]
        if any(par(x) == par(r["brand"]) for x in rivs): sameco += 1
        if r["type"] == "Flavour" and int(r["rival_count"]) < 3: flav_thin += 1
        if r["brand"] == "Coca-Cola" and any(x in ("Sprite", "Limca", "Fanta", "Thums Up", "Maaza") for x in rivs):
            coke_sibling += 1

assert sameco == 0, f"{sameco} UC10 rows list a SAME-COMPANY brand as a rival (must be 0)"
assert coke_sibling == 0, f"Coca-Cola lists a sister brand (Sprite/Limca/Fanta/...) as a rival in {coke_sibling} rows"
assert flav_thin == 0, f"{flav_thin} flavour gaps below MIN_FLAV=3 rivals (noise not filtered)"
print(f"=== ✅ UC10 TESTS PASS — {total} gaps · 0 same-company rivals · 0 thin flavour gaps ===")
