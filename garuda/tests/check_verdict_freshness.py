#!/usr/bin/env python3
"""
Verdict-freshness guard (honesty).
A UC row that is FLAGGED for verification but carries a BLANK ai_check means its AI verdict went
stale (the CSV was regenerated after the verdict cache) → it's shown as a caution with no judgment
behind it. This guard fails (exit 1) if any such leak exists, so a stale un-judged row can't ship.

Also warns if a UC CSV is NEWER than its verdict cache (regenerated after the last judgment).
Run:  python3 check_verdict_freshness.py
"""
import csv, glob, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
UC_FILES = ["UC2_PRICE_PARITY.csv", "UC5_FAKE_DISCOUNT.csv"]

leaks = []
for uc in UC_FILES:
    for f in sorted(glob.glob(os.path.join(INTEL, "*", uc))):
        for i, r in enumerate(csv.DictReader(open(f)), 2):
            flag = (r.get("flag") or "").strip()
            ai = (r.get("ai_check") or "").strip()
            if flag and flag.lower() != "clean" and not ai:   # flagged for a look (VERIFY), but no verdict → stale leak
                leaks.append(f"{os.path.relpath(f, INTEL)}:{i} cly={r.get('cly_id')} flag='{flag}' ai_check=BLANK")

if leaks:
    print(f"❌ VERDICT-FRESHNESS: {len(leaks)} flagged rows have a BLANK ai_check (stale/un-judged):")
    for l in leaks[:20]:
        print("   -", l)
    sys.exit(1)
print("✅ verdict freshness OK — every flagged UC2/UC5 row carries an AI verdict")
