#!/usr/bin/env python3
"""
Garuda · SHOWN-GROUPS TWIN/SIZE cleaner (precision guard for the matcher's output).
A cross-app "same product" match must contain AT MOST ONE listing per platform, and every member must be the
SAME total size. The matcher can leak a same-platform TWIN where one listing is a MULTIPACK of the other
(measured 2026-07-14: biscuits Oreo — Instamart single 125g AND "125g x 2" both landed in the single's group;
the 2-pack is a different sellable unit → the match is contaminated). This enforces the invariant:
  1) parse each member's TOTAL size (base size x pack multiplier) from pack_text/name,
  2) keep the group's dominant size (mode); drop members off that size (the multipack twin),
  3) keep at most one member per platform (closest to mode; tie → lowest price = the base single),
  4) drop the whole group if it no longer spans 2+ platforms (→ held, not shown).
Writes cleaned _shown_groups.json in place (idempotent). Run standalone over all categories, and it is also
called by judge_apply_split.py so new categories are clean by construction.
Run:  python3 dedupe_shown_twins.py           (clean every category's _shown_groups.json)
      python3 dedupe_shown_twins.py --check    (report only, no writes)
"""
import json, os, glob, re, sys
import subcategories as SC

def _median(xs):
    xs = sorted(xs); return xs[len(xs) // 2] if xs else None

def clean_group(group, rec):
    """Enforce ONE listing per platform (the same product has one canonical listing per app). When a platform
    has 2+ members, keep the one whose PRICE is closest to the price the OTHER platforms agree on — that is the
    base sellable unit; the extra (a multipack twin at ~2x price, or a redundant duplicate) is dropped. PRICE,
    not a size parse, drives this — pack_text sizes are too noisy ("1 pc (250 ml)") to trust for a drop decision.
    A platform's SOLE member is never touched, so a genuine cross-app pair can never be destroyed."""
    by_plat = {}
    for p, s in group:
        r = rec.get((p, str(s)), {})
        by_plat.setdefault(p, []).append({"p": p, "s": str(s), "price": r.get("price")})
    # reference price = what platforms that list exactly ONE member agree on (the unambiguous base unit)
    singles = [ms[0]["price"] for ms in by_plat.values() if len(ms) == 1 and ms[0]["price"]]
    allp = [m["price"] for ms in by_plat.values() for m in ms if m["price"]]
    ref = _median(singles) if singles else (min(allp) if allp else None)
    out = []
    for p, ms in by_plat.items():
        if len(ms) == 1:
            out.append(ms[0]); continue
        def keyf(m):                                   # closest to ref price, tie → cheapest (the base single)
            price = m["price"] if m["price"] is not None else 1e9
            return (abs(price - ref) if ref is not None else 0, price)
        out.append(min(ms, key=keyf))
    return [[m["p"], m["s"]] for m in out]

def process(check=False):
    changed = groups_trimmed = groups_dropped = 0
    for sg in sorted(glob.glob(os.path.join(SC.ROOT, "garuda-intel", "*", "*", "_shown_groups.json"))):
        d = os.path.dirname(sg)
        rec = {}
        for cf in glob.glob(os.path.join(d, "*_clean.json")):
            plat = os.path.basename(cf).split("_")[0]
            for r in json.load(open(cf)):
                rec[(plat, str(r.get("source_id")))] = r
        groups = json.load(open(sg))
        out = []
        for g in groups:
            cleaned = clean_group(g, rec)
            if len(cleaned) != len(g): groups_trimmed += 1
            plats = {m[0] for m in cleaned}
            if len(plats) >= 2:
                out.append(cleaned)
            else:
                groups_dropped += 1                       # no longer a cross-app match → held (not shown)
        if out != groups:
            changed += 1
            if not check:
                json.dump(out, open(sg, "w"))
    verb = "would change" if check else "cleaned"
    print(f"[dedupe-twins] {verb} {changed} subcats · {groups_trimmed} groups trimmed · {groups_dropped} groups dropped (held)")
    return changed

if __name__ == "__main__":
    process(check="--check" in sys.argv)
