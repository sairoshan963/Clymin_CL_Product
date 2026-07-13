#!/usr/bin/env python3
"""Regression: SIZE-STRATEGY — rivals must match on the same DATA-DERIVED standard pack size, per category.
Guards Roshan's 750-vs-1000 catch: a 25% size gap (loose old ±25%) must NOT be treated as the same size."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from uc_guards import standards_for
R = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "narada-veda", "uc_rules.json")))
STD = R["size_standards"]; TOL = R.get("size_snap_tol", 0.1)

def snap(s, stds):
    best = min(stds, key=lambda t: abs(t - s))
    return best if abs(best - s) / best <= TOL else s

def same(a, b, cat, sub=None):
    st = standards_for(R, cat, sub); return snap(a, st) == snap(b, st)

# drinks: the exact case Roshan caught — 750 and 1000 are DIFFERENT standards → NOT same size
assert not same(750, 1000, "cold-drinks-juices", "soft-drinks"), "750 vs 1000 must NOT match (Roshan's catch)"
assert not same(1000, 1200, "cold-drinks-juices", "soft-drinks"), "1000 vs 1200 must NOT match"
# genuine same-size (scrape noise) still matches
assert same(750, 755, "cold-drinks-juices", "soft-drinks"), "750 vs 755 (noise) must match"
assert same(1000, 990, "cold-drinks-juices", "soft-drinks"), "1000 vs 990 (noise) must match"
# PER-SUBCATEGORY (Roshan): each subcat has its OWN size world, nested under the category
assert isinstance(STD["cold-drinks-juices"], dict), "size_standards must be nested per-subcategory"
assert "soft-drinks" in STD["cold-drinks-juices"] and "energy-drinks" in STD["cold-drinks-juices"]
assert set(STD) >= {"cold-drinks-juices", "biscuits", "chips-namkeen"}, "each category present"
# concentrates keep 700 (its own size) which soft-drinks doesn't have → subcats are genuinely distinct
assert 700 in standards_for(R, "cold-drinks-juices", "concentrates-syrups"), "concentrate 700ml is its own standard"

# tier-mix guard (coconut premium-tier, web-caught): premium cold-pressed ≠ mass tetra, even at close price
from uc_guards import audit_tier_mix
PREM = R["premium_process_brands"]
# synthetic MIX must be CAUGHT
mix = [{"cly_id": "T1", "subcategory": "coconut-water", "brand": "raw pressery",
        "blinkit_cheapest_rival": "only earth 41.0", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""}]
assert audit_tier_mix(mix, PREM), "guard must CATCH premium(raw pressery) vs mass(only earth)"
# same-tier must PASS
ok = [{"cly_id": "T2", "subcategory": "coconut-water", "brand": "raw pressery",
       "blinkit_cheapest_rival": "yu 60.0", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""}]
assert not audit_tier_mix(ok, PREM), "premium vs premium (raw pressery vs yu) must PASS"
# match-level guard: a "category" row whose rival shares the flavour AT THE SAME SIZE must be caught (should be exact)
from uc_guards import audit_match_level
false_cat = [{"cly_id": "A", "brand": "Thums Up", "segment": "cola", "flavour": "regular", "unit_size": "750",
              "pack_count": "1", "format": "single", "match_level": "category",
              "blinkit_cheapest_rival": "Coca-Cola 52.0", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""},
             {"cly_id": "B", "brand": "Coca-Cola", "segment": "cola", "flavour": "cola", "unit_size": "750",
              "pack_count": "1", "format": "single", "match_level": "exact",
              "blinkit_cheapest_rival": "", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""}]
assert audit_match_level(false_cat), "must CATCH a 'category' label when same-flavour same-size rival exists (Thums Up=cola)"
# a genuine category (different flavour, niche) must PASS
ok_cat = [{"cly_id": "C", "brand": "Borecha", "segment": "kombucha", "flavour": "masala-cola", "unit_size": "250",
           "pack_count": "1", "format": "single", "match_level": "category",
           "blinkit_cheapest_rival": "Umami Brew 320.0", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""},
          {"cly_id": "D", "brand": "Umami Brew", "segment": "kombucha", "flavour": "pineapple", "unit_size": "250",
           "pack_count": "1", "format": "single", "match_level": "exact",
           "blinkit_cheapest_rival": "", "instamart_cheapest_rival": "", "zepto_cheapest_rival": ""}]
assert not audit_match_level(ok_cat), "genuine different-flavour category (kombucha masala vs pineapple) must PASS"
print("=== ✅ SIZE-STANDARDS + TIER-MIX + MATCH-LEVEL TESTS PASS ===")
