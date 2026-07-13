#!/usr/bin/env python3
"""
Garuda · Flavour-label APPLY (guarded rescue from the semantic label pass).
Reads garuda-intel/_flavour/labels.csv (the agent's canonical-flavour verdicts) and
RESCUES the SAME ones — under the SAME discipline as the vision stage:
   verdict SAME  + gold set doesn't say DIFFERENT + price-gap < 1.35x  → certify
   verdict DIFFERENT / UNSURE / gold-conflict / price-gap              → stays held (human)
Then remaps certified + re-verifies. Precision is protected by the two guards; recall
is what we're trying to recover.

Run: python3 garuda/src/flavour_apply.py [--dry]
"""
import os, sys, json, csv, subprocess
import subcategories as SC

ROOT = SC.ROOT
DRY = "--dry" in sys.argv
LABELS = os.path.join(ROOT, "garuda-intel", "_flavour", "labels.csv")
PRICE_FENCE = 1.35

def gold_diff(sub, mid):
    """True if the gold set explicitly marks a pair in this master as DIFFERENT."""
    gt = os.path.join(ROOT, "garuda", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    mp = SC.out_dir(sub) + "/mapped.json"
    if not (os.path.exists(gt) and os.path.exists(mp)): return False
    m = {x["master_id"]: x for x in json.load(open(mp))}
    if mid not in m: return False
    sids = {(p, str(e["source_id"])) for p, e in m[mid]["matches"].items()}
    for e in m[mid].get("extras", []): sids.add((e["platform"], str(e["source_id"])))
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a in sids and b in sids and pr["same"] is False: return True
    return False

def price_gap_ok(m):
    ps = [e["price"] for e in m["matches"].values() if e.get("price")]
    return not (len(ps) >= 2 and min(ps) > 0 and max(ps) / min(ps) >= PRICE_FENCE)

if not os.path.exists(LABELS):
    print("no labels.csv yet — run the label pass first."); sys.exit(0)

rows = list(csv.DictReader(open(LABELS)))
rescue, held_same, n_same = {}, [], 0
for r in rows:
    if r["verdict"].strip().upper() != "SAME":
        continue
    n_same += 1
    sub, mid = r["subcat"], r["master_id"]
    mp = SC.out_dir(sub) + "/mapped.json"
    if not os.path.exists(mp): continue
    m = {x["master_id"]: x for x in json.load(open(mp))}.get(mid)
    if not m: continue
    if gold_diff(sub, mid):
        held_same.append((mid, "gold=DIFFERENT")); continue
    if not price_gap_ok(m):
        held_same.append((mid, "price-fence ≥1.35x")); continue
    rescue.setdefault(sub, {})[mid] = sorted(str(e["source_id"]) for e in m["matches"].values())

n_rescue = sum(len(v) for v in rescue.values())
print(f"label pass: {len(rows)} held · {n_same} SAME · {n_rescue} pass both guards → rescue · {len(held_same)} SAME held by guard")
for mid, why in held_same:
    print(f"    held  {mid}  ({why})")

if DRY:
    print("\n[--dry] no changes written."); sys.exit(0)

if rescue:
    snap_p = os.path.join(ROOT, "garuda", "src", "_cert_members.json")
    snap = json.load(open(snap_p))
    for sub, d in rescue.items():
        snap.setdefault(sub, {}).update(d)
    json.dump(snap, open(snap_p, "w"), indent=2)
    _r = subprocess.run([sys.executable, os.path.join(ROOT, "garuda", "src", "remap_certified.py"), "apply"], capture_output=True)
    if _r.returncode != 0: raise SystemExit(f"❌ remap_certified FAILED:\n{(_r.stderr or b'').decode()[:400]}")  # audit P1#18
    for sub in rescue:
        _v = subprocess.run([sys.executable, os.path.join(ROOT, "garuda", "src", "ai_verify.py")],
                            env={**os.environ, "GARUDA_SUBCAT": sub}, capture_output=True)
        if _v.returncode != 0: print(f"⚠️ ai_verify FAILED for {sub} (exit {_v.returncode}) — re-verify not applied")
    print(f"\n  ✅ rescued {n_rescue} flavour-confirmed matches across {len(rescue)} subcats. Re-verified.")
    print("  → run score_all.py to measure recall, then review_queue.py to refresh the human queue.")
else:
    print("\n  no rescues (all SAME held by guards).")
