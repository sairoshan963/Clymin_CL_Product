# Image Embedding — Recall Add-on: Flow, Issues Faced & Fixes

**Scope:** single location (Bangalore 560001, snapshot 2026-06-29), 7 processed categories.
**Goal:** measure how many MORE cross-app matches image embedding recovers on top of rules + 2 AI judges.
**Verdict:** works — adopt as a standing recall booster. Image = scout, AI judges = gatekeeper.

---

## POC shape (what we ran) vs TARGET production design (where to go)

The POC ran image as a **recall-recovery pass AFTER stage 3**, on the leftovers only (singles + held/unsure),
looping candidates back through the same 2 judges. That was the right *first* step: least-invasive retrofit onto
the existing rules pipeline, and it isolated image's contribution cleanly (**rules 564 → image +314**). Now that the
value is proven, the better *production* architecture (Roshan's design) is:

```
STAGE 1  clean
STAGE 2  NORMALIZE every listing  →  text features + IMAGE EMBEDDING (compute once, for ALL listings)
STAGE 3  CANDIDATE-GEN            →  rules blocking + image similarity (≥ threshold) TOGETHER
             │  then the cheap deterministic GATES on every candidate (reuse mapper's gates):
             │     size match? · family/measure match (g vs ml)? · pack-count match?   ✗ → DROP (no judge call)
             ▼
STAGE 4  2 AI JUDGES decide on TEXT + IMAGE together   →  matched / held / unsure
             then union-find → products, split-verify blobs
```

Why the target is better:
- **Embedding = part of normalize** — computed once for all listings, not a bolt-on. (Recovery-on-leftovers only
  needs leftovers embedded; a unified stage-2 embeds everything once, which also enables attaching a stray single to
  an existing 2-app group → 3-app.)
- **The judge sees the image, not just uses it to gate.** In the POC the judge was text-only; image only picked
  candidates. Giving the judge the image *as evidence* makes it stronger — it can confidently say SAME (Yippee =
  Sunfeast-Yippee, identical packet) or confidently DIFFERENT (Cadbury 55g vs 60g, identical wrapper but size differs).
- **Stage-3 gate is a cost/recall filter, never a verdict.** Image never auto-accepts. The cheap size/family/pack
  gates drop the junk candidates (our data: ~750 rejects, mostly SIZE) before they cost a judge call — image can't
  see size, text can, so gate on it cheaply. Same gates the rules already use; zero new hardcodes.

Trade-off vs POC: the unified design blends rules+image so you can no longer *isolate* image's number — fine now that
+314 is proven. Adopt after-stage-3 for the current retrofit; move to the stage-2/stage-4 design on the production rebuild.

---

## Final honest numbers

| Metric | Value |
|---|--:|
| Before (rules + 2 AI judges) | **564** matched products |
| Image-recovered (deduped, split-verified) | **+314** products |
| After | **878** |
| Recall lift | **+56%** |
| Recovered on 2 apps | 274 |
| Recovered on **3 apps** | **40** |
| Coverage after: 3-app / 2-app / single | 104 / 774 / 6,976 |

Deliverables: `IMAGE_MATCH_VERIFY.html` (visual verify), `FULL_VERIFY.csv` (exact-count verify).

### Bonus: image also clears the held/unsure safety bucket

The 40 products the rules could not certify (22 held = maybe-mixed-SKU, 18 unsure = odd price gap) were re-checked
WITH the image signal + 2 judges. Every one got a verdict — **0 left stuck**:

| | Without image | With image (2 judges) |
|---|--:|--:|
| Held + Unsure stuck | 40 | 0 |
| → confirmed REAL match (promote) | — | 35 |
| → confirmed DIFFERENT SKU (split) | — | 5 |

The 5 correctly kept apart: 7Up (imported vs domestic), Maaza (10-pack vs 1.5L), Real (Fruit-Power vs Activ),
Frooti (10-pack vs single), Amul cheese slices (two price tiers). So image is not only a recall booster on singles
(+314) — it also resolves 100% of the safety bucket (+35 potential matches, 5 confirmed-different). Whether to
auto-apply the 35 into the DB is a precision-first call for later; the CLARITY is delivered. Each held/unsure card
in the HTML now carries its image verdict badge. (Workflow: `heldunsure_image_workflow.js`.)

---

## The pipeline (every step app-count-agnostic — no hardcode to "3")

```
1. embed every listing image        (CLIP ViT-B/32, L2-normalized → cosine)
2. cross-app candidate pairs ≥0.80   (image similarity)
3. text sanity (brand/size/name)     → 1,165 candidates
4. 2 AI judges (neutral+adversarial) → 415 certified PAIRS (both must say SAME)
5. UNION-FIND on the pairs           → 312 product groups   (2/3/4/5 apps, general)
6. 2-judge SPLIT-VERIFY on 22 blobs  → 314 real products
```

Funnel: image-alone 8,842 (noisy) → +text 1,165 → +judges 415 pairs → +cluster/split **314 products**.

---

## Issues faced (and how each was fixed)

1. **Counted PAIRS as products (the big one).**
   First reported +415 / 979 / +74%. That counted certified *edges* (pairs), not distinct products —
   a 3-app product showed up as 3 separate 2-app pairs. Same groups-vs-products trap as the DB's
   684-vs-564. **Fix:** union-find over the pairs → 312 groups. Honest number = **+314 products / 878 / +56%.**
   *Lesson:* "matched" always = distinct PRODUCTS, never groups/edges. Reconcile before quoting a headline.

2. **No 3-app recovered were showing.**
   Because of #1 — pairs were never clustered, so 3-app products were invisible. **Fix:** union-find surfaces
   them → 40 recovered products span all 3 apps.

3. **Transitive over-merge (blobs).**
   Pairwise certify never checks A↔C directly, so chaining (A~B, B~C) created blobs mixing variants
   (Akshayakalpa "A2" + "regular cow milk" in one 9-listing blob). **Fix:** 2-judge split-verify on the 22
   blobs; two listings stay together only if BOTH judges agree (precision-first). Split caught: Akshayakalpa
   A2 vs regular, Tetley Lemon-Honey vs Slim-Care, GRB cow-ghee vs plain-ghee. Kept legit intra-app
   duplicates together (Amul ghee listed 2× = 1 product). Dropped 2 wrong links (Aashirvaad Svasti ≠ Aashirvaad).

4. **Image never validates on its own.**
   Even at similarity 0.99, judges rejected ~33% (55g vs 60g Dairy Milk Silk = identical wrapper, different SKU).
   Confirmed there is NO similarity level at which the judge auto-accepts — 0.80 is only the *candidate* gate.
   *Lesson:* image proposes on looks, judge disposes on facts (brand/size/flavour). Add-on = all upside, zero
   precision cost — this is the whole pitch.

5. **Cards didn't match the table (samples & duplicates).**
   Single-app cards first capped at 15 (looked like the count); also listing-level cards over-counted vs
   product-level DB counts. **Fix:** removed the cap (render all 6,976 singles), deduped cards to 1-per-product
   so cards == table exactly; single-image gaps (36) show "no image" but keep full text.

6. **One phantom certified key.**
   A judge returned a key not present in its input batch (model artifact). Unverifiable → dropped.
   Honest certified count from real candidates = 415 pairs, not 416.

---

## Scale caveats (measured on 1 location — watch these before millions)
- Judge cost scales with candidate volume (batch, cache, only judge new/changed listings).
- Pairwise compare (8,842 pairs here) needs an ANN index (pgvector HNSW) at scale, not brute force.
- Consider SigLIP for production (likely better separation than CLIP).
- Union-find + split-verify are already the general, N-app design — no change needed for a 4th/5th app.

## Scripts (scratchpad/)
`embed_images.py` · `measure_image.py` (separation) · `measure_recall_gain.py` · candidate-gen →
`cluster_recovered.py` (union-find) · `split_blobs_workflow.js` (2-judge split) · `final_reconcile.py` ·
`make_beforeafter_html.py` · `make_full_csv.py`.
