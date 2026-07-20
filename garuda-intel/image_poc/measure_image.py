#!/usr/bin/env python3
"""Phase 3 — measure how well the image embedding separates SAME-product pairs from DIFFERENT products.
Uses our certified matches (_shown_groups) as the answer key. Prints the separation + a suggested threshold."""
import glob, json, os, random, numpy as np

E = np.load("scratchpad/embeddings.npz")
have = set(E.files)
def vec(plat, sid):
    k = f"{plat}_{sid}"
    return E[k] if k in have else None
def sim(a, b): return float(np.dot(a, b))          # vectors are L2-normalized → dot = cosine

# ---- MATCHED pairs: cross-platform pairs inside each certified group (should be HIGH) ----
groups = []
for f in glob.glob("garuda-intel/*/*/_shown_groups.json"):
    for g in json.load(open(f)):
        groups.append([(p, str(s)) for p, s in g])

matched = []
for members in groups:
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if members[i][0] != members[j][0]:      # cross-platform only
                va, vb = vec(*members[i]), vec(*members[j])
                if va is not None and vb is not None:
                    matched.append(sim(va, vb))

# ---- CONTROL pairs: random listings from DIFFERENT groups (should be LOW) ----
grp_of = {}
for gi, members in enumerate(groups):
    for m in members: grp_of[m] = gi
allm = [m for g in groups for m in g if vec(*m) is not None]
random.seed(42)
control = []
tries = 0
while len(control) < 3000 and tries < 40000:
    tries += 1
    a, b = random.sample(allm, 2)
    if grp_of.get(a) == grp_of.get(b): continue     # ensure different products
    va, vb = vec(*a), vec(*b)
    if va is not None and vb is not None:
        control.append(sim(va, vb))

def stats(xs):
    xs = np.array(xs); return dict(n=len(xs), mean=round(float(xs.mean()),3),
        p10=round(float(np.percentile(xs,10)),3), p50=round(float(np.percentile(xs,50)),3),
        p90=round(float(np.percentile(xs,90)),3))
ms, cs = stats(matched), stats(control)
print("="*64)
print("IMAGE EMBEDDING — does it separate SAME from DIFFERENT products?")
print("="*64)
print(f"  SAME-product pairs (our matches) : {ms}")
print(f"  DIFFERENT products (controls)    : {cs}")

# threshold sweep: at each cut, % matched kept (recall) vs % controls wrongly accepted (false)
print("\n  threshold   %same-kept   %different-wrongly-accepted")
best=None
for t in [0.6,0.65,0.7,0.75,0.8,0.85,0.9]:
    keep = np.mean(np.array(matched) >= t)*100
    fp   = np.mean(np.array(control) >= t)*100
    print(f"    {t:.2f}       {keep:5.1f}%          {fp:5.1f}%")
    if best is None or (fp<=2 and keep>best[1]): best=(t,keep,fp)
print(f"\n  ► separation: SAME median {ms['p50']} vs DIFFERENT median {cs['p50']}  (gap {round(ms['p50']-cs['p50'],3)})")
print(f"  ► a threshold ~{best[0]:.2f} keeps {best[1]:.0f}% of true matches while wrongly accepting {best[2]:.1f}% of different products")
print("\n  READ: big gap = image is a strong signal. small gap = image alone can't tell them apart.")
