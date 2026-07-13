#!/usr/bin/env python3
"""
Narada · Vision scaffold (plug-in-ready) — the setup for picture-to-picture checking.
Gathers every HELD cross-platform pair (needs_review = recall candidates) and packages
their TWO product images, ready for a vision model to judge "same product?".
The vision call itself is a STUB (ask_vision) — plug a model in later. Free to run.

Out: narada-intel/_vision/candidates.csv  (pair · imgA · imgB · names · prices · why-held)
"""
import json, os, csv
import subcategories as SC

OUTDIR = os.path.join(SC.ROOT, "narada-intel", "_vision"); os.makedirs(OUTDIR, exist_ok=True)

def img_url(platform, ref):
    if not ref: return ""
    ref = str(ref)
    if platform == "blinkit":   return ref if ref.startswith("http") else ""
    if platform == "instamart": return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""

def ask_vision(imgA, imgB):
    """STUB — plug a vision model here (returns 'same' / 'different' / 'unsure')."""
    return "PENDING_VISION"

rows = []
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    nr = os.path.join(OUT, "needs_review.csv")
    mp = os.path.join(OUT, "mapped.json")
    if not (os.path.exists(nr) and os.path.exists(mp)):
        continue
    held = {r["master_id"]: r.get("reason", "") for r in csv.DictReader(open(nr))}
    IMG = {}
    for p in ("blinkit", "instamart", "zepto"):
        try:
            for r in json.load(open(os.path.join(OUT, f"{p}_clean.json"))):
                IMG[(p, str(r["source_id"]))] = img_url(p, r.get("image_url"))
        except FileNotFoundError:
            pass
    for m in json.load(open(mp)):
        if m["master_id"] not in held or m["n_platforms"] < 2:
            continue
        plats = list(m["matches"].items())
        (pa, ea), (pb, eb) = plats[0], plats[1]
        ia = IMG.get((pa, str(ea["source_id"])), ""); ib = IMG.get((pb, str(eb["source_id"])), "")
        if not (ia and ib):
            continue
        reason = held[m["master_id"]]
        # recall-candidate = held NOT for an explicit "different" reason
        kind = "recoverable?" if ("not ai-certified" in reason.lower() or "price" in reason.lower() or "₹" in reason.lower()) else "likely-different"
        rows.append([sub, m["master_id"], f"{m['qty_ml_or_g']}x{m['pack_count']}",
                     pa, ea.get("price"), (ea.get("name") or "")[:34],
                     pb, eb.get("price"), (eb.get("name") or "")[:34],
                     kind, reason[:50], ia, ib, ask_vision(ia, ib)])

with open(os.path.join(OUTDIR, "candidates.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["subcat","master_id","size","platA","priceA","nameA","platB","priceB","nameB",
                "kind","why_held","imgA","imgB","vision_verdict"])
    w.writerows(rows)

rec = sum(1 for r in rows if r[9] == "recoverable?")
print(f"vision scaffold: {len(rows)} held pairs with both images | ~{rec} recall-candidates")
print(f"→ narada-intel/_vision/candidates.csv")
