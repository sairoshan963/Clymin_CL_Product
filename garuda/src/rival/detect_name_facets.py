#!/usr/bin/env python3
"""
Garuda · RIVAL · name-facet DETECTOR (the completeness critic)

WHY: cocoa% was caught by a human eye. To be future-ready, the engine should surface the NEXT hidden
segment attribute itself — SPF, ABV, fat%, cocoa% on a new shelf — so we don't rely on catching it by hand.

WHAT: scans a shelf's MATCHED pairs for a numeric qualifier that BOTH names share by keyword but DIFFER in
value (e.g. "70% cocoa" ⇄ "90% cocoa", "SPF 30" ⇄ "SPF 50"). If that keyword is not already a declared
name-facet, it's flagged as a CANDIDATE — a likely wrong-rival class hiding in the names. Read-only; never
edits the pipeline. Verify a candidate, then encode it as one config line (garuda-rival-veda/rival_config.json).

Run:  GARUDA_SUBCAT=chocolates python3 garuda/src/rival/detect_name_facets.py     # one shelf
      python3 garuda/src/rival/detect_name_facets.py                              # all shelves
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

# two high-signal qualifier shapes: "<n>% <word>"  and  "<ACRONYM> <n>"
PCT = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%\s*([a-zA-Z]{3,})")
ACR = re.compile(r"\b([A-Z]{2,4})\s*(\d{1,3})\b")
# synonyms that name the SAME attribute — normalised so a cacao/cocoa split isn't missed
SYN = {"cacao": "cocoa", "alcohol": "abv"}


def quals(name):
    """{keyword_lower: value} numeric qualifiers found in a product name (synonyms unified)."""
    out = {}
    for v, kw in PCT.findall(name or ""):
        out[SYN.get(kw.lower(), kw.lower())] = float(v)
    for kw, v in ACR.findall(name or ""):
        out[SYN.get(kw.lower(), kw.lower())] = float(v)
    return out


def declared_keywords(sub):
    """keywords already covered by a declared name-facet regex (so we don't re-flag them)."""
    kws = set()
    for cfg in RP.name_facets(sub).values():
        pat = (cfg.get("from_name") or "").lower()
        for kw in ("cocoa", "cacao", "spf", "abv", "alcohol", "fat", "protein"):
            if kw in pat:
                kws.add(kw)
    return kws


def scan(sub):
    d = RP.rivals_dir(sub)
    rp = os.path.join(d, "rivals.json")
    if not os.path.exists(rp):
        return {}
    rj = json.load(open(rp))
    declared = declared_keywords(sub)
    cand = defaultdict(lambda: {"pairs": 0, "examples": []})
    for p in rj["products"]:
        pq = quals(p["product_name"])
        if not pq:
            continue
        for v in p.get("rivals", []):
            rq = quals(v["rival_name"])
            for kw, val in pq.items():
                if kw in declared:
                    continue
                if kw in rq and rq[kw] != val:
                    c = cand[kw]
                    c["pairs"] += 1
                    if len(c["examples"]) < 3:
                        c["examples"].append(f"{int(val)} {kw} ⇄ {int(rq[kw])} {kw}  ({p['product_name'][:26]} ⇄ {v['rival_name'][:26]})")
    return cand


def main():
    one = os.environ.get("GARUDA_SUBCAT")
    subs = [one] if one else sorted(os.path.dirname(f).split(os.sep)[-1]
                                    for f in glob.glob(os.path.join(RP.INTEL if hasattr(RP, "INTEL") else "garuda-rival-intel", "*", "*", "rivals.json")))
    found = False
    for sub in subs:
        cand = scan(sub)
        if not cand:
            continue
        found = True
        print(f"\n⚠  {sub}: candidate NAME-FACETS (matched pairs that differ on a shared qualifier):")
        for kw, c in sorted(cand.items(), key=lambda x: -x[1]["pairs"]):
            print(f"   · '{kw}'  in {c['pairs']} matched pair(s) — likely a missing segment facet")
            for ex in c["examples"]:
                print(f"       {ex}")
        print(f"   → verify, then declare it in rival_config.json under {sub}.name_facets (one line, no code).")
    if not found:
        print("✅ no candidate name-facets — no matched pair differs on a shared numeric qualifier that isn't already a declared facet.")


if __name__ == "__main__":
    main()
