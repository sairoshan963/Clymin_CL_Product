#!/usr/bin/env python3
"""Fold the split-verify results back into the union-find products → FINAL honest recovered count.
A recovered MATCH must span >=2 apps; single-app subgroups (judges rejected the cross-app link) are dropped.
Writes scratchpad/recovered_final.json for the HTML/CSV generators."""
import json

SPLIT = json.load(open("scratchpad/split_result.json"))          # {gid: [[keys],...]}
products = json.load(open("scratchpad/recovered_products.json"))
INFO = {m["key"]: m for p in products for m in p["members"]}

def napps(keys): return len({INFO[k]["platform"] for k in keys if k in INFO})

final = []
# clean (non-blob) products — all span >=2 apps by construction
for p in products:
    if not p["blob"]:
        final.append({"members": [m["key"] for m in p["members"]], "n_apps": p["n_apps"], "src": "clean"})

# blob subgroups after the 2-judge split — keep only real cross-app (>=2 apps)
dropped_single = 0
for gid, subs in SPLIT.items():
    for sg in subs:
        na = napps(sg)
        if na >= 2:
            final.append({"members": sg, "n_apps": na, "src": "split"})
        else:
            dropped_single += 1

two = sum(1 for f in final if f["n_apps"] == 2)
three = sum(1 for f in final if f["n_apps"] >= 3)
BASE = 564
print("="*60)
print("FINAL image-recovered PRODUCTS (union-find + split-verify)")
print("="*60)
print(f"  recovered products (>=2 apps) : {len(final)}")
print(f"     · 2-app                    : {two}")
print(f"     · 3-app                    : {three}")
print(f"  single-app subgroups dropped  : {dropped_single}  (judges rejected the cross-app link)")
print(f"  BEFORE (rules+judges)         : {BASE}")
print(f"  AFTER  (+image, deduped)      : {BASE+len(final)}")
print(f"  recall lift                   : +{len(final)} ({100*len(final)/BASE:.0f}%)")
# attach detail for downstream
for f in final:
    f["members"] = [INFO[k] for k in f["members"] if k in INFO]
json.dump(final, open("scratchpad/recovered_final.json", "w"), indent=1)
print(f"\nwrote scratchpad/recovered_final.json · {len(final)} products")
