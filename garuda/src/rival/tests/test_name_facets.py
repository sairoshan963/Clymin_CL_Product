#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — NAME-FACET framework (2026-07-24)

WHY THIS EXISTS
  Some segment attributes only live in the product NAME and only matter on some shelves — cocoa% (chocolate),
  SPF (sunscreen), ABV (beer), fat% (dairy). A 99% cacao bar is NOT a rival of a 70% one (Roshan/Yash caught
  it in review). The fix is a CONFIG-DECLARED name-facet, gated generically — no engine `if shelf ==`. The two
  properties that must never regress:
    1. it SEPARATES products in different bands  (99% vs 70% → not rivals)
    2. it NEVER over-separates: fires ONLY when BOTH products state the attribute; a blank never gates, and a
       shelf that declares no facet is completely untouched (config isolation).

Run:  python3 garuda/src/rival/tests/test_name_facets.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rival_paths as RP


fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


print("RIVAL TEST · name-facet framework (config-declared, blank-safe, shelf-isolated)\n" + "=" * 60)

# --- config: chocolate declares cocoa_band; other shelves declare nothing ---
choc = RP.name_facets("chocolates")
check("chocolate declares a cocoa_band facet", "cocoa_band" in choc)
check("other shelves declare NO name-facets (config isolation)",
      all(not RP.name_facets(s) for s in ["noodles", "soft-drinks", "milk", "tea", "ghee", "cooking-oil", "chips-wafers", "cookies"]))

# --- band assignment on the real cases (bands 55/75/90 → <55=0, 55-75=1, 75-90=2, 90+=3) ---
fc = choc.get("cocoa_band", {})
def band(name): return RP.facet_band(name, fc)
check("99% cacao → band 3", band("Amul 99% Cacao Dark Chocolate Bar") == 3)
check("90% cocoa → band 3", band("Lindt Excellence 90% Cocoa Supreme Dark") == 3)
check("70% cocoa → band 1", band("Galaxy Fusions Dark Chocolate Bar with 70% Cocoa") == 1)
check("64% cocoa → band 1", band("E.Wedel Classic 64% Cocoa Dark Chocolate") == 1)
check("no % stated → None (never gates)", band("Amul Fruit & Nut Dark Chocolate Bar") is None)

# --- the GATE property: differ-when-both, never over-separate ---
def blocks(a, b):
    ba, bb = band(a), band(b)
    return ba is not None and bb is not None and ba != bb
check("99% vs 70% → BLOCK (the bug Roshan caught)", blocks("Amul 99% Cacao", "Galaxy 70% Cocoa"))
check("70% vs 90% → BLOCK", blocks("Galaxy 70% Cocoa", "Lindt 90% Cocoa"))
check("64% vs 90% → BLOCK", blocks("E.Wedel 64% Cocoa", "Lindt 90% Cocoa"))
check("70% vs 64% → ALLOW (same band, still rivals)", not blocks("Galaxy 70% Cocoa", "E.Wedel 64% Cocoa"))
check("99% vs blank → ALLOW (blank beats wrong — never separate the unlabelled)",
      not blocks("Amul 99% Cacao", "Amul Fruit & Nut Dark"))
check("blank vs blank → ALLOW", not blocks("Amul Fruit & Nut Dark", "Cadbury Bournville Rich Dark"))

# --- generality: an UNDECLARED facet shape works purely from config (proves no hardcode) ---
spf = {"from_name": r"SPF\s*(\d+)", "bands": [30, 50]}
check("generic: SPF 30 → band 1, SPF 50 → band 2 (config-only, no code)",
      RP.facet_band("Sunscreen SPF 30", spf) == 1 and RP.facet_band("Sunscreen SPF 50", spf) == 2)

# --- CATEGORICAL name-facets (keyword→class, e.g. diet/high-protein/khapli) — always-gate ---
sugar = {"classes": {"diet": ["no added sugar", "sugar free", "keto", "go zero"]}, "default": "regular"}
def sc(n): return RP.facet_band(n, sugar)
check("categorical: 'No Added Sugar' → diet", sc("Amul No Added Sugar Vanilla Tub") == "diet")
check("categorical: 'Go Zero' → diet", sc("Go Zero Belgian Dark Chocolate") == "diet")
check("categorical: plain → default 'regular'", sc("Amul Vanilla Ice Cream Tub") == "regular")
check("categorical: diet ≠ regular → BLOCK (both non-None, differ)", sc("NOTO No Added Sugar Choc") != sc("Vadilal Chocolate"))
check("categorical: regular = regular → ALLOW", sc("Amul Chocolate") == sc("Vadilal Chocolate"))
grain = {"classes": {"ancient": ["khapli", "emmer", "ancient grain"]}, "default": "regular"}
check("categorical: 'Khapli' atta → ancient, plain chakki → regular (KEPT apart)",
      RP.facet_band("Two Brothers Khapli Atta", grain) != RP.facet_band("Aashirvaad Whole Wheat Atta", grain))

print("=" * 60)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — name-facets separate different bands, never over-separate, stay shelf-isolated")
