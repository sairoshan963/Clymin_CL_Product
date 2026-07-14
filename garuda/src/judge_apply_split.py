#!/usr/bin/env python3
"""
Garuda · VERIFY stage — SPLIT apply (Option 2, double-verify by INTERSECTION).
Two judges each SPLIT every held cluster into same-product groups. Two items are
"confirmed same" ONLY if BOTH judges put them in the same group (precision guard).
Connected components of the confirmed-same graph = recovered sub-groups; any sub-group
spanning 2+ platforms is a real match.

Merges these recovered sub-groups with the already-clean certified clusters and writes
<subcat>/_shown_groups.json  = [[ [platform,source_id], ... ], ...]  (each inner list = one shown match)

Run: GARUDA_SUBCAT=energy-drinks python3 judge_apply_split.py <scratch>/split_neutral_X.txt <scratch>/split_adversary_X.txt <scratch>
"""
import json, os, sys, re
from collections import defaultdict
import subcategories as SC

def parse(path):
    res = {}
    if not os.path.exists(path): return res
    for ln in open(path):
        mt = re.match(r"\s*CLUSTER\s+(\d+)\s*:(.*)", ln, re.I)
        if not mt: continue
        groups = []
        for g in re.findall(r"\[([^\]]*)\]", mt.group(2)):
            # normalize: a judge may prefix labels with the cluster number ("1b" vs "b").
            # labels are always ALPHA, so strip any leading digits → both judges align (parse-robustness guard).
            labs = [re.sub(r"^\d+", "", x.strip()) for x in g.split(",") if x.strip()]
            labs = [x for x in labs if x]
            if labs: groups.append(set(labs))
        res[mt.group(1)] = groups
    return res

def pairs(groups):
    s = set()
    for g in groups:
        gl = sorted(g)
        for i in range(len(gl)):
            for j in range(i + 1, len(gl)):
                s.add((gl[i], gl[j]))
    return s

def recover_groups(A, B, splitmap):
    """Intersect two judges' splits → cross-platform sub-groups both agree are the same product."""
    shown = []; recovered = 0
    for cid, labmap in splitmap.items():
        confirmed = pairs(A.get(cid, [])) & pairs(B.get(cid, []))   # BOTH judges agree same
        labels = list(labmap.keys())
        parent = {l: l for l in labels}
        def find(x):
            while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for i, j in confirmed:
            if i in parent and j in parent: parent[find(i)] = find(j)
        comp = defaultdict(list)
        for l in labels: comp[find(l)].append(l)
        for members in comp.values():
            plats = {labmap[l][0] for l in members}
            if len(plats) >= 2:
                shown.append([labmap[l] for l in members]); recovered += 1
    return shown, recovered

if __name__ == "__main__":
    SUB, _ = SC.cfg(); OUT = SC.out_dir(SUB)
    neutral_f, adver_f, SCRATCH = sys.argv[1], sys.argv[2], sys.argv[3]
    splitmap = json.load(open(os.path.join(SCRATCH, f"splitmap_{SUB}.json")))
    A, B = parse(neutral_f), parse(adver_f)
    shown, recovered = recover_groups(A, B, splitmap)

    # merge the already-clean certified clusters
    masters = {m["master_id"]: m for m in json.load(open(os.path.join(OUT, "mapped.json")))}
    cert = set(json.load(open(os.path.join(OUT, "_judge_certified.json")))) if os.path.exists(os.path.join(OUT, "_judge_certified.json")) else set()
    for mid in cert:
        m = masters.get(mid)
        if not m: continue
        grp = [[p, str(e["source_id"])] for p, e in m["matches"].items()]
        grp += [[e["platform"], str(e["source_id"])] for e in m.get("extras", [])]
        shown.append(grp)

    # TWIN/SIZE guard: a shown match must have ≤1 listing per platform (drop same-platform multipack twins).
    from dedupe_shown_twins import clean_group
    import glob as _glob
    rec = {}
    for cf in _glob.glob(os.path.join(OUT, "*_clean.json")):
        plat = os.path.basename(cf).split("_")[0]
        for r in json.load(open(cf)): rec[(plat, str(r.get("source_id")))] = r
    shown = [clean_group(g, rec) for g in shown]
    shown = [g for g in shown if len({m[0] for m in g}) >= 2]   # keep only true cross-app matches

    json.dump(shown, open(os.path.join(OUT, "_shown_groups.json"), "w"))
    print(f"{SUB}: clean clusters={len(cert)} + recovered sub-groups={recovered} = {len(shown)} shown groups")
