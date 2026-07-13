#!/usr/bin/env python3
"""
⚠️ EXPERIMENTAL / NOT WIRED INTO THE PIPELINE — negative result (Decision D-030).
pHash+colour was tested on soft-drinks and FAILED for catalog images (all "bottle on
white" → false positives Fanta≈Sprite; real matches use different pack-shots → missed).
Kept only as a documented experiment. Real image matching = vision-AI on hard cases.

Garuda · Image signal (perceptual hash) — pure Pillow, no external deps.
Adds a VISUAL matching signal: if two platforms show the same product photo, that's
near-certain the same product. Uses dHash (difference hash, robust to resize/compression).
Hashes are CACHED to disk (per platform:source_id) so re-runs only fetch NEW images.

Run as a probe: GARUDA_SUBCAT=soft-drinks python3 garuda/src/image_signal.py
  → reports how many certified matches are image-confirmed, and how many CROSS-PLATFORM
    near-duplicate images exist that we did NOT match (recovery candidates).
"""
import json, os, io, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import subcategories as SC

CACHE = os.path.join(SC.ROOT, "garuda-intel", "_imghash_cache.json")
_cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def img_url(platform, ref):
    if not ref: return None
    ref = str(ref)
    if platform == "blinkit":   return ref if ref.startswith("http") else None
    if platform == "instamart": return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return None

def dhash(img, size=8):
    """64-bit difference hash (pure Pillow)."""
    g = img.convert("L").resize((size + 1, size), Image.LANCZOS)
    px = list(g.getdata())
    h = 0
    for r in range(size):
        row = px[r * (size + 1):(r + 1) * (size + 1)]
        for c in range(size):
            h = (h << 1) | (1 if row[c] > row[c + 1] else 0)
    return h

def color_sig(img, n=4):
    """Coarse colour signature: n×n grid of average RGB → 3*n*n ints. Captures Coke-silver vs Sprite-green."""
    s = img.convert("RGB").resize((n, n), Image.LANCZOS)
    return [v for px in s.getdata() for v in px]

def hamming(a, b):
    return bin(a ^ b).count("1")

def color_dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)   # mean abs per channel

def _fetch_hash(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=15).read()
        im = Image.open(io.BytesIO(data))
        return {"d": dhash(im), "c": color_sig(im)}
    except Exception:
        return None

def hashes_for(records):
    """records: list of (key, platform, image_ref). Returns {key: hash int}. Cached."""
    todo = {}
    for key, plat, ref in records:
        if key in _cache:
            continue
        u = img_url(plat, ref)
        if u:
            todo[key] = u
    if todo:
        with ThreadPoolExecutor(max_workers=16) as ex:
            results = dict(zip(todo, ex.map(_fetch_hash, todo.values())))
        for key, h in results.items():
            _cache[key] = h            # may be None (failed/no image) — cache the miss too
        json.dump(_cache, open(CACHE, "w"))
    return {k: _cache.get(k) for k, _, _ in records if _cache.get(k) is not None}

# ---------------- probe mode ----------------
if __name__ == "__main__":
    TARGET, _ = SC.cfg()
    OUT = SC.out_dir(TARGET)
    PLATS = ["blinkit", "instamart", "zepto"]
    lookup = {}
    recs = []
    for p in PLATS:
        try:
            rows = json.load(open(os.path.join(OUT, f"{p}_clean.json")))
        except FileNotFoundError:
            rows = []
        for r in rows:
            key = f"{p}:{r['source_id']}"
            lookup[key] = r
            recs.append((key, p, r.get("image_url")))
    print(f"{TARGET}: hashing {len(recs)} product images (cached reused)...")
    H = hashes_for(recs)
    print(f"  got {len(H)} usable hashes")

    masters = json.load(open(os.path.join(OUT, "mapped.json")))
    import csv
    cert = {r["master_id"] for r in csv.DictReader(open(os.path.join(OUT, "verified.csv")))} \
        if os.path.exists(os.path.join(OUT, "verified.csv")) else set()
    DTH, CTH = 12, 22   # structure hamming <=12 AND colour mean-abs <=22 → same image

    def same_img(x, y):
        return hamming(x["d"], y["d"]) <= DTH and color_dist(x["c"], y["c"]) <= CTH

    # A) certified matches: do their platform images agree (structure + colour)?
    confirmed = weak = 0
    for m in masters:
        if m["master_id"] not in cert: continue
        keys = [f"{p}:{e['source_id']}" for p, e in m["matches"].items()]
        hs = [H[k] for k in keys if k in H]
        if len(hs) >= 2:
            ok = any(same_img(hs[i], hs[j]) for i in range(len(hs)) for j in range(i + 1, len(hs)))
            confirmed += ok; weak += (not ok)
    print(f"\n  CERTIFIED image-check: {confirmed} image-CONFIRMED | {weak} images differ")

    # B) cross-platform image-identical pairs NOT currently matched → recovery candidates
    by_plat = {p: [] for p in PLATS}
    for k, h in H.items():
        by_plat[k.split(":")[0]].append((k, h))
    matched = set()
    for m in masters:
        ks = [f"{p}:{e['source_id']}" for p, e in m["matches"].items()]
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                matched.add(frozenset((ks[i], ks[j])))
    recov = []
    for a in range(len(PLATS)):
        for b in range(a + 1, len(PLATS)):
            for k1, h1 in by_plat[PLATS[a]]:
                for k2, h2 in by_plat[PLATS[b]]:
                    if same_img(h1, h2) and frozenset((k1, k2)) not in matched:
                        recov.append((k1, k2, hamming(h1["d"], h2["d"]), round(color_dist(h1["c"], h2["c"]))))
    print(f"  RECOVERY: {len(recov)} cross-platform image-identical pairs NOT currently matched")
    for k1, k2, d, c in sorted(recov, key=lambda r: r[2] + r[3])[:10]:
        n1 = (lookup[k1].get("name") or "")[:30]; n2 = (lookup[k2].get("name") or "")[:30]
        print(f"    d={d} c={c}  {k1.split(':')[0][:3]}:{n1:30} ~ {k2.split(':')[0][:3]}:{n2}")
