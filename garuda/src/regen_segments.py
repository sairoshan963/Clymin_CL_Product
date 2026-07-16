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
