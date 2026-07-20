#!/usr/bin/env python3
"""Stage 2 · EMBED HOOK — compute + cache the image embedding for every listing in a subcategory.
Runs right after normalize. Incremental: only embeds images not already cached, so re-runs are cheap.
The embedding is just another normalized FEATURE of the listing (like size/brand) — computed once here,
used later by the mapper (stage 3 candidate-gen) and the judges (stage 4).

  GARUDA_SUBCAT=soft-drinks python3 garuda/src/embed_listings.py

Writes garuda-intel/<cat>/<sub>/_embeddings.npz   key = "<platform>_<source_id>" → L2-normalized vector.
Model is swappable (CLIP now, SigLIP later) via GARUDA_EMBED_MODEL.
"""
import os, io, sys, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subcategories as SC

MODEL_NAME = os.environ.get("GARUDA_EMBED_MODEL", "clip-ViT-B-32")
DL_WORKERS = int(os.environ.get("GARUDA_DL_WORKERS", "32"))   # parallel image downloads: 32 laptop / 100 server (tune, don't hardcode)
SUB = os.environ.get("GARUDA_SUBCAT")
if not SUB:
    sys.exit("set GARUDA_SUBCAT")
CAT = SC.CONFIG.get(SUB, {}).get("category")
if not CAT:
    sys.exit(f"no category for subcat '{SUB}' in CONFIG")
DIR = os.path.join(SC.ROOT, "garuda-intel", CAT, SUB)
NORM = os.path.join(DIR, "normalized.json")
STORE = os.path.join(DIR, "_embeddings.npz")


def img_url(platform, ref):
    if not ref:
        return None
    ref = str(ref)
    if platform == "blinkit":
        return ref if ref.startswith("http") else None
    if platform == "instamart":
        return ref if ref.startswith("http") else "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":
        return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ref if ref.startswith("http") else None


def fetch(url):
    from PIL import Image
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=15).read()
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return None


def main():
    listings = json.load(open(NORM))
    have = {}
    if os.path.exists(STORE):
        z = np.load(STORE)
        have = {k: z[k] for k in z.files}

    todo = []  # (key, url)
    for r in listings:
        key = f'{r["platform"]}_{r["source_id"]}'
        if key in have:
            continue
        u = img_url(r["platform"], r.get("image_url"))
        if u:
            todo.append((key, u))

    print(f"[{SUB}] listings={len(listings)} · already embedded={len(have)} · to embed={len(todo)}")
    if todo:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(MODEL_NAME)
        # download in parallel (the real bottleneck), then batch-encode
        with ThreadPoolExecutor(max_workers=DL_WORKERS) as ex:
            imgs = list(ex.map(lambda t: (t[0], fetch(t[1])), todo))
        keys = [k for k, im in imgs if im is not None]
        pics = [im for k, im in imgs if im is not None]
        if pics:
            v = model.encode(pics, batch_size=64, convert_to_numpy=True, show_progress_bar=False)
            v = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
            for k, vec in zip(keys, v):
                have[k] = vec
        miss = len(todo) - len(pics)
        if miss:
            print(f"[{SUB}] images that failed to download/decode: {miss}")

    np.savez_compressed(STORE, **have)
    # coverage report
    want = {f'{r["platform"]}_{r["source_id"]}' for r in listings}
    cov = sum(1 for k in want if k in have)
    print(f"[{SUB}] EMBED DONE · model={MODEL_NAME} · coverage {cov}/{len(want)} listings · → {os.path.relpath(STORE, SC.ROOT)}")


if __name__ == "__main__":
    main()
