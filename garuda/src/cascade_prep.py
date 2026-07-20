#!/usr/bin/env python3
"""
Garuda · Stage 5 (HELD GATE) — part 1 of 3: PREP the cascade queue.

Gathers every HELD case for a subcategory into ONE queue for the 3-check cascade:
  • _review_queue.json  — stage-4 judge disagreements (neutral vs adversarial split)
  • _review_pairs.json  — mapper plausible-unverified counterparts ("can't safely claim single" holds)

Each block carries both display names, pack/size, WHY it's held, and the two real PHOTO urls
(so the vision check can read the packs). Writes:
  <scratch>/cascade_<subcat>.txt       — numbered held pairs for the 3 checks
  <scratch>/cascade_map_<subcat>.json  — {index: {"a":..., "b":..., "why":..., "photo_a":..., "photo_b":...}}

Run:  GARUDA_SUBCAT=soft-drinks python3 cascade_prep.py <scratch>
"""
import json, os, sys
import subcategories as SC

SUB, C = SC.cfg()
OUT = SC.out_dir(SUB)
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else OUT

idx = {}
for p in ("blinkit", "instamart", "zepto"):
    f = os.path.join(OUT, f"{p}_clean.json")
    if os.path.exists(f):
        for r in json.load(open(f)):
            idx[(p, str(r["source_id"]))] = r


def img_url(platform, ref):
    if not ref:
        return None
    ref = str(ref)
    if ref.startswith("http"):
        return ref
    if platform == "instamart":
        return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":
        return "https://cdn.zeptonow.com/production/" + ref
    return None


def side(x):
    r = idx.get((x["platform"], str(x["source_id"])), {})
    name = r.get("name") or x.get("name") or ""
    pack = r.get("pack_text") or r.get("net_weight_g") or x.get("qty_ml_or_g")
    photo = img_url(x["platform"], r.get("image_url"))
    return name, pack, r.get("mrp"), r.get("price"), photo


lines, mp = [], {}
i = 0


def add(a, b, why):
    global i
    i += 1
    na, pka, mra, pra, pa = side(a)
    nb, pkb, mrb, prb, pb = side(b)
    mp[str(i)] = {"a": {"platform": a["platform"], "source_id": a["source_id"]},
                  "b": {"platform": b["platform"], "source_id": b["source_id"]},
                  "why": why, "photo_a": pa, "photo_b": pb}
    lines.append(
        f'HELD {i} [{why}]: {a["platform"]}="{na}" {pka}, MRP {mra}, ₹{pra} | '
        f'{b["platform"]}="{nb}" {pkb}, MRP {mrb}, ₹{prb}'
        f'\n    PHOTO_A({a["platform"]}): {pa}\n    PHOTO_B({b["platform"]}): {pb}')


# source 1: mapper plausible-unverified counterparts
rp = os.path.join(OUT, "_review_pairs.json")
for c in (json.load(open(rp)) if os.path.exists(rp) else []):
    add(c["a"], c["b"], "plausible-unverified (blocks single)")

# source 2: stage-4 judge disagreements (only the IMAGE-origin ones carry a/b directly)
rq = os.path.join(OUT, "_review_queue.json")
for c in (json.load(open(rq)) if os.path.exists(rq) else []):
    ref = c.get("ref")
    if isinstance(ref, dict) and "a" in ref and "b" in ref:
        add(ref["a"], ref["b"], f'judge-split (neutral={c.get("neutral")} adversary={c.get("adversary")})')

os.makedirs(SCRATCH, exist_ok=True)
open(os.path.join(SCRATCH, f"cascade_{SUB}.txt"), "w").write("\n".join(lines))
json.dump(mp, open(os.path.join(SCRATCH, f"cascade_map_{SUB}.json"), "w"), indent=2)
print(f"{SUB}: {len(mp)} held cases → cascade_{SUB}.txt")
