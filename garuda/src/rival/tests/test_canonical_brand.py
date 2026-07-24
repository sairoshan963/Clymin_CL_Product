#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — BRAND CANONICALIZER (IMP-8c, 2026-07-24)

WHY THIS EXISTS
  The engine's norm_brand splits ONE brand into umbrella + punctuation variants ('kitkat' / 'kit-kat' /
  'nestle kitkat', 'red label' / 'brooke bond red label') → a product rivalled itself. The canonicalizer
  strips the DATA-DETECTED umbrella prefix + normalizes punctuation so one brand collapses to one value —
  WITHOUT merging genuinely different brands. The over-block guard is the important half: 3 Roses vs Red
  Label (different distinctive word) and Coca-Cola vs Thums Up (different first token) MUST stay distinct,
  because a heuristic that kills real rivals is worse than the self-rival it fixes (measured: prefix-2 and
  fuzzy both over-blocked). It only partially clears KitKat — the degenerate 'nestle'-only norm_brand has
  no brand left to recover — which is the engine brand-norm task, not this consumer helper.

Run:  python3 garuda/src/rival/tests/test_canonical_brand.py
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


# a tea-shelf company (HUL/Brooke Bond) + a chocolate company (Nestle) worth of norm_brands
BRANDS = {
    "hul": {"3 roses", "brooke bond 3 roses", "red label", "brooke bond red label", "brooke bond taj mahal", "taj mahal"},
    "nestle": {"kitkat", "kit-kat", "nestle kitkat", "nestle munch", "munch"},
    "coca-cola": {"coca-cola", "thums up", "sprite"},
}
UMB = RP.build_brand_umbrella(BRANDS)
def canon(nb, co): return RP.canonical_brand(nb, co, UMB)


print("RIVAL TEST · brand canonicalizer (umbrella-strip + over-block guard)\n" + "=" * 60)

# umbrella detection
check("'brooke bond' detected as HUL umbrella", any(t == "brooke bond".split()[0] for _, t in UMB.get("hul", set())))

# canonicalization collapses ONE brand to one value
check("'nestle kitkat' → 'kitkat'", canon("nestle kitkat", "nestle") == "kitkat")
check("'kit-kat' → 'kitkat' (punctuation)", canon("kit-kat", "nestle") == "kitkat")
check("'brooke bond red label' → 'red label'", canon("brooke bond red label", "hul") == "red label")
check("'brooke bond 3 roses' → '3 roses'", canon("brooke bond 3 roses", "hul") == "3 roses")

# THE OVER-BLOCK GUARD — different brands must canonicalize DIFFERENTLY (stay rivals)
check("3 Roses ≠ Red Label after canon (KEPT as rivals)", canon("brooke bond 3 roses", "hul") != canon("red label", "hul"))
check("Coca-Cola ≠ Thums Up after canon (KEPT — the cola rivalry)", canon("coca-cola", "coca-cola") != canon("thums up", "coca-cola"))
check("Munch ≠ KitKat after canon (different Nestle brands KEPT)", canon("nestle munch", "nestle") != canon("nestle kitkat", "nestle"))

# same_family, fed canonical brands, blocks the collapsed self-rival but keeps the real one
def fam(na, ca, co_a, nb, cb, co_b): return RP.same_family(na, ca, co_a, nb, cb, co_b)
check("same_family blocks canon 'kitkat' == 'kitkat'",
      fam("Nestle KitKat 4 Fingers", canon("nestle kitkat", "nestle"), "nestle",
          "Nestle KitKat Chunky", canon("kitkat", "nestle"), "nestle"))
check("same_family KEEPS 3 Roses vs Red Label (canon differs)",
      not fam("Brooke Bond 3 Roses Tea", canon("brooke bond 3 roses", "hul"), "hul",
              "Brooke Bond Red Label Tea", canon("red label", "hul"), "hul"))

# --- the AI-clustered canonical MAP + name-recovery (the ROOT fix, brand_canonical.json) ---
cmap = RP.load_canonical_map()
if cmap:
    def mc(nb, co): return RP.map_canonical(nb, co, cmap)
    check("map: KitKat variants collapse ('nestle kitkat' == 'kitkat')", mc("nestle kitkat", "Nestle") and mc("nestle kitkat", "Nestle") == mc("kitkat", "Nestle"))
    check("map: Maggi variants collapse ('maggi atta' == 'maggi')", mc("maggi atta", "Nestle") and mc("maggi atta", "Nestle") == mc("maggi", "Nestle"))
    check("map: Red Label collapses ('brooke bond red label' == 'red label')", mc("brooke bond red label", "Hindustan Unilever") == mc("red label", "Hindustan Unilever"))
    check("map: Coca-Cola ≠ Thums Up (real rivalry KEPT)", mc("coca-cola", "Coca-Cola") != mc("thums up", "Coca-Cola"))
    check("map: 5 Star ≠ Fuse (different Cadbury brands KEPT)", mc("cadbury 5 star", "Mondelez") != mc("cadbury fuse", "Mondelez"))
    check("name-recovery: degenerate 'nestle' + 'Nestle KitKat …' → kitkat",
          RP.recover_brand_from_name("Nestle KitKat 4 Fingers Choco", "Nestle", cmap) == "kitkat")
else:
    print("  (brand_canonical.json not present — map tests skipped)")

print("=" * 60)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — canonicalizer + AI map collapse one brand, keep different brands apart (0 over-block)")
