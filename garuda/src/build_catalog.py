#!/usr/bin/env python3
"""
Garuda · Product-Shape Catalog builder (veda) — CUMULATIVE / merge-based.
Learns the RANGE of each product world (flavours, sizes, packs, per-brand range) and
NEVER FORGETS: each run unions new discoveries into the existing catalog. New flavour/
size/pack → added; known → kept; previously-seen but absent today → retained. Per-brand
first_seen/last_seen track history. Also surfaces flavour words seen but not yet in
variant-config (vocab-expansion candidates).

Out: garuda-veda/data/product-shapes.json (cumulative) + garuda-veda/flavours-and-packs.md
"""
import json, os, re
from collections import defaultdict, Counter
import subcategories as SC
import veda

SNAP = SC.SNAPSHOT
CAT = os.path.join(SC.ROOT, "garuda-veda", "data", "product-shapes.json")
FLAV_VOCAB = set(veda.variant_config().get("flavours", []))
STOP = set("""drink drinks juice juices soft water soda sparkling mineral packaged drinking
coffee cold brew iced tea energy sugar zero no added natural tender coconut flavoured flavour
milk pet bottle bottles can cans pack packs of with without instant mix ready to and the for
sports cap premium fruit fruits vegetable vegetables 100 gm gms ml l ltr litre liter kg pcs
pc combo carton value multipack style classic original taste refreshing low calorie calories
health care plus plant fix beverages india""".split())

def sizelabel(ml):
    if ml is None: return "?"
    return f"{ml/1000:g}L" if ml >= 1000 else f"{ml}ml"

# 1. THIS run
brand_seen = defaultdict(lambda: {"sizes": set(), "packs": set(), "flavours": set(), "subcats": set()})
sizes_run, packs_run, cand_run = set(), set(), Counter()
brand_tokens = set()
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    mp = os.path.join(OUT, "mapped.json")
    if not os.path.exists(mp):
        continue
    for m in json.load(open(mp)):
        b = m.get("brand") or "(unknown)"
        ml, pc = m["qty_ml_or_g"], m["pack_count"]
        if ml: brand_seen[b]["sizes"].add(ml); sizes_run.add(ml)
        brand_seen[b]["packs"].add(pc); packs_run.add(pc)
        brand_seen[b]["subcats"].add(sub)
        for t in (m.get("variant") or "").split("+"):
            if t in FLAV_VOCAB: brand_seen[b]["flavours"].add(t)
        brand_tokens.update(re.split(r"[^a-z0-9]+", b.lower()))
    for r in json.load(open(os.path.join(OUT, "normalized.json"))):
        for t in re.split(r"[^a-z0-9]+", (r.get("norm_name") or "").lower()):
            if len(t) < 3 or t.isdigit() or t in STOP or t in brand_tokens or t in FLAV_VOCAB:
                continue
            cand_run[t] += 1

# 2. load existing cumulative catalog
cat = json.load(open(CAT)) if os.path.exists(CAT) else {}
brands = cat.get("brands", {})
new_brands = 0

# 3. MERGE
def union_sorted(existing, add):
    return sorted(set(existing or []) | set(add))

for b, e in brand_seen.items():
    cur = brands.get(b)
    if cur is None:
        cur = {"first_seen": SNAP}
        brands[b] = cur
        new_brands += 1
    cur.setdefault("first_seen", SNAP)
    cur["last_seen"] = SNAP
    cur["sizes_ml"] = union_sorted(cur.get("sizes_ml"), (x for x in e["sizes"] if x))
    cur["packs"] = union_sorted(cur.get("packs"), e["packs"])
    cur["flavours"] = union_sorted(cur.get("flavours"), e["flavours"])
    cur["subcategories"] = union_sorted(cur.get("subcategories"), e["subcats"])

cand_prev = set(cat.get("flavour_candidates_not_in_vocab", []))
cand_now = {w for w, _ in cand_run.most_common(50) if cand_run[w] >= 3}  # top-50, keep it a usable review list
out = {
    "flavours_in_vocab": sorted(FLAV_VOCAB),                               # live vocab (current)
    "sizes_ml_seen": union_sorted(cat.get("sizes_ml_seen"), sizes_run),    # cumulative
    "pack_counts_seen": union_sorted(cat.get("pack_counts_seen"), packs_run),
    "flavour_candidates_not_in_vocab": sorted((cand_prev | cand_now) - FLAV_VOCAB),
    "brands": brands,
}
json.dump(out, open(CAT, "w"), indent=2, ensure_ascii=False)

# 4. render MD from cumulative
L = ["# Flavours, Sizes & Packs — cumulative catalog (GLOBAL)",
     "",
     "> What Garuda has EVER seen (merge-based, never forgets). New sizes/flavours/packs are",
     "> unioned in each run. build_catalog.py. Counts are NOT stored here (location+time data).",
     "",
     "## Sizes (ml) ever seen",
     "  " + ", ".join(sizelabel(s) for s in out["sizes_ml_seen"]),
     "",
     "## Pack counts ever seen",
     "  " + ", ".join(f"x{p}" for p in out["pack_counts_seen"]),
     "",
     "## Flavours RECOGNISED (variant-config vocab)",
     "  " + ", ".join(out["flavours_in_vocab"]),
     "",
     "## ⚠️ Flavour candidates seen in names, NOT yet in vocab (review to add)",
     "  " + (", ".join(out["flavour_candidates_not_in_vocab"]) or "—"),
     "",
     "## Per-brand product range (cumulative; brands with widest size range first)",
     "| brand | sizes | packs | flavours | first seen | last seen |",
     "|---|---|---|---|---|---|"]
for b in sorted(brands, key=lambda b: -len(brands[b].get("sizes_ml", []))):
    e = brands[b]
    szs = ", ".join(sizelabel(s) for s in e.get("sizes_ml", [])[:8])
    pks = ", ".join(f"x{p}" for p in e.get("packs", []))
    fls = ", ".join(e.get("flavours", [])) or "—"
    L.append(f"| {b} | {szs} | {pks} | {fls} | {e.get('first_seen','')} | {e.get('last_seen','')} |")
L.append("")
open(os.path.join(SC.ROOT, "garuda-veda", "flavours-and-packs.md"), "w").write("\n".join(L))

print(f"Catalog (cumulative): {len(brands)} brands | {new_brands} new this snapshot ({SNAP})")
print(f"  sizes ever: {len(out['sizes_ml_seen'])} | packs: {out['pack_counts_seen']}")
print(f"  vocab flavours: {len(out['flavours_in_vocab'])} | candidates: {len(out['flavour_candidates_not_in_vocab'])}")
