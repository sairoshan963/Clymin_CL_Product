#!/usr/bin/env python3
"""Step 1 of the no-hardcode fix: route image-certified PAIRS through union-find → PRODUCTS.
App-count-agnostic: a product = one connected group of listings across 1..N apps (3 today, 4/5 later).
Flags blobs (intra-app duplicates or >3 listings) that need the 2-judge split-verify.
Writes scratchpad/recovered_products.json  →  consumed by the HTML/CSV generators."""
import json, collections

CERT = json.load(open("scratchpad/certified_416.json"))
CANDS = {c["key"]: c for c in json.load(open("scratchpad/candidates_1165.json"))}

# ---- per-listing detail, harvested from the candidate pairs (platform/name/brand/size) ----
INFO = {}
def key_side(k):
    return k.split("__")[0], k.split("__")[1]
for k, c in CANDS.items():
    ka, kb = key_side(k)
    INFO[ka] = dict(platform=c["a"]["platform"], name=c["a"]["name"], brand=c["a"]["brand"], size=c["a"]["size"])
    INFO[kb] = dict(platform=c["b"]["platform"], name=c["b"]["name"], brand=c["b"]["brand"], size=c["b"]["size"])

# ---- union-find (general; knows nothing about "3") ----
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb

edges = []
for k in CERT:
    if k not in CANDS: continue
    ka, kb = key_side(k)
    union(ka, kb); edges.append((ka, kb, CANDS[k]["sim"]))

comps = collections.defaultdict(list)
for n in list(parent):
    comps[find(n)].append(n)
groups = list(comps.values())

# ---- classify ----
def napps(g):    return len({INFO[x]["platform"] for x in g})
def dup(g):      # more than one listing on the same app inside the group
    c = collections.Counter(INFO[x]["platform"] for x in g); return any(v > 1 for v in c.values())
def is_blob(g):  return len(g) > 3 or dup(g)

clean = [g for g in groups if not is_blob(g)]
blobs = [g for g in groups if is_blob(g)]

print(f"certified pairs (edges)         : {len(edges)}")
print(f"distinct recovered PRODUCTS     : {len(groups)}   (union-find over the pairs)")
print(f"  clean products                : {len(clean)}")
print(f"    · 2-app                     : {sum(1 for g in clean if napps(g)==2)}")
print(f"    · 3-app                     : {sum(1 for g in clean if napps(g)==3)}")
print(f"  blobs needing split-verify    : {len(blobs)}   (intra-app dupes or >3 listings)")
print(f"    · listings in blobs         : {sum(len(g) for g in blobs)}")

# ---- write for downstream (mark blobs so the generators/judge can handle them) ----
out = []
for gi, g in enumerate(groups):
    members = [dict(key=x, **INFO[x]) for x in sorted(g, key=lambda x: INFO[x]["platform"])]
    out.append(dict(gid=gi, n_apps=napps(g), n_listings=len(g), blob=is_blob(g), members=members))
json.dump(out, open("scratchpad/recovered_products.json", "w"), indent=1)
print(f"\nwrote scratchpad/recovered_products.json · {len(out)} products ({len(blobs)} flagged blob)")
