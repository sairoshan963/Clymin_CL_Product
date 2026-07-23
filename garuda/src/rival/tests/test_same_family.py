#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — SAME-BRAND FAMILY (self-rival killer, IMP-8b, 2026-07-23)

WHY THIS EXISTS
  same_brand() (token-prefix) only caught CLEAN norm_brand splits (bingo ⊂ bingo mad angles). The
  stage-6 review found the engine's norm_brand drifts in MESSY ways it missed — 'munch' vs 'nestle
  munch', 'bournville' vs 'cadbury bournville', Red Label normalised 4 ways — so a product was shown
  competing with ITSELF (26+ leaked pairs on choc/tea/cookies/noodles). And crucially, our "0 self-
  rivals" metric USED same_brand(), so it reported 0 while the leaks were real (the consumer/review
  found what the producer's own arithmetic could not).
    Fix: same_family() also blocks when SAME company AND names are the same sub-brand line
    (>=3-token leading prefix, OR token subset). CONSERVATIVE — a genuine cross-brand same-company
    RIVAL keeps a distinctive brand token, so it survives. Jaccard was REJECTED because shared
    descriptors (Coca-Cola vs Thums Up: 'Cola Soft Drink 300ml') outweighed the brand token and
    wrongly killed THE headline cola rivalry. This test locks the kill AND that over-block guard.

  same_family lives in rival_paths.py (pure helpers, no import side effects) — import it directly.

Run:  python3 garuda/src/rival/tests/test_same_family.py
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


def fam(na, ba, ca, nb, bb, cb):
    return RP.same_family(na, ba, ca, nb, bb, cb)


print("RIVAL TEST · same-brand family (self-rival killer + over-block guard)\n" + "=" * 62)

# 1. CLEAN prefix split — the original same_brand case still holds.
check("clean split: 'bingo' ⊂ 'bingo mad angles' = same family",
      fam("Bingo Mad Angles", "bingo", "ITC", "Bingo Mad Angles Achaari", "bingo mad angles", "ITC"))

# 2. MESSY norm_brand, SAME product, same company — caught by NAME (subset), not by brand.
check("umbrella dup: '3 Roses Dust Tea' ⊆ 'Brooke Bond 3 Roses Dust Tea'",
      fam("Brooke Bond 3 Roses Dust Tea", "brooke bond 3 roses", "HUL", "3 Roses Dust Tea", "3 roses", "HUL"))
check("messy brand, same line: 'munch' vs 'nestle munch' (Munch Max)",
      fam("Nestle Munch Max Choco Coated Crunchies", "munch", "Nestle",
          "Nestle Munch Max Nuts Double Choco", "nestle munch", "Nestle"))

# 3. SAME sub-brand line, differ only in a size/variant suffix — caught by the >=3-token prefix.
check("suffix variant: Bournville Rich Cocoa 70% vs 50% (prefix)",
      fam("Cadbury Bournville Rich Cocoa 70%", "bournville", "Mondelez",
          "Cadbury Bournville Rich Cocoa 50%", "cadbury bournville", "Mondelez"))

# 4. THE OVER-BLOCK GUARD — a genuine cross-brand same-company RIVAL must SURVIVE.
check("KEEP Coca-Cola vs Thums Up (same company, distinct brands — THE cola rivalry)",
      not fam("Coca-Cola Cola Soft Drink (300 ml) - Pack", "coca-cola", "Coca-Cola Company",
              "Thums Up Cola Soft Drink (300 ml) - Pack", "thums up", "Coca-Cola Company"))
check("KEEP Lay's vs Uncle Chipps (same company PepsiCo, distinct brands)",
      not fam("Lay's Classic Salted Potato Chips", "lays", "PepsiCo",
              "Uncle Chipps Plain Salted Potato Chips", "uncle chipps", "PepsiCo"))
check("KEEP Cadbury Dairy Milk vs Cadbury 5 Star (same company, share only umbrella token)",
      not fam("Cadbury Dairy Milk Silk", "cadbury dairy milk", "Mondelez",
              "Cadbury 5 Star", "cadbury 5 star", "Mondelez"))

# 5. Different companies entirely (no shared brand) — never a family.
check("KEEP Amul vs Nandini (different companies)",
      not fam("Amul Gold Full Cream Milk", "amul", "Amul", "Nandini Full Cream Milk", "nandini", "KMF"))

# 6. Guard the subset floor: a single shared generic token must NOT trigger a family match.
check("single shared token ('tea') does NOT make a family",
      not fam("Red Label Tea", "red label", "HUL", "Tata Tea Gold", "tata tea", "Tata"))

print("=" * 62)
if fails:
    print(f"❌ {len(fails)} FAILED: " + ", ".join(fails)); raise SystemExit(1)
print("✅ all pass — self-rival family killer locked, Coke×Thums over-block guarded")
