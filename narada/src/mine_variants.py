#!/usr/bin/env python3
"""
Narada · Variant miner — auto-learn the distinguishing words from the data.
For each brand, find the tokens that VARY between its products (present in some, absent
in others). Those are the flavour/variant words that separate "same brand, different
product" — discovered from the names, NOT a hand-written vocab. Cracks the key problem.

Runs over all subcats. Prints candidate variant tokens (frequency = how many brands use it
to distinguish products).
"""
import json, os, re
from collections import defaultdict, Counter
import subcategories as SC
import veda

VOCAB = set(veda.variant_config().get("flavours", [])) | set(veda.variant_config().get("zerosugar_tokens", []))
STOP = set("""the a of to on go with without and for cold coffee tea drink drinks soft water juice
juices brew ready style cafe can bottle bottles pack packs tin tetra pak pouch box carbonated
beverage beverages flavoured flavour flavor natural pure premium classic original taste real
sparkling mineral packaged drinking sugar zero no added preservative preservatives ml l ltr litre
liter kg g gm gms pcs pc combo carton value multipack low calorie calories health care plus
milk based fruit fruits nectar concentrate 100 per serve rtd""".split())

brand_products = defaultdict(list)   # brand -> list of token-sets
for sub in SC.CONFIG:
    p = os.path.join(SC.out_dir(sub), "normalized.json")
    if not os.path.exists(p): continue
    for r in json.load(open(p)):
        b = r.get("norm_brand")
        if not b: continue
        bt = set(re.split(r"[^a-z0-9]+", b.lower()))
        toks = set()
        for t in re.split(r"[^a-z0-9]+", (r.get("norm_name") or "").lower()):
            if len(t) < 3 or t.isdigit() or t in bt or t in STOP: continue
            toks.add(t)
        brand_products[b].append(toks)

# a token DISTINGUISHES within a brand if it's in some products but not all
cand = Counter()
for b, prods in brand_products.items():
    if len(prods) < 2: continue
    allt = set().union(*prods)
    for t in allt:
        n = sum(1 for p in prods if t in p)
        if 0 < n < len(prods):        # varies within the brand → distinguishing
            if t not in VOCAB:
                cand[t] += 1

print("Candidate DISTINGUISHING tokens (not yet in vocab) — how many brands use each to split products:\n")
for t, n in cand.most_common(45):
    print(f"  {n:3}  {t}")
