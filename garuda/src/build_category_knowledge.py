#!/usr/bin/env python3
"""
BUILD CATEGORY KNOWLEDGE — ensure EVERY subcategory has a knowledge page in garuda-veda/categories/<cat>/<sub>.md.
Auto-seeds a missing page from the data (matching attributes + platforms + brands seen); IDEMPOTENT — it NEVER
overwrites an existing page (so hand-enriched pages are safe). A veda-agent tool: run it and it fills the gaps.
Run: GARUDA_CATEGORY=<cat> python3 build_category_knowledge.py
"""
import os, json, glob
from collections import defaultdict
from uc_common import load_all
import subcategories as SC

ctx = load_all(); CAT = ctx["category"]
VEDADIR = os.path.join(SC.ROOT, "garuda-veda", "categories", CAT)
os.makedirs(VEDADIR, exist_ok=True)
_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())

# brands + platforms present per subcategory (from the data)
sub_brands = defaultdict(set); sub_apps = defaultdict(set)
for pr in ctx["products"]:
    b = canon(pr["brand"])
    if b: sub_brands[pr["subcategory"]].add(b)
    for a, d in pr["apps"].items():
        if d.get("price"): sub_apps[pr["subcategory"]].add(a)

SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CAT]
made = skipped = 0
for sub in SUBS:
    p = os.path.join(VEDADIR, f"{sub}.md")
    if os.path.exists(p):
        skipped += 1; continue                      # IDEMPOTENT — never clobber an enriched page
    brands = sorted(sub_brands.get(sub, []))
    apps = ", ".join(sorted(sub_apps.get(sub, []))) or "(none in this snapshot)"
    title = sub.replace("-", " ").title()
    body = f"""# {title} — Knowledge  [{CAT}]

> Per-subcategory knowledge (veda). Auto-seeded by build_category_knowledge.py from this snapshot's mapped data;
> hand-enrich over time. Category attributes: `_category.md`. Shared rules: `../../shared/`. Learnings: `../../UC_AUDIT_LOG.md`.

## Matching attributes (what makes two products the SAME here)
Per `_category.md`: same **brand** + **size** + **pack count** + **variant** (snack/product-type + flavour).
Variant is a HARD gate. See `_category.md` for this category's exact axis.

## Platforms that carry this subcategory
- carried on: {apps}

## Brands seen — which brands EXIST here (names only; counts live in garuda-intel)
{chr(10).join('- ' + b for b in brands) if brands else '- _(none in this snapshot)_'}

## Confirmed DIFFERENT — do NOT match (from certification review)
- _(none recorded yet)_

## Gotchas / notes
- _(add subcategory-specific traps here as discovered — check UC_AUDIT_LOG.md for this category's learnings)_
"""
    open(p, "w").write(body); made += 1

print(f"[{CAT}] category knowledge: {made} new subcategory pages created, {skipped} already existed (kept) → garuda-veda/categories/{CAT}/")
