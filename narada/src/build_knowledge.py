#!/usr/bin/env python3
"""
Narada · Per-subcategory KNOWLEDGE file builder (veda self-documentation).
Principle: ALL knowledge lives in narada-veda, not in code. This seeds a
categories/<category>/<subcategory>.md from what we actually learned this run:
brands seen, confirmed-DIFFERENT precedents (the certification rejects), matching
attributes, and platform coverage. Hand-enrich afterwards; re-running refreshes
the auto sections. Reads OUTPUT (verified/needs_review/usecases) — single source.

Run: NARADA_SUBCAT=<sub> python3 narada/src/build_knowledge.py
Out: narada-veda/categories/cold-drinks-juices/<sub>.md
"""
import json, os, csv
import subcategories as SC

TARGET, C = SC.cfg()
OUT = SC.out_dir(TARGET)
CATEGORY = C["category"]
VEDA = os.path.join(SC.ROOT, "narada-veda", "categories", CATEGORY)
os.makedirs(VEDA, exist_ok=True)

def read_csv(name):
    p = os.path.join(OUT, name)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []

verified = read_csv("verified.csv")
review = read_csv("needs_review.csv")
solo = read_csv("single_platform.csv")

# brands seen = distinct brand NAMES from the actual data (KNOWLEDGE — permanent; NO counts).
# read from normalized.json (always present) — NOT a share-of-shelf file (which may be absent).
import json as _json
_np = os.path.join(OUT, "normalized.json")
brands = sorted({(r.get("norm_brand") or "").strip() for r in _json.load(open(_np))} - {""}) if os.path.exists(_np) else []

# confirmed DIFFERENT — the explicit reject reasons (skip the generic held-back default)
diffs = [(r["display_name"], r["reason"]) for r in review
         if r.get("reason") and "not AI-certified" not in r["reason"]]

# platform coverage from single_platform signals + counts
plat_products = {}
for p in ("blinkit", "instamart", "zepto"):
    try:
        plat_products[p] = len(json.load(open(os.path.join(OUT, f"{p}_clean.json"))))
    except FileNotFoundError:
        plat_products[p] = 0

title = TARGET.replace("-", " ").title()
L = []
L.append(f"# {title} — Knowledge  [{CATEGORY}]")
L.append("")
L.append("> Per-subcategory knowledge (veda). Auto-seeded 2026-07-08 from mapped data +")
L.append("> certification decisions; hand-enrich over time. Shared rules: `../../shared/`,")
L.append("> attributes: `_category.md`, brands: `../../data/brand-aliases.json`.")
L.append("")
L.append("## Matching attributes (what makes two products the SAME here)")
L.append("Same **brand** + **size (ml)** + **pack count** + **variant flags** (flavour, zero/diet)")
L.append("+ high name similarity. Flavour and zero/regular are HARD gates — see `_category.md`.")
L.append("")
# NOTE: platform coverage + match/held COUNTS are LOCATION data (change every pull/city)
# → they live in narada-intel (the output), NOT veda. veda keeps only permanent KNOWLEDGE:
# WHICH platforms carry this (presence, not count) + WHICH brands exist (names, not counts).
carried = [p for p in ("blinkit", "instamart", "zepto") if plat_products.get(p, 0) > 0]
L.append(f"## Platforms that carry this subcategory")
L.append(f"- carried on: {', '.join(carried) if carried else '(none in data)'}")
L.append("")
L.append("## Brands seen — which brands EXIST here (names only; counts live in intel)")
for b in brands[:40]:
    L.append(f"- {b}")
L.append("")
L.append("## Confirmed DIFFERENT — do NOT match (from certification review)")
if diffs:
    for name, reason in diffs:
        L.append(f"- **{name}** → {reason}")
else:
    L.append("- _(none recorded yet)_")
L.append("")
L.append("## Gotchas / notes")
L.append("- _(add subcategory-specific traps here as discovered)_")
L.append("")

path = os.path.join(VEDA, f"{TARGET}.md")
open(path, "w").write("\n".join(L))
print(f"{TARGET:22} → {os.path.relpath(path, SC.ROOT)}  ({len(brands)} brands, {len(diffs)} DIFFERENT precedents)")
