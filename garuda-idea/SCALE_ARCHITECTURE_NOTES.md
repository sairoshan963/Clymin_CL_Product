# Scale Architecture — Working Notes (exploratory)

> ⚠️ **NOTHING HERE IS FIXED.** These are exploratory reference notes from a design discussion
> (2026-07-17). The design **will change a lot** as we learn and move toward the goal. Treat this as
> a *thinking record*, not a spec. Business/cadence decisions are **Yash / Sai's** call, not settled here.

---

## 1. Prototype vs Scale (same skeleton, 4 upgrades)

| Stage | Prototype (now) | Scale (target) |
|---|---|---|
| Extract → clean | dedup by (platform, source_id, pincode) | same **+ image embed** (photo → vector, once) |
| Normalize | text attributes, config units | same |
| Variant-scan | flavour/size/add-in | same |
| Match | rules, re-map everything | **incremental** — only new/changed; fingerprint lookup vs persistent catalog; text + image-vector |
| Certify | 2 AI judges on ALL candidates | **tiered** — rules + image auto-certify obvious; AI only ambiguous ~10–15%; cache verdicts |
| Store | full DB rebuild | **persistent catalog + partitioned observations** (price × time × location) |
| Use cases | read DB → CSVs | same, location + time aware |

**The core (extract, normalize, variant, use-cases) stays identical. Only 4 things change for scale:**
image-embed (extract) · incremental (match) · tiered auto-certify (certify) · persistent+partitioned (store).

---

## 2. The verification flow (the heart)

```
Rules (7 gates) → candidate pairs
        ↓
IMAGE EMBEDDING (cheap, all candidates) — fingerprint signal, helps judges / auto-certify
        ↓
2 AI TEXT JUDGES (neutral + skeptic)  (+ embedding as bonus confirmer)
        ↓
   MATCHED (agree)  → certified ✅
   UNSURE / HELD    → 3-LENS CASCADE (see §4)
```

- **Text attributes decide identity** (size, pack, brand, flavour). Image **confirms**, never vetoes.
  (A 4-pack ≠ single is a `pack_count` fact — text's job, not the image's.)
- Image can't override size/pack; same product can have different photos, so image never solo-rejects.

---

## 3. Image = two different tools, two jobs

| Tool | What it does | Cost | Where |
|---|---|---|---|
| **Embedding model** | photo → vector (fingerprint), compare by math | cheap, O(n) | wide — all candidates (bonus confirmer / auto-certify) |
| **Vision model** | *looks at* the photos and reasons | expensive, pairwise | narrow — held pile only (3rd lens) |

- **Prototype** uses **picture-to-picture** (vision, pairwise) on the small held pile — simple, few pairs.
- **Scale** swaps that for the **embedding model** (vectors + similarity) — same job, fast enough for millions.
- Keep it **multi-modal** (text + image); **never image-only** (same photo can hide a size difference).

---

## 4. The 3-lens cascade (held/unsure pile only)

```
HELD pair →  ① AI agent (text)  +  ② Vision model   → AGREE? → decided (no web)
                                                     → DISAGREE? → ③ Web search (tiebreaker)
Promote on ≥ 2 of 3 agree.  Web = JUDGE only, never a data source.
```

- **Web runs ONLY on AI-vs-vision disagreements** → a few thousand, not 50k → stays within rate limits.
- Cheapest-first: fast lenses resolve the bulk; slow/limited web only the rare disagreement.
- Runs only on the small held pile (~few %), never on everything.

---

## 5. Cadence — match refresh to how fast the data moves

| Data / use case | Speed | Refresh |
|---|---|---|
| **Availability (stock)** | fast (intraday swings) | **2–4×/day** (only one that truly needs it) |
| Price / discount | medium (daily + promo spikes) | daily baseline, intraday to catch flash sales |
| Shelf-share, whitespace, pack-size, coverage, rival *structure* | slow (assortment-level) | **daily / weekly** |

**Key: matching is STABLE (daily); observations (price/stock) are VOLATILE (intraday) → decouple them.**
Full match once/day → intraday = re-scrape + look up existing catalog (cheap) + update stock + recompute UC.
**Do NOT re-run the expensive matching intraday** — reuse the morning's matches. (This is why incremental matters.)

---

## 6. Rough scale numbers (ESTIMATES — not measured beyond our 8k run)

- **Per full location (3 apps, all categories):** ~20–60k **listings** → ~10–30k **distinct products** after matching.
  (Our anchor: 8,374 listings = 7 categories, 1 pincode. Full store ≈ 2–4×.)
- **Dark-store SKUs (per app, industry):** ~6,000–25,000 (Blinkit ~7k, Zepto ~5k+, big/BigBasket ~25–30k).
- **50k full run (refined arch):** ~10–15 min → **~4–6 full runs/hour** per location (AI throughput permitting).
- **1M listings:** ~20–60 full locations. But **products repeat across locations** → distinct catalog grows slowly;
  only price/stock records multiply. So matching work ≪ raw listing count.
- Ceiling depends on: AI local (GPU) vs API (rate limits), vector index, auto-certify rate (unbuilt = the swing factor).

---

## 7. What still needs building for real scale (infra, not logic)

```
vector index (pgvector / FAISS)   — for the embeddings
tiered auto-certify               — keeps the expensive AI on ~10–15%
incremental processing            — full match daily + cheap intraday refresh
observations partitioning         — price × time × location data
trust layer                       — drift monitoring, learning loop, human-review queue
```

---

## 8. Competitors (DataWeave / Intelligence Node / GobbleCube)

- Same playbook: scrape → **match (text + AI + image)** → persistent catalog → frequent price refresh →
  tiered dashboards (daily → intraday → near-real-time) → **human QA teams**.
- Their edge = **scale + mature catalog + people + years**, NOT a smarter technique.
- Positioning lesson: **sell decisions, not data.** Our angle = **provably-accurate matching (0 false merges)** +
  decision quality, not out-scaling them on day one.
- (Exact internals aren't public — this is the general industry approach.)

---

## 9. Open decisions — parked for Yash / Sai (business, not engineering)

- Refresh cadence per client tier (daily / intraday / hourly)
- Which use cases get premium intraday
- Competitor positioning + pricing
- Which locations / categories to prioritize

**Engineering owns the *capability* (engine can do any cadence + accurate matching); leadership owns the *policy*.**
