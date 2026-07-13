#!/usr/bin/env python3
"""
Garuda · Double-Verify Gate
Every cross-platform match must pass TWO checks before it's "trusted":
  Pass 1 = the rule match (brand+size+pack+variant+name) — already done by mapper.
  Pass 2 = DISTINCTIVE-DESCRIPTOR agreement: the extra descriptor words (beyond
           brand/packaging/variant) must MATCH across platforms. This catches
           flavour/edition mismatches (Cherry, Ultra, Pipeline Punch, Pink Edition)
           WITHOUT a hardcoded flavour list — it just requires the descriptors agree.
Both pass → verified.csv (what Roshan sees). Either fails → needs_review.csv (held back).
(In production Pass 2 = a live LLM agent; this code version catches the known bug-class.)
"""
import json, os, csv, re
import subcategories as SC

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)

# words that are NOT distinctive (packaging / generic / category / variant-handled-elsewhere)
STOP = set("""
soft drink drinks beverage beverages energy sparkling water cola juice juices ready
to tin can bottle pet pack combo imported low calorie calories refreshment carbonated
non alcoholic prebiotic sports natural taste original flavoured flavored flavor flavour
zero sugar free no diet light lite unsweetened plus classic
ml l lt ltr litre liter kg g gm gms pc pcs piece pieces bolt
of and with for the a an pack packs box case
refreshing summer winter fizzy ultimate premium chilled tetra slim value saver offer
assorted new hydration hydrating caffeinated caffeine electrolyte electrolytes drinkpet
""".split())

def toks(name):
    n = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())
    # drop pure numbers and number-led tokens like '5g', '250ml' (pack/size noise)
    return set(w for w in n.split() if w and not w[0].isdigit())

def distinctive(name, brand_toks):
    return toks(name) - STOP - brand_toks

masters = json.load(open(os.path.join(OUT, "mapped.json")))
verified, review = [], []

for m in masters:
    if m["n_platforms"] < 2:
        continue  # singles aren't matches — not part of the trusted-match gate
    brand_toks = set((m.get("brand") or "").replace("-", " ").split())
    dsets = {p: distinctive(e.get("name"), brand_toks) for p, e in m["matches"].items()}
    common = set.intersection(*dsets.values()) if dsets else set()
    union = set().union(*dsets.values()) if dsets else set()
    conflict = union - common     # descriptors not shared by ALL platforms

    reasons = []
    if m["review_status"] == "human":
        reasons.append(m.get("flag_reason") or "flagged (collision/price disagreement)")
    if conflict:
        reasons.append(f"descriptor mismatch across platforms: {sorted(conflict)}")
    if m.get("extras"):
        reasons.append("same-platform extras (ambiguous grouping)")

    if reasons:
        review.append((m, "; ".join(reasons)))
    else:
        verified.append(m)

def row(m):
    g = m["matches"]
    return [m["master_id"], m["display_name"], m["brand"], f"{m['qty_ml_or_g']}ml x{m['pack_count']}",
            g.get("blinkit",{}).get("price",""), g.get("instamart",{}).get("price",""),
            g.get("zepto",{}).get("price",""), m["confidence"]]

with open(os.path.join(OUT, "verified.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["master_id","display_name","brand","size","blinkit","instamart","zepto","confidence"])
    for m in verified: w.writerow(row(m))

with open(os.path.join(OUT, "needs_review.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["master_id","display_name","brand","size","blinkit","instamart","zepto","reason"])
    for m, r in review:
        g = m["matches"]
        w.writerow([m["master_id"], m["display_name"], m["brand"], f"{m['qty_ml_or_g']}ml x{m['pack_count']}",
                    g.get("blinkit",{}).get("price",""), g.get("instamart",{}).get("price",""),
                    g.get("zepto",{}).get("price",""), r])

matched = len(verified) + len(review)
print("="*66)
print(f"GARUDA · DOUBLE-VERIFY GATE — {TARGET}")
print("="*66)
print(f"cross-platform matches   : {matched}")
print(f"  ✅ VERIFIED (you see)  : {len(verified)}  → verified.csv")
print(f"  🔒 needs review (held) : {len(review)}   → needs_review.csv")
print("\n--- held back (Pass-2 caught these) ---")
for m, r in review[:12]:
    print(f"  {m['display_name'][:34]:<34} | {r[:60]}")
