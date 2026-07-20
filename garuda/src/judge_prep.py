#!/usr/bin/env python3
"""
Garuda · VERIFY stage (stage 4) — part 1 of 3: PREP the judge queue.

ONE queue, two ORIGINS (each pair is judged by how it was found — see MATCHING_ARCHITECTURE_v2.md):
  • TEXT  — cross-platform masters the mapper already merged (name matched + 7 gates).
            The judge CONFIRMS the merge.  Verdict SAME → stays certified.
  • IMAGE — brand-bridged candidates from stage 3 (_image_candidates.json): 7 gates passed but the
            brand-STRING disagreed; only the photos/brand-ticket bridged them. NOT yet merged.
            Verdict SAME → a NEW merge.  (Task 2 attaches the real photos so a vision judge can SEE them.)

The AI-judge (agents/match-judge-agent.md) reads ONLY this evidence — no bias from ids/confidence.

Writes:
  <scratch>/judge_<subcat>.txt        — numbered pairs (paste into / read by the judge)
  <scratch>/judge_map_<subcat>.json   — {index: {"origin": TEXT|IMAGE, "ref": ...}}  (verdicts map back)

Run:  GARUDA_SUBCAT=soft-drinks python3 judge_prep.py <scratch_dir>
"""
import json, os, sys
import subcategories as SC

SUB, C = SC.cfg()
OUT = SC.out_dir(SUB)
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else OUT
IMAGE_ONLY = os.environ.get("GARUDA_IMAGE_ONLY") == "1"   # measure the image add-on only (text baseline already verified)

# index raw clean records → full evidence (pack/mrp/price/image) per (platform, source_id)
idx = {}
for p in ("blinkit", "instamart", "zepto"):
    f = os.path.join(OUT, f"{p}_clean.json")
    if os.path.exists(f):
        for r in json.load(open(f)):
            idx[(p, str(r["source_id"]))] = r


def _evi(platform, name, pack, mrp, price):
    return f'{platform}="{name}" {pack}, MRP {mrp}, ₹{price}'


def img_url(platform, ref):
    """Full image URL from a clean-record image_url ref (same logic as embed_listings.py)."""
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


def _photo(x):
    r = idx.get((x["platform"], str(x["source_id"])), {})
    return img_url(x["platform"], r.get("image_url"))


lines, mp = [], {}
i = 0

# --- ORIGIN 1: TEXT — masters the mapper already merged (2+ platforms) ---
# TIERING (token discipline): rules-certain merges (auto-tier, conf ≥0.90) are certified WITHOUT a
# judge — rules do the bulk free. Only the UNCERTAIN sliver (agent/human tier) is queued for judging.
masters = [m for m in json.load(open(os.path.join(OUT, "mapped.json"))) if m["n_platforms"] >= 2]
auto_certified = []   # conf ≥0.90 → certified by rules, no judge spent
for m in masters:
    if (m.get("confidence") or 0) >= 0.90 and m.get("review_status") == "auto":
        auto_certified.append(m["master_id"])
        continue
    if IMAGE_ONLY:      # measuring the image add-on only → text-sliver stays as the accepted baseline
        continue
    i += 1
    mp[str(i)] = {"origin": "TEXT", "ref": m["master_id"]}
    sides = []
    for p, e in m["matches"].items():
        r = idx.get((p, str(e["source_id"])), {})
        sides.append(_evi(p, r.get("name") or e.get("name"),
                          r.get("pack_text") or r.get("net_weight_g"),
                          e.get("mrp") or r.get("mrp"), e.get("price")))
    for e in m.get("extras", []):
        r = idx.get((e["platform"], str(e["source_id"])), {})
        sides.append(_evi(e["platform"], r.get("name"),
                          r.get("pack_text") or r.get("net_weight_g"), r.get("mrp"), r.get("price")))
    lines.append(f"PAIR {i} [TEXT]: " + " | ".join(sides))

# --- ORIGIN 2: IMAGE — brand-bridged candidates from stage 3 (NOT yet merged) ---
img_path = os.path.join(OUT, "_image_candidates.json")
img_cands = json.load(open(img_path)) if os.path.exists(img_path) else []
for c in img_cands:
    i += 1
    a, b = c["a"], c["b"]
    pa, pb = _photo(a), _photo(b)
    mp[str(i)] = {"origin": "IMAGE", "ref": {"a": {"platform": a["platform"], "source_id": a["source_id"]},
                                             "b": {"platform": b["platform"], "source_id": b["source_id"]},
                                             "img_sim": c.get("img_sim"),
                                             "photo_a": pa, "photo_b": pb}}
    sides = []
    for x in (a, b):
        r = idx.get((x["platform"], str(x["source_id"])), {})
        sides.append(_evi(x["platform"], r.get("name") or x.get("name"),
                          r.get("pack_text") or r.get("net_weight_g") or x.get("qty_ml_or_g"),
                          r.get("mrp"), r.get("price")))
    # cosine is ROUTING metadata only (never headline evidence); the VISION judge decides from the PHOTOS
    lines.append(f"PAIR {i} [IMAGE img-sim={c.get('img_sim')}]: " + " | ".join(sides)
                 + f"\n    PHOTO_A({a['platform']}): {pa}\n    PHOTO_B({b['platform']}): {pb}")

os.makedirs(SCRATCH, exist_ok=True)
open(os.path.join(SCRATCH, f"judge_{SUB}.txt"), "w").write("\n".join(lines))
json.dump(mp, open(os.path.join(SCRATCH, f"judge_map_{SUB}.json"), "w"), indent=2)
json.dump(auto_certified, open(os.path.join(OUT, "_auto_certified.json"), "w"), indent=2)
n_text = sum(1 for v in mp.values() if v["origin"] == "TEXT")
n_img = sum(1 for v in mp.values() if v["origin"] == "IMAGE")
print(f"{SUB}: {len(masters)} text-masters → auto-certified(≥0.90)={len(auto_certified)} (no judge) · "
      f"queued={len(mp)} (TEXT-sliver={n_text} · IMAGE={n_img}) → judge_{SUB}.txt")
