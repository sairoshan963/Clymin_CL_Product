#!/usr/bin/env python3
"""
Re-key every category's _segments_*.json from the FRAGILE positional id (ALL-N, which silently
rots when the data shifts) to a stable CONTENT key (seg_key = subcat|brand|size|pack|flavour|sugar).

- Categories whose ALL-N still ALIGN (cold-drinks, tea-coffee, chocolates) are re-keyed 1:1 →
  their fine hand-classified types are PRESERVED.
- Categories whose ALL-N went stale (biscuits, chips-namkeen) can't be re-mapped, so their BROAD
  segment is rule-derived from subcategory + name (adequate for rival grouping; fine granularity
  is a later re-classification). Uncertain → 'exclude' is NOT invented; a sensible broad type is used.

Run:  GARUDA_CATEGORY=<cat> python3 regen_segments.py     (or loop all 5)
"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(__file__))
import subcategories as SC
from uc_common import load_all

ALIGNED = {"cold-drinks-juices", "tea-coffee", "chocolates"}   # ALL-N still valid → preserve fine types
STALE = {"biscuits", "chips-namkeen"}                          # rule-derive broad segment


def broad_seg(sub, name):
    n = (name or "").lower()
    if sub == "cookies":            return "cookie"
    if sub == "cream-biscuits":     return "cream-biscuit"
    if sub == "digestive-biscuits": return "digestive"
    if sub == "glucose-marie":      return "marie" if "marie" in n else "glucose-biscuit"
    if sub == "crackers-salted":    return "cracker"
    if sub == "rusks-wafers":       return "wafer" if "wafer" in n else "rusk"
    if sub == "nachos":             return "nachos"
    if sub == "popcorn":            return "popcorn"
    if sub == "chips-wafers":
        if "banana" in n:                       return "banana-chips"
        if "nacho" in n:                        return "nachos"
        if "popcorn" in n or "pop corn" in n:   return "popcorn"
        if "makhana" in n or "fox nut" in n:    return "makhana"
        if "corn" in n and ("puff" in n or "curl" in n): return "corn-puffs"
        return "potato-chips"
    if sub == "namkeens":
        if "peanut" in n:                       return "peanuts"
        if "murukku" in n or "chakli" in n:     return "murukku"
        if "bhujia" in n or "sev" in n:         return "bhujia-sev"
        if "khakhra" in n:                      return "khakhra"
        if "makhana" in n:                      return "makhana"
        return "namkeen-mixture"
    # ---- oil-ghee (rivals = same oil type / same ghee type) ----
    if sub == "cooking-oil":
        if "sunflower" in n:                                 return "sunflower-oil"
        if "mustard" in n or "sarson" in n:                  return "mustard-oil"
        if "groundnut" in n or "peanut" in n:                return "groundnut-oil"
        if "sesame" in n or "gingelly" in n or "til " in n or " ellu" in n: return "sesame-oil"
        if "coconut" in n:                                   return "coconut-oil"
        if "olive" in n:                                     return "olive-oil"
        if "rice bran" in n or "ricebran" in n:              return "rice-bran-oil"
        if "soya" in n or "soybean" in n:                    return "soybean-oil"
        if "safflower" in n or "kardi" in n:                 return "safflower-oil"
        return "other-oil"
    if sub == "ghee":
        if "buffalo" in n:                                   return "buffalo-ghee"
        if "cow" in n or "a2" in n or "gir " in n or "desi" in n or "bilona" in n: return "cow-ghee"
        return "ghee"
    # ---- dairy (rivals = same milk fat-tier / same product form) ----
    if sub == "milk":
        if "full cream" in n:                                return "full-cream-milk"
        if "double toned" in n or "skimmed" in n or "slim" in n: return "skimmed-milk"
        if "toned" in n:                                     return "toned-milk"
        if "a2" in n:                                        return "a2-milk"
        if "buffalo" in n:                                   return "buffalo-milk"
        return "cow-milk"
    if sub == "paneer":
        if "tofu" in n or "soya" in n or "soy " in n:        return "tofu"
        if "khoa" in n or "khoya" in n:                      return "khoa"
        return "paneer"
    if sub == "curd-yogurt":
        if "greek" in n:                                     return "greek-yogurt"
        if "shrikhand" in n or "amrakhand" in n:             return "shrikhand"
        if "lassi" in n or "buttermilk" in n or "chaas" in n: return "lassi-buttermilk"
        if "probiotic" in n and ("drink" in n or "shot" in n): return "probiotic-drink"
        if "yogurt" in n or "yoghurt" in n:                  return "yogurt"
        return "curd"
    if sub == "cheese-butter":
        if "butter" in n:                                    return "butter"
        if "spread" in n:                                    return "cheese-spread"
        if "slice" in n:                                     return "cheese-slices"
        if "block" in n or "cheddar" in n or "parmesan" in n or "mozzarella" in n: return "cheese-block"
        if "cream" in n:                                     return "cream"
        return "cheese"
    return sub


def regen(category):
    catdir = os.path.join(SC.ROOT, "garuda-intel", category)
    res = load_all(category)
    prods = res["products"]
    by_sub = {}
    for p in prods:
        by_sub.setdefault(p["subcategory"], []).append(p)
    wrote = 0
    for sub, plist in by_sub.items():
        f = os.path.join(catdir, f"_segments_{sub}.json")
        old = {}
        if os.path.exists(f):
            for e in json.load(open(f)):
                old[e["id"]] = e            # keyed by ALL-N
        rows, seen = [], set()
        for p in plist:
            sk = p["seg_key"]
            if sk in seen:                  # one entry per content key
                continue
            seen.add(sk)
            if category in ALIGNED:
                oe = old.get(p["cly_id"], {})       # ALL-N still aligns → keep the fine type
                typ = oe.get("type") or broad_seg(sub, p["product"])
                fine = oe.get("type", "")
            else:
                typ = broad_seg(sub, p["product"])    # stale → rule-derived broad
                fine = ""
            rows.append({"id": sk, "type": typ, "fine_type": fine,
                         "note": (p["product"] or "")[:48], "cly_id": p["cly_id"]})
        json.dump(rows, open(f, "w"), indent=1, ensure_ascii=False)
        wrote += len(rows)
    print(f"[{category}] re-keyed {wrote} segment entries across {len(by_sub)} subcats "
          f"({'preserved fine types' if category in ALIGNED else 'rule-derived broad'})")


if __name__ == "__main__":
    cats = [os.environ["GARUDA_CATEGORY"]] if os.environ.get("GARUDA_CATEGORY") else \
           ["cold-drinks-juices", "tea-coffee", "chocolates", "biscuits", "chips-namkeen"]
    for c in cats:
        regen(c)
