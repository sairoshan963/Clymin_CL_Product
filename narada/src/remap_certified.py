#!/usr/bin/env python3
"""
Narada · Certified-set remapper (survives re-clustering).
Certification is pinned to CLY ids, but re-clustering (e.g. adding flavours) changes
ids. Products' source_ids are STABLE, so we identify a certified match by its member
source_ids and re-find it after re-clustering.

  capture : read verified.csv + current mapped.json → save {subcat:{old_id:[source_ids]}}
  apply   : read saved membership + NEW mapped.json → find new master by source_id overlap
            → write narada-intel/<sub>/_certified.json (new ids) + report drops/splits

Usage: python3 narada/src/remap_certified.py capture|apply
"""
import json, os, sys, csv
import subcategories as SC

MODE = sys.argv[1] if len(sys.argv) > 1 else "capture"
SNAP = os.path.join(SC.ROOT, "narada", "src", "_cert_members.json")

def members(m):
    return sorted(str(e["source_id"]) for e in m["matches"].values())

if MODE == "capture":
    snap = {}
    for sub in SC.CONFIG:
        OUT = SC.out_dir(sub)
        vp = os.path.join(OUT, "verified.csv")
        mp = os.path.join(OUT, "mapped.json")
        if not (os.path.exists(vp) and os.path.exists(mp)):
            continue
        cert = {r["master_id"] for r in csv.DictReader(open(vp))}
        by_id = {m["master_id"]: members(m) for m in json.load(open(mp))}
        snap[sub] = {mid: by_id[mid] for mid in cert if mid in by_id}
    json.dump(snap, open(SNAP, "w"), indent=2)
    total = sum(len(v) for v in snap.values())
    print(f"captured {total} certified matches' source-id membership → _cert_members.json")

elif MODE == "apply":
    snap = json.load(open(SNAP))
    report = {"remapped": 0, "dropped": []}
    for sub in SC.CONFIG:
        OUT = SC.out_dir(sub)
        mp = os.path.join(OUT, "mapped.json")
        if sub not in snap or not os.path.exists(mp):
            continue
        newm = json.load(open(mp))
        # source_id -> new master (only n>=2 masters are certifiable)
        sid_to_master = {}
        for m in newm:
            if m["n_platforms"] >= 2:
                for sid in members(m):
                    sid_to_master[sid] = m["master_id"]
        new_cert = set()
        for old_id, sids in snap[sub].items():
            hits = [sid_to_master[s] for s in sids if s in sid_to_master]
            if not hits:
                report["dropped"].append(f"{sub}/{old_id} (members no longer a 2+ match)")
                continue
            # majority vote: the new master holding most of the old members
            best = max(set(hits), key=hits.count)
            new_cert.add(best)
            report["remapped"] += 1
        json.dump(sorted(new_cert), open(os.path.join(OUT, "_certified.json"), "w"), indent=2)
    print(f"remapped {report['remapped']} certified matches to new ids")
    if report["dropped"]:
        print(f"DROPPED {len(report['dropped'])} (split by new flavour distinction — review):")
        for d in report["dropped"]:
            print("  -", d)
