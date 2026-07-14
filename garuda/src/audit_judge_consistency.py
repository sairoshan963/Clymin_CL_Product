#!/usr/bin/env python3
"""
Garuda · JUDGE-CONSISTENCY AUDIT — makes sure every category's judgment UCs (UC10, Pack-size) were double-verified
by the SAME current process, so shown-counts are comparable and trustworthy.

The failure this catches (found 2026-07-14): a category judged by the OLD sequential process — judge#1 scores all
gaps, but judge#2 only scores the few judge#1 passed — leaves judge#2 with FAR fewer verdicts than judge#1
(cold-drinks was judge#1=589 vs judge#2=23 → only 2 shown, vs chocolates' 71). The correct (current) process has
BOTH judges score ALL staged gaps in parallel, so len(judge#2) ≈ len(judge#1).

Rule flagged per (category × UC): judge#2 verdict count < 80% of judge#1 → "OLD sequential process — RE-JUDGE".
Also reports pass-rates + shown counts so a human can eyeball outliers. Exit 1 if any category needs re-judging.
Run: python3 audit_judge_consistency.py
"""
import json, os, glob, csv, sys
import subcategories as SC

ROOT = SC.ROOT
CATS = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
# (UC label, judge#1 file, judge#2 file, shown CSV)
UCS = [("UC10", "_uc10_verdicts.json", "_uc10_verdicts2.json", "UC10_WHITESPACE.csv"),
       ("Pack", "_packsize_verdicts.json", "_packsize_verdicts2.json", "UC_PACKSIZE_FORMAT.csv")]

def _n(p): return len(json.load(open(p))) if os.path.exists(p) else 0
def _real(p):
    if not os.path.exists(p): return 0
    return sum(1 for v in json.load(open(p)).values() if isinstance(v, dict) and v.get("verdict") == "real")
def _rows(p): return sum(1 for _ in csv.DictReader(open(p))) if os.path.exists(p) else 0

flags = []
print(f"{'category':22} {'UC':5} {'judge1':>7} {'judge2':>7} {'j2/j1':>6} {'real1':>6} {'shown':>6}  status")
print("-" * 78)
for cat in CATS:
    d = os.path.join(ROOT, "garuda-intel", cat)
    for uc, f1, f2, csvf in UCS:
        n1, n2 = _n(os.path.join(d, f1)), _n(os.path.join(d, f2))
        if n1 == 0 and n2 == 0:
            continue                                   # UC not run for this category — skip
        ratio = (n2 / n1) if n1 else 0
        shown = _rows(os.path.join(d, csvf))
        bad = n1 == 0 or n2 == 0 or ratio < 0.8        # judge2 scored far fewer than judge1 → old sequential process
        status = "⚠️ RE-JUDGE (old/partial process)" if bad else "✅ consistent"
        if bad: flags.append(f"{cat}/{uc}")
        print(f"{cat:22} {uc:5} {n1:7} {n2:7} {ratio:6.0%} {_real(os.path.join(d,f1)):6} {shown:6}  {status}")
print("-" * 78)
if flags:
    print(f"\n❌ {len(flags)} judgment-UC(s) on an inconsistent/old process → re-judge (both judges score ALL staged gaps): {flags}")
    sys.exit(1)
print("\n✅ ALL judgment UCs double-verified by the same current process — shown-counts are comparable.")
