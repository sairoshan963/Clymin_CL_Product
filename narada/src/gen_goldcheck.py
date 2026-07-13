#!/usr/bin/env python3
"""
Generate a BLIND gold-check per subcat: candidate pairs with evidence ONLY (no engine verdict),
so a fresh independent labeler can judge same/different without knowing what the engine decided.
Also saves a map (pair -> engine verdict + ids) so we can score afterwards.
Run: NARADA_SUBCAT=cookies python3 gen_goldcheck.py <scratch>
"""
import json, os, sys
import subcategories as SC
SUB,_=SC.cfg(); D=SC.out_dir(SUB); SCRATCH=sys.argv[1]
idx={}
for p in ("blinkit","instamart","zepto"):
    f=f"{D}/{p}_clean.json"
    if os.path.exists(f):
        for r in json.load(open(f)): idx[(p,str(r['source_id']))]=r
masters=[m for m in json.load(open(f"{D}/mapped.json")) if m["n_platforms"]>=2]
shown=json.load(open(f"{D}/_shown_groups.json")) if os.path.exists(f"{D}/_shown_groups.json") else []
# set of source-ids that are in a shown group (engine=SAME within that group)
shown_key={}
for gi,g in enumerate(shown):
    for p,sid in g: shown_key[(p,str(sid))]=gi
def firstpair(items):
    # pick two items on DIFFERENT platforms
    seen={}
    for p,sid in items:
        if p not in seen: seen[p]=(p,str(sid))
        if len(seen)>=2: break
    v=list(seen.values())
    return (v[0],v[1]) if len(v)>=2 else None
def ev(k):
    r=idx.get(k,{}); return f'{k[0]}="{r.get("name","")}" {r.get("pack_text") or r.get("net_weight_g")} MRP{r.get("mrp")} Rs{r.get("price")}'
lines=[]; mp={}
n=0
for m in masters:
    items=[(p,str(e["source_id"])) for p,e in m["matches"].items()]+[(e["platform"],str(e["source_id"])) for e in m.get("extras",[])]
    pr=firstpair(items)
    if not pr: continue
    a,b=pr
    engine = "SAME" if (shown_key.get(a) is not None and shown_key.get(a)==shown_key.get(b)) else "HELD"
    n+=1; mp[str(n)]={"engine":engine,"a":a,"b":b}
    lines.append(f"PAIR {n}: A={ev(a)} | B={ev(b)}")
open(os.path.join(SCRATCH,f"gold_{SUB}.txt"),"w").write("\n".join(lines))
json.dump(mp, open(os.path.join(SCRATCH,f"goldmap_{SUB}.json"),"w"))
print(f"{SUB}: {n} candidate pairs (engine SAME={sum(1 for v in mp.values() if v['engine']=='SAME')}, HELD={sum(1 for v in mp.values() if v['engine']=='HELD')})")
