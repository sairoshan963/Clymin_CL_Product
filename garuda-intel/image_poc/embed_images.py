#!/usr/bin/env python3
"""Phase 2 — embed every downloaded product image with CLIP → one vector per listing.
Saves scratchpad/embeddings.npz  (key = '<platform>_<source_id>', value = L2-normalized vector)."""
import os, glob, numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer

IMG_DIR = "scratchpad/images"
paths = [p for p in glob.glob(os.path.join(IMG_DIR, "*.jpg"))]
print(f"images to embed: {len(paths)}")

model = SentenceTransformer("clip-ViT-B-32")   # downloads weights on first run (~600MB)

keys, imgs, vecs = [], [], {}
BATCH = 64
def flush(batch_keys, batch_imgs):
    if not batch_imgs: return
    v = model.encode(batch_imgs, batch_size=BATCH, convert_to_numpy=True, show_progress_bar=False)
    v = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)   # L2 normalize → cosine = dot
    for k, row in zip(batch_keys, v): vecs[k] = row

bk, bi = [], []
for i, p in enumerate(paths):
    try:
        im = Image.open(p).convert("RGB")
    except Exception:
        continue
    bk.append(os.path.basename(p)[:-4]); bi.append(im)
    if len(bi) >= BATCH:
        flush(bk, bi); bk, bi = [], []
        if i % 320 == 0: print(f"  embedded {len(vecs)} / {len(paths)}")
flush(bk, bi)

np.savez_compressed("scratchpad/embeddings.npz", **vecs)
print(f"✓ embedded {len(vecs)} images → scratchpad/embeddings.npz")
