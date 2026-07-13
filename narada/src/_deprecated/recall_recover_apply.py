#!/usr/bin/env python3
"""
RECALL-RECOVERY apply — attach AI-CONFIRMED same-product listings to their shown group.
Reads _recall_confirmed.json (AI double-verified), adds each [app, source_id] to the matching
group in _shown_groups.json so the recovered in-stock price flows into UC1/UC2/UC4/UC5/UC11.
Backs up the original first. Run: NARADA_CATEGORY=biscuits python3 recall_recover_apply.py
"""
import json, os
import subcategories as SC

CATEGORY = os.environ.get("NARADA_CATEGORY", "biscuits")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
CATDIR = os.path.join(SC.ROOT, "narada-intel", CATEGORY)
conf_path = os.path.join(CATDIR, "_recall_confirmed.json")
confirmed = json.load(open(conf_path)) if os.path.exists(conf_path) else []

# group confirmed attaches by subcategory is not stored; match by group_ref across all subs
def key(pairs): return frozenset((p, str(s)) for p, s in pairs)
attached = 0; missed = 0
for sub in SUBS:
    D = SC.out_dir(sub)
    sgp = os.path.join(D, "_shown_groups.json")
    if not os.path.exists(sgp): continue
    groups = json.load(open(sgp))
    # backup once
    bak = os.path.join(D, "_shown_groups.pre_recall.json")
    if not os.path.exists(bak): json.dump(groups, open(bak, "w"))
    changed = False
    for c in confirmed:
        ref = key(c["group_ref"]); add = [c["app"], str(c["source_id"])]
        for g in groups:
            gk = key(g)
            if ref <= gk:                                   # group contains the referenced members
                if (c["app"], str(c["source_id"])) not in gk:
                    g.append(add); attached += 1; changed = True
                break
    if changed:
        json.dump(groups, open(sgp, "w"))
print(f"[{CATEGORY}] recall-apply: attached {attached} recovered listings into shown groups ({len(confirmed)} confirmed)")
