#!/usr/bin/env python3
"""
Garuda · Use-case: Price Benchmarking (Prototype 6)
Answers "who's cheapest per product across the 3 apps?" — computed ONLY from
verified.csv (matches that passed the double-verify gate). So trusted insights
never include held-back / disputed matches. Runs AFTER verify_gate.
"""
import os, csv
import subcategories as SC

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)
VERIFIED = os.path.join(OUT, "verified.csv")

rows = []
if os.path.exists(VERIFIED):
    for r in csv.DictReader(open(VERIFIED)):
        prices = {}
        for p in ("blinkit", "instamart", "zepto"):
            v = (r.get(p) or "").strip()
            if v:
                try: prices[p] = int(float(v))
                except ValueError: pass
        if len(prices) < 2:            # need 2+ platforms to compare
            continue
        cheapest = min(prices, key=prices.get)
        lo, hi = min(prices.values()), max(prices.values())
        gap = hi - lo
        rows.append({
            "display_name": r["display_name"], "brand": r["brand"], "size": r["size"],
            "blinkit": prices.get("blinkit", ""), "instamart": prices.get("instamart", ""),
            "zepto": prices.get("zepto", ""), "cheapest_platform": cheapest,
            "price_gap": gap, "gap_pct": round(gap / hi * 100, 1) if hi else 0,
        })

rows.sort(key=lambda r: r["gap_pct"], reverse=True)

csv_path = os.path.join(OUT, "price_benchmark.csv")
cols = ["display_name","brand","size","blinkit","instamart","zepto",
        "cheapest_platform","price_gap","gap_pct"]
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows: w.writerow(r)

from collections import Counter
winner = Counter(r["cheapest_platform"] for r in rows)
print("="*78)
print(f"GARUDA · PRICE BENCHMARKING — {TARGET} (Bangalore {SC.PINCODE}) [verified matches only]")
print("="*78)
print(f"products benchmarked (double-verified, 2+ platforms): {len(rows)}")
print(f"cheapest-platform wins: {dict(winner)}")
print(f"\nwrote: garuda-intel/{TARGET}/price_benchmark.csv")
print("\n" + "-"*78)
print(f"{'PRODUCT':<34}{'SIZE':>11}  {'BLK':>4} {'INS':>4} {'ZEP':>4}  {'CHEAPEST':>10} {'GAP%':>5}")
print("-"*78)
for r in rows:
    b=r['blinkit'] or '-'; i=r['instamart'] or '-'; z=r['zepto'] or '-'
    print(f"{r['display_name'][:33]:<34}{r['size']:>11}  {str(b):>4} {str(i):>4} {str(z):>4}  {r['cheapest_platform']:>10} {r['gap_pct']:>5}")
