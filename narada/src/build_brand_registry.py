#!/usr/bin/env python3
"""
Narada · Global Brand Registry builder (veda) — CUMULATIVE / merge-based.
The brain never forgets: each run UNIONS new discoveries into the existing registry.
  - new brand/label/platform/subcategory → added
  - already known                        → left as-is (no duplicate)
  - seen before but absent this run       → KEPT (not forgotten)
Each brand carries first_seen / last_seen (SNAPSHOT = location@date) so we know its
history. Per-snapshot COUNTS live under "observations" (location+time data, NOT a
universal fact) — keeping veda's knowledge location-independent.

Out: narada-veda/data/brands.json (cumulative) + narada-veda/brand-registry.md
"""
import json, os
from collections import defaultdict
import subcategories as SC

PLATS = ["blinkit", "instamart", "zepto"]
SNAP = SC.SNAPSHOT
REG_PATH = os.path.join(SC.ROOT, "narada-veda", "data", "brands.json")

# 1. THIS run's observations
seen = defaultdict(lambda: {"platforms": set(), "subcats": set(), "labels": defaultdict(set), "products": 0})
for sub in SC.CONFIG:
    path = os.path.join(SC.out_dir(sub), "normalized.json")
    if not os.path.exists(path):
        continue
    for r in json.load(open(path)):
        b = r.get("norm_brand")
        if not b:
            continue
        e = seen[b]
        e["products"] += 1
        e["subcats"].add(sub)
        if r.get("brand"):
            e["labels"][r["platform"]].add(r["brand"].strip())
            e["platforms"].add(r["platform"])

# 2. load existing cumulative registry
reg = json.load(open(REG_PATH)) if os.path.exists(REG_PATH) else {}
new_brands = 0

# 3. MERGE (union new into existing; untouched brands are simply left alone)
for b, e in seen.items():
    cur = reg.get(b)
    if cur is None:
        cur = {"first_seen": SNAP, "labels": {}, "observations": {}}
        reg[b] = cur
        new_brands += 1
    cur.setdefault("first_seen", SNAP)
    cur["last_seen"] = SNAP
    cur["platforms"] = sorted(set(cur.get("platforms", [])) | e["platforms"])
    cur["subcategories"] = sorted(set(cur.get("subcategories", [])) | e["subcats"])
    lab = cur.get("labels", {})
    for p, labels in e["labels"].items():
        lab[p] = sorted(set(lab.get(p, [])) | labels)[:6]
    cur["labels"] = lab
    cur.setdefault("observations", {})[SNAP] = {"products": e["products"], "subcategories": sorted(e["subcats"])}

json.dump(reg, open(REG_PATH, "w"), indent=2, ensure_ascii=False)

# 4. render human MD from the CUMULATIVE registry (knowledge only — no universal counts)
L = ["# Brand Registry (GLOBAL, cumulative) — every brand Narada has EVER seen",
     "",
     "> Cumulative & merge-based (build_brand_registry.py): new brands are added, known ones",
     "> kept, none forgotten. `first/last_seen` = SNAPSHOT (location@date). Per-snapshot counts",
     "> live in data/brands.json under `observations` (location+time data, NOT universal).",
     "> `brand-aliases.json` = label exceptions; `brand-graph.md` = curated relationships.",
     "",
     f"**{len(reg)} brands known** (｜{new_brands} new this snapshot: {SNAP}).",
     "",
     "| brand | platforms | subcategories | first seen | last seen |",
     "|---|---|---|---|---|"]
for b in sorted(reg, key=lambda b: (-len(reg[b].get("subcategories", [])), b)):
    e = reg[b]
    plats = "".join(p[0].upper() for p in e.get("platforms", []))
    subs = ", ".join(s.replace("-", " ") for s in e.get("subcategories", []))
    L.append(f"| {b} | {plats} | {subs} | {e.get('first_seen','')} | {e.get('last_seen','')} |")
L.append("")
open(os.path.join(SC.ROOT, "narada-veda", "brand-registry.md"), "w").write("\n".join(L))

print(f"Brand registry (cumulative): {len(reg)} brands known | {new_brands} new this snapshot ({SNAP})")
