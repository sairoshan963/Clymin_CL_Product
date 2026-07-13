#!/usr/bin/env python3
"""
Garuda · Self-learning vocab bootstrap (Part 2 foundation).
KILLS the hand-typed flavour seed. The DATA reveals its own vocabulary:
within each brand, the words that VARY between its products are the distinguishing
attributes (flavour / add-in / format / sugar). We surface them here; Claude then
classifies each (no hand-typing). Generic stopwords only (units/pack) — NOT category-specific,
so this works for ANY category.

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/bootstrap_vocab.py
"""
import json, os, re
from collections import defaultdict, Counter
import subcategories as SC

sub = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
d = json.load(open(os.path.join(SC.out_dir(sub), "normalized.json")))

# GENERIC stopwords only (units, pack words, articles) — deliberately NOT category-specific.
STOP = set("""the a an of to on for with without and or in at by is it its
ml l lt ltr litre liter kg g gm gms gram grams pcs pc pack packs combo carton box tin
x of piece pieces""".split())

brand_products = defaultdict(list)   # brand -> list of token-sets
for r in d:
    b = r.get("norm_brand")
    if not b:
        continue
    bt = set(re.split(r"[^a-z0-9]+", b.lower()))
    toks = set(t for t in re.split(r"[^a-z0-9]+", (r.get("name") or "").lower())
               if len(t) > 2 and not t.isdigit() and t not in bt and t not in STOP)
    brand_products[b].append(toks)

# a word DISTINGUISHES within a brand if it's in SOME products but not all
cand = Counter()          # word -> how many brands use it to distinguish
examples = {}
for b, prods in brand_products.items():
    if len(prods) < 2:
        continue
    allt = set().union(*prods)
    for t in allt:
        n = sum(1 for p in prods if t in p)
        if 0 < n < len(prods):          # varies within the brand → distinguishing
            cand[t] += 1
            examples.setdefault(t, b)

print(f"self-learning discovery [{sub}]: {len(cand)} distinguishing words found in the DATA\n")
print(f"  {'word':16}{'#brands':>8}   example brand")
print("  " + "-" * 44)
for t, c in cand.most_common(45):
    print(f"  {t:16}{c:>8}   {examples[t]}")
json.dump(dict(cand), open(os.path.join(SC.out_dir(sub), "_discovered_words.json"), "w"), indent=2)
