#!/usr/bin/env python3
"""
RECALL-RECOVERY prep v2 (fixes the matching recall gap the audit found).
The dropped listing (Blinkit Marie Gold 1kg @109) is in the RAW scrape but never joined any shown
group -> so we scan RAW clean.json for UNMATCHED, in-stock listings on the apps a shown product is
MISSING, that share the product's size + name tokens. An AI judge confirms before we attach (precision-first).
Output: narada-intel/<category>/_recall_candidates.json  (list of {group, candidate} to verify)
Run: NARADA_CATEGORY=biscuits python3 recall_recover_prep.py
"""
import json, os, re
import subcategories as SC

CATEGORY = os.environ.get("NARADA_CATEGORY", "biscuits")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
CATDIR = os.path.join(SC.ROOT, "narada-intel", CATEGORY)
PLATS = ("blinkit", "instamart", "zepto")
STOP = {"biscuits","biscuit","pack","family","combo","buy","get","free","the","and","with","of","soft","drink",
        "juice","water","cookies","cookie","namkeen","chips","gm","pcs","pc","plain","natural","fresh"}
def toks(s):
    return {w for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) >= 3 and w not in STOP}

cands = []
for sub in SUBS:
    D = SC.out_dir(sub)
    sg = os.path.join(D, "_shown_groups.json")
    if not os.path.exists(sg): continue
    idx = {}; norm = {}
    for p in PLATS:
        f = os.path.join(D, f"{p}_clean.json")
        if os.path.exists(f):
            for r in json.load(open(f)): idx[(p, str(r["source_id"]))] = r
    nf = os.path.join(D, "normalized.json")
    if os.path.exists(nf):
        for r in json.load(open(nf)): norm[(r["platform"], str(r["source_id"]))] = r
    groups = json.load(open(sg))
    used = {(p, str(sid)) for g in groups for p, sid in g}

    for g in groups:
        recs = [(p, str(sid)) for p, sid in g]
        gapps = {p for p, _ in recs}
        missing = [p for p in PLATS if p not in gapps]
        if not missing: continue
        # match on TOTAL size (unit × pack_count) + same pack_count, so a 3-pack never attaches to a single
        # (audit #2: recall attached an un-expanded ×3 listing to a single-pack group → 3× price inflation).
        def _total(k):
            n = norm.get(k, {}); qq = n.get("qty_ml_or_g"); pc = n.get("pack_count") or 1
            return qq * pc if qq else None
        gtotal = next((_total(k) for k in recs if _total(k)), None)
        gpc = next((norm.get(k, {}).get("pack_count") or 1 for k in recs if norm.get(k, {}).get("qty_ml_or_g")), 1)
        gflav = next((norm.get(k, {}).get("flavour") for k in recs if norm.get(k, {}).get("flavour")), None)
        gtok = set().union(*[toks(idx.get(k, {}).get("name")) for k in recs]) if recs else set()
        gname = next((idx.get(k, {}).get("name") for k in recs if idx.get(k, {}).get("name")), "")
        if not gtotal or len(gtok) < 1: continue
        for p in missing:
            for (cp, csid), r in idx.items():
                if cp != p or (cp, csid) in used: continue
                if not r.get("in_stock") or not r.get("price"): continue
                ctotal = _total((cp, csid)); cpc = norm.get((cp, csid), {}).get("pack_count") or 1
                if not ctotal or abs(ctotal - gtotal) / max(ctotal, gtotal) > 0.1: continue   # ~same TOTAL size
                if cpc != gpc: continue                                                        # same pack count
                shared = gtok & toks(r.get("name"))
                if len(shared) >= 2:
                    cands.append({
                        "subcategory": sub, "size": gsize, "flavour": gflav, "shared": sorted(shared),
                        "group_name": gname[:60], "group_apps": sorted(gapps),
                        "group_ref": [[pp, ss] for pp, ss in recs],
                        "candidate": {"app": cp, "source_id": csid, "name": r.get("name"),
                                      "price": r.get("price"), "size": csize},
                    })
                    used.add((cp, csid))   # don't offer the same listing twice

json.dump(cands, open(os.path.join(CATDIR, "_recall_candidates.json"), "w"), indent=1, ensure_ascii=False)
print(f"[{CATEGORY}] recall-candidates: {len(cands)} unmatched in-stock listings to attach (AI-verify first)")
for c in cands[:12]:
    print(f"    +{c['candidate']['app']:9} '{c['candidate']['name'][:34]}' ₹{c['candidate']['price']} → group '{c['group_name'][:30]}' [{'+'.join(c['group_apps'])}] (shared {'+'.join(c['shared'][:3])})")
