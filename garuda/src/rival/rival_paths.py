#!/usr/bin/env python3
"""
Garuda · RIVAL — our own config. NO ENGINE IMPORTS.

WHY THIS FILE EXISTS
--------------------
Every rival module used to do `import subcategories as SC` — an engine module. That broke the
isolation rule three times over: rival code must not import engine code, only READ its outputs.
(Roshan, repeatedly: "maintain all the isolations ... why are you using mapping engine tools".)

But the better reason is ownership, not safety. The two engines ask OPPOSITE questions:
    matcher : "are these the SAME product?"
    rival   : "are these DIFFERENT products that COMPETE?"
A tool shaped for the first is the wrong shape for the second. Owning our own config/labels/page/
gate is what lets rival evolve on its own terms — and it makes a future repo split nearly free,
since after this file rival crosses the line only via DATA, never via code.

# COPIED FROM garuda/src/subcategories.py (PINCODE, CITY, SNAPSHOT, out_dir, CONFIG keys)
# on 2026-07-21 — resync if the original changes. rival_gate check R6 fails if these paths stop
# resolving, so drift turns the gate RED instead of failing silently.
"""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
VEDA = os.path.join(ROOT, "garuda-veda")

# location stamp — every rival output row carries these (standing rule: tag location on every output)
PINCODE = "560001"
PINCODE_CITY = {"560001": "Bangalore"}
CITY = PINCODE_CITY.get(PINCODE, "Unknown")
SNAPSHOT_DATE = os.environ.get("GARUDA_SNAPSHOT_DATE", "2026-06-29")

# ---- the ONLY three things rival reads from the mapping engine (its OUTPUTS, never its code) ----
CATALOG = os.path.join(INTEL, "products_global.json")          # stage 3.5 deduped catalog
BRAND_REGISTRY = os.path.join(VEDA, "brand_registry.json")     # shared knowledge, one copy


def subcat_dir(sub):
    """The engine's output folder for a subcategory. Resolved from the catalog itself (which
    records each product's category) so we never hardcode the cat/sub tree."""
    cat = _cat_of(sub)
    return os.path.join(INTEL, cat, sub) if cat else None


def normalized(sub):
    """Engine stage-2 output for this shelf — listing attributes (sugar, form, image_url, ids)."""
    d = subcat_dir(sub)
    return os.path.join(d, "normalized.json") if d else None


def rivals_dir(sub):
    """Where rival writes. Rival owns everything under here and nothing outside it."""
    d = subcat_dir(sub)
    p = os.path.join(d, "rivals") if d else None
    if p:
        os.makedirs(p, exist_ok=True)
    return p


def labels(sub):
    """Our own type/flavour vocabulary for this shelf — rival knowledge, not engine knowledge."""
    return os.path.join(VEDA, f"product_types_{sub.replace('-', '')}.json")


_CAT_CACHE = {}


def _cat_of(sub):
    if not _CAT_CACHE:
        for p in json.load(open(CATALOG))["products"]:
            _CAT_CACHE.setdefault(p.get("sub"), p.get("cat"))
    return _CAT_CACHE.get(sub)


def subcategories():
    """Every shelf present in the catalog (rival can run on any of them)."""
    if not _CAT_CACHE:
        _cat_of(None)
    return sorted(k for k in _CAT_CACHE if k)


def paths_ok(sub):
    """Used by rival_gate R6: the copied paths must still resolve. If the engine moves its layout,
    this fails LOUDLY rather than rival silently reading nothing."""
    problems = []
    if not os.path.exists(CATALOG):
        problems.append(f"catalog missing: {CATALOG}")
    d = subcat_dir(sub)
    if not d or not os.path.isdir(d):
        problems.append(f"subcategory folder missing for {sub!r}")
    n = normalized(sub)
    if not n or not os.path.exists(n):
        problems.append(f"normalized.json missing for {sub!r}")
    return problems
