#!/usr/bin/env python3
"""
Garuda · Variant-signature scanner — the FORMULATION / add-in axis.
"Same base product + an extra" (with malai, extra masala, added vitamin, high protein, with
nuts) is NOT a flavour — it's a FORMULATION variant, and the extras are INCLUSIONS/add-ins.
This finds them across every subcat WITHOUT a hardcoded word list (kills the D-036 over-split):

  within each (brand · size · pack) group, a token that appears in SOME names but not all is a
  DISTINGUISHING token. It's a real formulation axis ONLY if it's CORROBORATED — the MRP moves
  with it (an add-in costs more) — otherwise it's noise ("natural", "premium", "can").

Out: garuda-intel/_variant/formulation_candidates.csv
"""
import json, os, csv, re
from collections import defaultdict
import subcategories as SC
import veda

ROOT = SC.ROOT
OUT = os.path.join(ROOT, "garuda-intel", "_variant"); os.makedirs(OUT, exist_ok=True)
MRP_MOVE = 1.15   # >15% MRP swing within a brand·size group = the price moved → real axis

VOCAB = set(veda.variant_config().get("flavours", [])) | set(veda.variant_config().get("zerosugar_tokens", []))
STOP = set("""the a of to on go with without and for cold coffee tea drink drinks soft water juice juices
brew ready style cafe can bottle bottles pack packs tin tetra pak pouch box carbonated beverage beverages
flavoured flavour flavor natural pure premium classic original taste real sparkling mineral packaged
drinking sugar zero no added preservative preservatives ml l ltr litre liter kg g gm gms pcs pc combo
carton value multipack low calorie calories health care plus milk based fruit fruits nectar concentrate
100 per serve rtd new imported bottle pet ml200 x2 x3 x4 x6 x8 x10 x12""".split())

def is_sizey(t):
    return bool(re.fullmatch(r"\d+(ml|l|g|kg|ltr|pcs?|pack)?", t))

def toks(name, brand):
    bt = set(re.split(r"[^a-z0-9]+", (brand or "").lower()))
    out = set()
    for t in re.split(r"[^a-z0-9]+", (name or "").lower()):
        if len(t) < 3 or t.isdigit() or t in bt or t in STOP or t in VOCAB or is_sizey(t): continue
        out.add(t)
    return out

# agent-classified add-in axis (veda) — only these count as formulation splitters
try:
    _AX = json.load(open(os.path.join(ROOT, "garuda-veda", "data", "formulation-axis.json")))["axes"]
    ADDIN = set(sum(_AX.values(), []))
except Exception:
    ADDIN = set()

rows = []
for sub in SC.CONFIG:
    p = os.path.join(SC.out_dir(sub), "normalized.json")
    if not os.path.exists(p): continue
    groups = defaultdict(list)
    for r in json.load(open(p)):
        b = r.get("norm_brand")
        if not b or not r.get("qty_ml_or_g"): continue
        groups[(b, r["qty_ml_or_g"], r.get("pack_count") or 1)].append(r)
    confirmed = []   # per-subcat tiers the MAPPER will split on
    for (b, qty, pack), prods in groups.items():
        if len(prods) < 2: continue
        tokmap = {id(r): toks(r.get("norm_name"), b) for r in prods}
        allt = set().union(*tokmap.values())
        for t in sorted(allt):
            has = [r for r in prods if t in tokmap[id(r)]]
            lacks = [r for r in prods if t not in tokmap[id(r)]]
            if not has or not lacks: continue            # token must VARY within the group
            mrp_has = [r["mrp"] or r["price"] for r in has if (r.get("mrp") or r.get("price"))]
            mrp_lacks = [r["mrp"] or r["price"] for r in lacks if (r.get("mrp") or r.get("price"))]
            if not (mrp_has and mrp_lacks): continue
            # CONSISTENT PREMIUM: every 'with' priced clearly above every 'without' (the add-in
            # always costs more). This cuts flavour-noise (prices overlap) and pack artifacts.
            moved = min(mrp_has) >= max(mrp_lacks) * MRP_MOVE
            rows.append({
                "subcat": sub, "brand": b, "size": f"{qty}x{pack}", "token": t,
                "mrp_with": f"₹{min(mrp_has)}-{max(mrp_has)}", "mrp_without": f"₹{min(mrp_lacks)}-{max(mrp_lacks)}",
                "mrp_moved": "YES" if moved else "no",
                "example_with": next(r["name"] for r in has)[:46],
                "example_without": next(r["name"] for r in lacks)[:46],
            })
            # CONFIRMED tier for the mapper: real premium + a known add-in token + a SINGLE
            # platform stocks BOTH base & add-in (retailer sells them as distinct SKUs).
            if moved and t in ADDIN:
                plats = {r["platform"] for r in has} & {r["platform"] for r in lacks}
                if plats:
                    confirmed.append({"brand": b, "qty": qty, "pack": pack, "token": t,
                                      "base_hi": max(mrp_lacks), "addin_lo": min(mrp_has)})
    json.dump(confirmed, open(os.path.join(SC.out_dir(sub), "confirmed_tiers.json"), "w"), indent=2)

rows.sort(key=lambda r: (r["mrp_moved"] != "YES", r["subcat"]))
cols = ["subcat","brand","size","token","mrp_moved","mrp_with","mrp_without","example_with","example_without"]
with open(os.path.join(OUT, "formulation_candidates.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

moved = [r for r in rows if r["mrp_moved"] == "YES"]
print(f"variant scan: {len(rows)} distinguishing tokens in brand·size groups | {len(moved)} MOVE the MRP (real formulation axis)")
print("\n--- CORROBORATED formulation/add-in candidates (MRP moved) ---")
for r in moved:
    print(f"  [{r['subcat'][:14]:14}] {r['brand'][:14]:14} {r['size']:8} +'{r['token']}'  {r['mrp_without']}→{r['mrp_with']}")
    print(f"       with:    {r['example_with']}")
    print(f"       without: {r['example_without']}")
print(f"\n→ garuda-intel/_variant/formulation_candidates.csv")
