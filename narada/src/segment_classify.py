#!/usr/bin/env python3
"""
GENERAL SEGMENT CLASSIFIER (reusable for ANY category — replaces the chips-only _classify_chips_wafers.py).
Assigns each product a fine SEGMENT type (cold-coffee, kombucha, potato-chips, marie…) that UC1/UC10/Pack-size
group rivals within. Follows the project's stage → AI-hook → apply pattern (AI is a hook, run as an agent).

  --stage : gather this category's products (id + name + subcat) → _seg_classify_input.json
            [ AI HOOK: an agent reads that file and assigns each row a "type" (+ short "note"),
              writing _seg_classify_verdicts.json = [{"id","type","note"}] ]
  --apply : read the verdicts → write per-subcategory _segments_<subcat>.json  (id, type, note)

After --apply, run size_strategy.py + build the family map, then the use cases. See preflight.py for readiness.
Run: NARADA_CATEGORY=<cat> python3 segment_classify.py --stage   (then AI hook, then)  --apply
"""
import os, sys, json
from collections import defaultdict
from uc_common import load_all
import subcategories as SC

ctx = load_all(); CAT = ctx["category"]; CATDIR = ctx["catdir"]
IN = os.path.join(CATDIR, "_seg_classify_input.json")
VERD = os.path.join(CATDIR, "_seg_classify_verdicts.json")

def stage():
    rows = [{"id": p["cly_id"], "subcat": p["subcategory"], "name": p["product"]}
            for p in ctx["products"] if p.get("product")]
    json.dump(rows, open(IN, "w"), indent=1, ensure_ascii=False)
    print(f"[{CAT}] staged {len(rows)} products → {IN}")
    print("   NEXT: run an AI agent to classify each into a fine segment 'type' (+ 'note'),")
    print(f"         writing [{{'id','type','note'}}] to {VERD}, then re-run with --apply.")

def apply():
    if not os.path.exists(VERD):
        raise SystemExit(f"❌ no {VERD} — run --stage, then the AI classification hook, first.")
    verd = {v["id"]: v for v in json.load(open(VERD))}
    subcat = {p["cly_id"]: p["subcategory"] for p in ctx["products"]}
    by_sub = defaultdict(list)
    missing = 0
    for cid, sub in subcat.items():
        v = verd.get(cid)
        if not v:
            missing += 1; continue
        by_sub[sub].append({"id": cid, "type": v.get("type", "other"), "note": v.get("note", "")})
    for sub, items in by_sub.items():
        json.dump(items, open(os.path.join(CATDIR, f"_segments_{sub}.json"), "w"), indent=1, ensure_ascii=False)
    print(f"[{CAT}] wrote _segments for {len(by_sub)} subcats · {sum(len(v) for v in by_sub.values())} products classified"
          + (f" · ⚠️ {missing} products had NO verdict (left unsegmented)" if missing else ""))

if __name__ == "__main__":
    if "--apply" in sys.argv: apply()
    elif "--stage" in sys.argv: stage()
    else: print("usage: NARADA_CATEGORY=<cat> python3 segment_classify.py --stage | --apply")
