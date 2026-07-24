#!/usr/bin/env python3
"""
Garuda · RIVAL · FORM-RELEVANCE detector (does this shelf need form gating / form-vision?)

WHY: `form_matters` was a manual per-shelf guess. This proposes it from DATA (no vision needed), so the
expensive form-vision step runs ONLY where form is actually a competitive distinction. It is a PROPOSER —
an AI+web pass confirms, a human (Yash) makes the final call (C6).

THE PRINCIPLE it encodes: form matters when two products identical on brand/type/flavour/size/price but
DIFFERENT in form are a different purchase (ice-cream tub vs cone; ghee jar vs tin) — NOT when the product
comes in ~one form (atta=bags) or form is just packaging a price-tier already separates (ketchup bottle vs pouch).

SIGNALS (all from product NAMES — word-boundary matched, so "Candy/American/Pecan" never trigger "can"):
  - coverage      : % of names that carry ANY format word
  - diversity     : how many distinct formats have a meaningful (>=8%) share
  - headline set  : the formats present + their share
  - verdict       : a heuristic PROPOSAL (form_matters true/false) — to be AI+web confirmed

Run:  python3 garuda/src/rival/detect_form_relevance.py
"""
import csv
import glob
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP  # noqa

# format words grouped; matched with \bword\b (plurals allowed) so substrings never false-fire
FORMS = [
    # frozen / solid formats
    "tub", "cone", "cup", "stick", "bar", "kulfi", "sandwich", "cassata", "brick", "sundae", "matka", "popsicle",
    # containers / packs
    "bottle", "pouch", "jar", "can", "tin", "sachet", "box", "carton", "tetra", "tetrapak", "doypack", "doy",
    "refill", "squeeze", "spout", "glass", "pet", "packet",
]
_PAT = {f: re.compile(r"\b" + f + r"s?\b", re.I) for f in FORMS}
# brand/other phrases that contain a format word but are NOT a form — strip before scanning
# (AI+web pass 2026-07-24 caught "Yoga Bar" brand inflating muesli "bar" to 24%). Extend as new ones surface.
_STOP = ["yoga bar", "yogabar", "protein bar", "energy bar", "snack bar", "nut bar"]


def _clean(nm):
    s = (nm or "").lower()
    for st in _STOP:
        s = s.replace(st, " ")
    return s


def scan(sub):
    d = RP.rivals_dir(sub)
    p = os.path.join(d, "rival_products.csv")
    if not os.path.exists(p):
        return None
    names = [r["product_name"] for r in csv.DictReader(open(p))]
    n = len(names)
    if not n:
        return None
    hits = Counter()
    with_any = 0
    for nm in names:
        blob = _clean(nm)
        found = [f for f, pat in _PAT.items() if pat.search(blob)]
        if found:
            with_any += 1
            for f in found:
                hits[f] += 1
    coverage = with_any / n
    shares = {f: c / n for f, c in hits.items()}
    diverse = sorted([(f, s) for f, s in shares.items() if s >= 0.08], key=lambda x: -x[1])
    # heuristic PROPOSAL
    if coverage < 0.15 or len(diverse) <= 1:
        verdict = "form_matters=FALSE (proposed) — ~one form or format rarely named → not a competitive axis"
    else:
        verdict = "form_matters=? CONFIRM — multiple named formats with real share → form MIGHT be a distinction"
    return {"n": n, "coverage": coverage, "diverse": diverse,
            "top": dict(sorted(shares.items(), key=lambda x: -x[1])[:6]), "verdict": verdict}


def main():
    print(f"{'shelf':18} {'n':>4} {'cover':>6}  formats(>=8% share)                     proposal")
    for filt in sorted(glob.glob(os.path.join(RP.ROOT, "garuda-rival-intel", "*", "*", "rival_products.csv"))):
        sub = os.path.dirname(filt).split(os.sep)[-1]
        r = scan(sub)
        if not r:
            continue
        fmts = " ".join(f"{f}:{int(s*100)}%" for f, s in r["diverse"]) or "(none >=8%)"
        prop = "FALSE" if "FALSE" in r["verdict"] else "CONFIRM"
        print(f"  {sub:16} {r['n']:>4} {r['coverage']*100:5.0f}%  {fmts:38} {prop}")


if __name__ == "__main__":
    main()
