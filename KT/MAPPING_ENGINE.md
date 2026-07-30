# Mapping Engine — Knowledge Transfer (CTO Deep-Dive)

> **Scope of this document.** The *identity* engine only: **"Is this listing the SAME product across
> Blinkit, Zepto and Instamart?"** This is the engine internally called **Garuda** and lives under
> `garuda/src/*.py`. It is the built, working, *protected* foundation.
>
> A **second, separate engine** ("rival mapping" — *"which OTHER products compete with this one?"*)
> is in development under `garuda/src/rival/**` and is **out of scope here** except where it acts as
> the first real *consumer* of this engine's output (which is how several latent bugs were found).
>
> Everything below is grounded in the actual code and docs as of this handoff. Where the code and the
> on-disk output disagree, or where something is ambiguous, it is called out explicitly as **[NOTE]**.
> People's names have been intentionally stripped; roles are described by function
> (*builder/owner*, *stakeholder/reviewer*, *data-collection team*).

---

## 0. TL;DR for the incoming CTO

- **The job:** collapse the same real-world SKU, listed under different names/units/brand-strings on 3
  quick-commerce apps, into ONE canonical master product with a stable `CLY…` id and a per-platform
  price/stock view. Everything downstream (price benchmarking, parity, out-of-stock, share-of-shelf,
  and the rival engine) is built on top of this. **If "this = that" is wrong, every insight is wrong.**
- **The shape:** a **hybrid** system. Deterministic Python rules do the fast/cheap **scale** layer
  (~90% of matches, free). A double-verified **AI layer** is the **accuracy** layer on top — it
  confirms merges, recovers matches the rules missed, and quarantines the uncertain. Rules give scale;
  AI gives accuracy. Nothing is shown to a stakeholder unless a **publish gate** is GREEN.
- **The pipeline (8 logical stages):**
  `extract → normalize → embed(CLIP) → map → dedup → AI judges → cascade → publish-gate`,
  with a **feedback loop** (judge/cascade verdicts flow back into the mapper on the next run) and
  a **convergence** requirement (counts must stop moving before publish).
- **The knowledge:** all matching knowledge (brand aliases, canonical brands, flavours, units, price
  thresholds, brand→company registry) lives in a single source-of-truth folder `garuda-veda/`, loaded
  at runtime. **No matching knowledge is hardcoded in the `.py` files.**
- **The current verified state (from the deduped catalog `products_global.json`):**
  **8,899 per-shelf product records → 7,697 distinct products** (1,202 duplicate records merged);
  of the distinct: **matched 771 · held 31 · single 6,895**. Company known on ~89% of products.
  **[NOTE]** An engine-ownership snapshot dated earlier quotes 7,699 / 769 / 31 — a slightly older
  build. Always read live numbers from `products_global.json` or the publish gate, never from summing
  per-shelf files (see §11, "the counting rule").

---

## 1. The problem this engine solves

Every platform calls the same product something different, in a different unit, sometimes under a
different brand label:

```
Blinkit    "Thums Up Soft Drink 750 ml"   brand "Thums Up"   pack "750 ml"   mrp 45 / price 40
Zepto      "Thumsup PET Bottle - 750ml"   brand "Coca-Cola"  pack "0.75 L"   price 38   ← brand & unit differ
Instamart  "Thums-Up 750ML Bottle"        pack "750ML"                       price 42   ← formatting differs
```

To a computer these are three different rows. The engine must recognise them as **one master product**
"Thums Up 750 ml", carrying `{Blinkit ₹40, Zepto ₹38, Instamart ₹42}`. Only then does every use case work.

This is a classic **entity-resolution** problem. The industry recipe (which this engine follows) is:
sort into the same "shelf" → read the NAME (text) → see the IMAGE (vision) → check attributes
(brand/size/pack/variant) → confident ⇒ auto-match, unsure ⇒ an agent/human judges → every resolved
case tightens the system. The defensible moat is **accuracy at scale on messy SKUs**, not dashboards.

**Design priorities, in order:** accuracy first; cost and speed later. The system is intended to be
**count-independent** (work the same for 100 or 10 crore products — achieved via *blocking*) and,
eventually, event-driven and self-tightening with near-zero manual work.

---

## 2. Architecture principles (the non-negotiables)

These are enforced by code, guards, and repo conventions — an incoming CTO should treat them as invariants.

| Principle | What it means in practice |
|---|---|
| **Hybrid: rules = scale, AI = accuracy** | Python does deterministic matching (~90%); AI judges the grey zone and recovers misses. Never rely on the `.py` rules for *final* accuracy — that is the AI layer's job. |
| **Blocking = count-independence** | Never compare everything-to-everything (O(n²) explodes). Each listing is only compared inside its tiny block `(quantity-family, size, pack-count)`. Work per product stays flat regardless of total count. |
| **Closed system / provided data only** | The engine only ingests the data-collection team's scraped feed. Web search is a **judge** (verify a fact), never a **supplier** (feed the dataset). Data grows only by scraping. |
| **Blank beats wrong** | An unknown attribute stays empty; the engine never guesses to fill a field. Unknown units are *flagged*, never silently defaulted to ml. |
| **Double-verify before "shown"** | Every trusted match passes **two independent AI reviews** (neutral + adversarial) that must agree; the uncertain pile passes a **2-of-3** check. |
| **`single` must be earned** | "No one else sells this" is a client-facing *claim*. A one-platform product is only labelled `single` after the engine actively looked for a plausible cross-app counterpart and found none. Otherwise it is **held**. |
| **No hardcodes at scale** | All matching knowledge lives in `garuda-veda/` (single source of truth). No per-product hand-typed verdicts; category rules are data-derived or config-driven. |
| **Encode every fix as rule + guard + regression test** | A recurring problem gets a config/rule change, an automated guard, and a gold-set regression test — so it cannot silently recur. |
| **Fix the root, not the symptom** | If a problem returns every run, the cause is upstream (usually the normalizer or veda vocab), and that is where it is fixed — not patched in a consumer. |
| **GREEN ≠ CLEAN** | The publish gate proves *consistency* (arithmetic reconciles), not *correctness*. Correctness is proven by auditing the field and by real consumers depending on it. |

---

## 3. The four data "homes" and repo layout

```
../garuda-data/     INPUT   raw scraped app responses (~4GB, local-only, git-ignored; from data team)
  garuda/           ENGINE  the Python pipeline + agent definitions + tests   (this repo, git)
../garuda-veda/     BRAIN   knowledge: brand registry, canonical brands, flavours, units, precedents (git)
../garuda-intel/    OUTPUT  generated results per subcategory + products_global.json (git-ignored)
```

Inside `garuda/`:

```
garuda/
 ├─ src/                    the pipeline code (Python) + 2 agent-orchestration workflows (.workflow.js)
 │   ├─ subcategories.py    CONFIG: OUR subcategory → each platform's raw folder/file (drives every stage)
 │   ├─ veda.py             LOADER: bridges the .py code to garuda-veda/ (single source of knowledge)
 │   ├─ {blinkit,instamart,zepto}_extractor.py    stage 1
 │   ├─ normalizer.py       stage 2  (+ normalize_part2.py)
 │   ├─ embed_listings.py   stage 2b (CLIP image vectors)
 │   ├─ mapper.py           stage 3  (THE BRAIN)
 │   ├─ dedup_products.py   stage 3.5 (global dedup → products_global.json)
 │   ├─ judge_prep.py / judge_apply.py / judge_apply_split.py + stage4_judges.workflow.js   stage 4
 │   ├─ cascade_prep.py / cascade_apply.py + stage5_cascade.workflow.js                     stage 5
 │   ├─ publish_gate.py     the GREEN/RED "safe to show?" gate
 │   ├─ reconciler.py, completeness_guard.py, healthcheck.py, preflight.py    guards
 │   └─ rival/**            SEPARATE engine (out of scope) — reads this engine's output read-only
 └─ tests/                  regression + gold-set harness (goldset/rescore_gate.py)
```

**Ownership rule the codebase enforces:** the rival engine must never edit or `import` mapping-engine
files (importing `mapper.py` executes it and rewrites outputs). Rival reads the JSON outputs read-only.
The two engines share exactly one thing on purpose: `garuda-veda/` (the knowledge base).

**Per-subcategory output directory** (`garuda-intel/<category>/<subcategory>/`) is the working area for a
shelf. Each stage reads/writes files here; the target shelf is selected by an env var
`GARUDA_SUBCAT=<subcategory>`, resolved to raw paths via `subcategories.py`.

---

## 4. The pipeline at a glance

```
                         ┌───────────────────────── garuda-veda/ (knowledge, single source) ─────────────────────────┐
                         │  brand-aliases · brand_registry(company) · brand_canonical · variant-config · units …      │
                         └───────────────▲───────────────────────▲────────────────────▲──────────────────▲───────────┘
                                         │ read                   │ read               │ read             │ read
 raw app JSON/HTML                       │                        │                    │                  │
 (../garuda-data)                        │                        │                    │                  │
      │                                  │                        │                    │                  │
      ▼                                  │                        │                    │                  │
 ①  EXTRACT  ──►  <plat>_clean.json  ──► ② NORMALIZE ──► normalized.json ──► ③ MAP ──► mapped.json ──► ③·⁵ DEDUP ──► products_global.json
   (per app)     (uniform schema)        (ID card:        + 2b EMBED         (union-   (master           (union-find     (THE deduped
                                          brand/size/      (CLIP vectors →    find over  products per      ACROSS shelves;  catalog — the
                                          pack/flavour/    _embeddings.npz)   gated      subcategory)      shared listing   ONLY legal
                                          sugar/form/                         pairs)                       ⇒ same product)  count source)
                                          company/canon)                        │  ▲
                                                                                │  │ feedback (next run)
                                                     _image_candidates.json ────┘  │
                                                                 │                  │
                                                                 ▼                  │
                                          ④ AI JUDGES (double-verify)              │
                                             neutral + adversarial, BOTH must agree │
                                             SAME/SAME → certify / new-merge  ──────┤  _image_confirmed.json
                                             DIFF/DIFF → split                      │
                                             disagree  → stage 5                    │
                                                 │                                  │
                                                 ▼                                  │
                                          ⑤ CASCADE (held gate)                    │
                                             3 checks: fresh-agent + web + vision   │
                                             2-of-3 → matched / single / human ─────┘  _cascade_matched.json / _cascade_single.json
                                                 │
                                                 ▼
                                          ✅ PUBLISH GATE  (converged · no stale held · feedback applied ·
                                                            counts reconcile · dedup fresh · regression pass)
                                                 │
                                          GREEN → safe to show / THEN rival mapping may run
```

**Two things that make this not a simple linear pipeline:**

1. **Feedback loop.** Stage-4 and stage-5 verdicts are written to JSON files that the **mapper reads on
   its *next* run** and applies as permanent union-find merges (confirmed matches) or hold-releases
   (confirmed singles). So the real operating loop is *map → judge → cascade → re-map → …* until the
   counts stop moving.
2. **Convergence gate.** The publish gate re-runs the mappers and requires the counts to be **identical**
   before/after (nothing mid-flight, no un-applied feedback). Only then is output GREEN.

**Run order is strict** (from the repo constitution): stages 1→5, then 3.5 dedup, then publish-gate
GREEN, and only *then* may the separate rival engine run. Running rivals before the gate is green means
building on unverified products.

---

## 5. Stage-by-stage deep dive

### Stage 1 — EXTRACT (`{blinkit,instamart,zepto}_extractor.py`)

**Job:** read the data-collection team's raw per-platform responses (read-only) and emit a uniform
**clean product** list per platform. No cross-platform logic, no outside data, no mutation of raw files.

| | |
|---|---|
| **Input** | `../garuda-data/<platform>_raw…/…/<shelf folders>` — Blinkit widget-tree JSON, Instamart JSON, Zepto HTML. Paths resolved from `subcategories.py`. |
| **Output** | `garuda-intel/<cat>/<sub>/<platform>_clean.json` (+ `.csv`) |
| **Key logic** | Walk the platform's structure to find product records; keep only rows with a name and a parseable price. Dedupe by `source_id` (keep first occurrence). |

Each **clean record** carries the platform-agnostic fields the rest of the pipeline relies on:
`platform, category, subcategory, source_id, name, brand, pack_text, price, mrp, in_stock, image_url,
net_weight_g, manufacturer, raw_ref, pincode` plus platform-mined signals where available
(`platform_type` = the platform's own product-type label, `platform_form` = a packaging word from a
variant sheet, `product_id`).

**Platform quirks handled here (important for anyone touching extraction):**
- **Blinkit** provides `brand_name` but no net weight and no manufacturer. Its product-type label
  (`tracking.common_attributes.ptype`) is ~100% present; a packaging "form" word appears in a
  variant bottom-sheet ~18–36% of the time.
- **Instamart** image refs are relative → prefixed with `media-assets.swiggy.com/...` downstream.
  Its `quantityDescription` sometimes comes back blank (a known data gap).
- **Zepto** image refs are relative → prefixed with `cdn.zeptonow.com/production/`.
- If a platform doesn't carry the shelf at all, the extractor writes an empty clean file and exits 0
  (so downstream stages don't crash).

**Guard:** `completeness_guard.py` flags a field that is ~0% on one platform but present on others (this
is how a Blinkit `brand_name` extraction bug was caught historically).

---

### Stage 2 — NORMALIZE (`normalizer.py`)

**Job:** merge the 3 clean lists and add **normalized fields** so the mapper can compare fairly. This is
where each product is broken into its **full "ID card"** — every attribute made *visible and auditable in
the file*, not hidden inside the matcher. It only cleans/standardizes; **it does not match across platforms.**

| | |
|---|---|
| **Input** | the 3 `<platform>_clean.json` for the shelf |
| **Output** | `normalized.json` (+ `.csv`) — one row per listing, enriched |
| **Reads knowledge from** | `garuda-veda/` via `veda.py`: brand aliases, variant-config (flavours/synonyms/sugar tokens/price ratio), `units.json`, `brand_registry.json` (company + sub-brands), `brand_canonical.json` |

**Fields added per listing (the ID card):**

| Field | How it's derived | Notes |
|---|---|---|
| `norm_name` | drop marketing tail after `\|`, lowercase, strip punctuation, collapse spaces | the text the mapper compares |
| `norm_brand` | lowercase + veda alias lookup (`thumsup→thums up`, `coke→coca-cola`) | **[LIMITATION]** exact-alias only; does not canonicalize spelling variants — see M1 in §12 |
| `qty_value / qty_unit / qty_ml_or_g / qty_family` | `parse_qty()` — regex over pack_text (falling back to name, then `net_weight_g`) using the config unit map | base units: **weight→g, volume→ml, count→piece, length→m**. Family is one of weight/volume/count/length |
| `pack_count / is_multipack` | detect `8 x 250`, `x4`, `pack of 6` | multipack awareness is a first-class axis |
| `flavour` | veda flavour vocab + synonyms matched against the FULL name | `"regular"` if none; catches flavours hidden in `\|` tails |
| `add_in` | formulation-axis tokens (malai / masala / probiotic / organic …) | a *different formulation* is a different product |
| `sugar` | zero / diet / light / regular from veda token & phrase lists | strict axis — Coke Zero ≠ Coke |
| `form` | glass / can / bottle / tetra / pouch / powder … | **[LIMITATION]** substring match (no word boundary) — see M6 in §12 |
| `company` | looked up in `brand_registry.json` by brand | the owning parent (e.g. Sunfeast→ITC); blank when genuinely unknown |
| `sub_brand` | longest product-line string from the registry that appears in the name | e.g. Sunfeast + "Dark Fantasy…" → "Dark Fantasy"; blank is normal |
| `canonical_brand` | `brand_canonical.json` lookup keyed `company\|\|norm_brand`, with name-recovery fallback | collapses `kitkat`/`kit-kat`/`nestle kitkat` → one canonical brand **without** merging different brands; `norm_brand` is left untouched so matching cannot regress |
| `prov_brand / prov_size` | provenance: `field` / `derived` / `structured` / `name` / `missing` | so every key piece is traceable |
| `card_confidence / card_flags` | `low` if no-size or no-brand; `medium` if single-product-brand | weak cards can be held |
| `single_product_brand` | brand appears on only ONE product in the data | self-learning needs 2+ products to spot a brand's variants; single-product brands are flagged a notch lower |

**Two normalization passes worth knowing:**
- **Pass 2 brand-derivation:** if a listing has no brand but its `norm_name` contains a brand already
  seen in the data's own vocabulary (hyphen-insensitive), stamp it and mark `prov_brand=derived`.
- **Unknown-unit smoke alarm:** any measured unit not in `units.json` and not a known non-unit word is
  collected into `_unknown_units.json` and printed as a warning — **never defaulted to ml**. Adding a
  new unit is a one-line config change.

**[NOTE — code vs on-disk drift.]** The *current* `normalizer.py` emits `canonical_brand`. Some
`normalized.json` files on disk (e.g. `oil-ghee/ghee`) still carry an older `brand_core` field and lack
`canonical_brand`, i.e. they predate the current normalizer and would be refreshed on the next run. Treat
the code as the contract; re-run normalize+map before trusting an old shelf's fields.

---

### Stage 2b — EMBED (`embed_listings.py`)

**Job:** compute and cache a **CLIP image embedding** for every listing. The embedding is treated as
just another normalized *feature* of the listing (like size or brand) — computed once here, consumed
later by the mapper (image-bridge candidate generation) and the vision judges.

| | |
|---|---|
| **Input** | `normalized.json` (for image refs) + the platform image URLs |
| **Output** | `_embeddings.npz` — key `"<platform>_<source_id>"` → an **L2-normalized** vector |
| **Model** | `clip-ViT-B-32` via `sentence-transformers` (swappable to SigLIP etc. via `GARUDA_EMBED_MODEL`) |

Mechanics: build the full image URL per platform (Blinkit absolute; Instamart/Zepto relative → prefixed),
download images in parallel (`ThreadPoolExecutor`, the real bottleneck), batch-encode, L2-normalize so a
**dot product = cosine similarity**. It is **incremental** — only images not already cached are embedded,
so re-runs are cheap. Prints a coverage report (embedded / total listings); images that fail to
download/decode are counted, not fatal.

---

### Stage 3 — MAP (`mapper.py`) — the brain

**Job:** match the SAME product across platforms into **master products**. This is the accuracy-critical
core. It only ever compares listings from **different** platforms (never merges within a platform).

| | |
|---|---|
| **Input** | `normalized.json`, `_embeddings.npz`, veda config, and (as *feedback*) `_image_confirmed.json`, `_cascade_matched.json`, `_cascade_single.json`, `confirmed_tiers.json` |
| **Output** | `mapped.json` (+ `.csv`) — master products for the shelf; `_image_candidates.json` (brand-bridged pairs → judges); `_review_pairs.json` (plausible-unverified → held) |
| **Persistent state** | `garuda-intel/master_catalog.json` — assigns a stable `CLY0000001`-style id per real product identity, reused forever across all shelves/runs |

#### 3.1 Blocking (the scale trick)

Listings are bucketed into blocks keyed **`(qty_family, qty_ml_or_g, pack_count)`**. Only pairs *within a
block* are ever compared, so a 750 ml single is never compared to a 600 ml or a 6-pack. This keeps work
per product flat as the catalog grows. **Brand is deliberately NOT part of the block key** — that lets the
image-bridge rescue same-product/different-brand-string pairs (below).

#### 3.2 The gate set — `_physical_variant_ok(a, b)` then `same_product(a, b)`

A candidate pair must pass **all** the objective/variant gates (these are the gates a vision model is blind
to and must never override), then a text/brand gate:

```
_physical_variant_ok (the objective + variant gates — ALL must agree):
  (0) sub-brand gate            different product LINE ⇒ different product   [DEFAULT OFF — see below]
  (1) quantity family           count ≠ weight ≠ volume ≠ length
  (2) size (qty_ml_or_g)        must be equal
  (3) pack_count                must be equal
  (4) sugar axis (STRICT)       zero/diet/light ≠ regular  (Coke Zero ≠ Coke)
  (5) flavour axis              split only on a REAL conflict (both name a flavour AND they differ);
                                one-side-blank splits ONLY if the brand is multi-flavour (ambiguous)
  (6) distinctive-token gate    data-driven: if each side has a rare "variant" word the other lacks ⇒ split
  (7) formulation tier          straddling a CONFIRMED add-in tier (+malai / +masala) ⇒ different product

same_product (on top of the gates above):
  - both brands present & differ           → NOT same   (image may still BRIDGE this — see 3.3)
  - same brand + name-similarity ≥ 0.80    → SAME, conf 0.95
                        ≥ 0.55             → SAME, conf 0.85
                        else               → SAME, conf 0.75  (same brand+size+pack+variant, weak name)
  - brand missing on a side + name-sim ≥ 0.75 → SAME, conf 0.80
```

Details that matter:

- **Distinctive-token gate (`_distinctive` / `_uniq_tokens`)** — the fix for over-grouped "blobs". A
  token is *distinctive* if it is rare in the shelf (document-frequency < 0.6), not a brand/size/stopword,
  ≥3 chars, not a pure number. Two products split only if **each side carries a distinctive token the
  other lacks** — compared *fuzzily* (substring or ≥0.82 char-ratio) so `krackjack≈krack jack`,
  `salty≈salt`, `biscuit≈biscuits` do **not** count as differences, but `peri` vs `tikka`,
  `yellow` vs `pink` do. Percentages are canonicalized (`55%`→`pct55`) so a real spec (cocoa %,
  coffee:chicory ratio) discriminates regardless of formatting. This replaced a fixed drink-centric
  flavour vocabulary that could not "see" chips/coffee/tea flavours and therefore merged them.
- **Multi-variant brand test (`_brand_multivariant`)** — a blank/short name is only *ambiguous* (held)
  if the brand genuinely has **contrasting** variants (two products each with a distinctive token the
  other lacks — Red Bull yellow vs pink). Noise words alone (Frooti "refreshing") do **not** make a brand
  multi-variant, so a single-real-variant brand with a short name on one app still merges.
- **Stopword list (`_STOPW`)** — aligned with the engine's own golden-title clutter list. Packaging /
  marketing noise (`bottle`, `pet`, `tetra`, `refreshing`, `flavoured`, `carbonated`, …) must never
  distinguish two products. **`can` is deliberately kept** (can vs bottle can be a real SKU axis).
- **Sub-brand gate is DEFAULT OFF** (`GARUDA_SUBBRAND_GATE`). Measured A/B across all shelves showed no
  net gain and one regression: sub-brand is string-matched off the *name*, so word order made it extract
  differently across apps ("Monster Zero Sugar" vs "Monster Energy") and wrongly split a correct 3-app
  match. Sub-brand stays a useful *display/rival* field, not a matching gate.

#### 3.3 The image bridge (`image_bridge`) — image is a WITNESS, never the gatekeeper

When the text rule rejects a pair for **exactly one** reason — the brand *strings* differ (`Yippee` vs
`Sunfeast Yippee`, `real activ` vs `real`) — and **all** physical/variant gates still pass, the pair is
**nominated** to the judges (never auto-merged). It is nominated if **any** of three independent tickets
fire:

```
(a) photos match       cosine ≥ IMG_THR (0.80)
(b) brand containment  one brand string contains the other  ('real activ' ⊃ 'real')
(c) name near-identical name-similarity ≥ NAME_THR (0.85)
```

This is a deliberate correction of an earlier design where image was the *only* ticket and a low photo
score could **veto** a pair the text had already proven. Now image is one of three witnesses; whichever
ticket gets a pair in, the **two judges still make the final call**. Nominations are written to
`_image_candidates.json`.

#### 3.4 "Single must be earned" (`_plausible_unverified`)

A one-platform product may **not** be called `single` if there exists a **plausible, brand-compatible**
counterpart on another app that hasn't been resolved. Crucially, a look-alike of a **different** brand
(Amul ghee vs Nandini ghee — both ghee in similar jars) is **not** a counterpart and does not block
`single`. Only a same/contained-brand look-alike is evidence against "only you". Unresolved plausible
counterparts push both sides to **held** and are written to `_review_pairs.json` (→ stage 5).

#### 3.5 Grouping — union-find + the feedback merges

All matching edges (text-rule matches, plus **confirmed** merges fed back from stage 4 image-confirmed and
stage 5 cascade-matched) are unioned with **union-find**. Connected components = master products. Applying
confirmed pairs *after* blocking means a judge-confirmed match unions even if size/pack originally put the
two listings in different blocks. Stage-5 cascade-*single* verdicts are read as a **hold-release** signal
(a pair the cascade ruled DIFFERENT is not re-held, letting each side earn `single` next run).

#### 3.6 Golden title, identity key, stable id

For each component the mapper builds a **canonical "golden" title** rather than borrowing one platform's
name: pick the most *descriptive* member name (the one carrying variant words, so "Zero Sugar"/"Mocha"
survive), strip platform clutter (`_FILLER`: "Pet Bottle", "Soft Drink", "(750 ml)", `\|` tail…), dedupe
adjacent repeated words, and stamp a measure-aware size label (`g/kg`, `ml/L`, `pcs`, `m`; "(Pack of N)").
The 3 raw names are retained as as-listed proof.

The product's **identity key** = `subcategory | brand | qty_ml_or_g | pack_count | variant`. A persistent
catalog (`master_catalog.json`) maps identity → a stable `CLY…` id the first time it's seen and reuses it
forever, so ids are globally unique and stable across runs.

#### 3.7 Review status (per master product)

```
same-platform collision (2 listings from one app in a component)  → human   (ambiguous, needs a look)
2+ platforms & min edge-confidence ≥ 0.90                         → auto    (rules-certain)
2+ platforms & ≥ 0.80                                             → agent   (AI should confirm)
2+ platforms & < 0.80                                             → human
1 platform, no plausible counterpart                             → single  (EARNED)
1 platform, plausible counterpart unresolved                     → human   (unverified 'single')
cross-platform prices disagree ≥ price_disagree_ratio (1.35×)     → human   (bad match or bad size/price data)
```

The price-disagreement quarantine is category-independent (a ratio from veda, not a soft-drinks-specific
₹/100ml magic number). Same-platform collisions are **kept** as `extras`, never dropped — the reconciler
verifies nothing is lost.

**Guard emitted here:** a *flavour-in-tail* alarm — listings whose `flavour` field is set but was stripped
from `norm_name` (flavour hidden in a `\|` tail). It's an alarm to add the pattern to veda for new
categories, not an auto-fix.

---

### Stage 3.5 — GLOBAL DEDUP (`dedup_products.py`) — the single source of truth for counts

**Job:** matching runs *per subcategory* (correct — you compare noodles to noodles). But the apps list the
same product on **two shelves** (Schweppes in soft-drinks *and* soda-mixers; Maaza in fruit-juices *and*
mango-drinks; Dark Fantasy in cookies *and* cream-biscuits). Per-shelf sums therefore **double-count**.
This stage collapses them.

| | |
|---|---|
| **Input** | every shelf's `mapped.json` |
| **Output** | `garuda-intel/products_global.json` — the deduped catalog every consumer must read |
| **Rule** | two product records that **share any listing `(platform, source_id)`** are the SAME product → union-find *across* subcategories → one global product carrying **every** shelf it appears on |

Each output product is typed:
- `n_platforms ≥ 2` → **matched** (or **held** if its `flag_reason` says prices disagree)
- `n_platforms < 2` → **single** (if the mapper earned it) else **held**

The richest record in a merge group wins the display fields; `shelves` records every shelf the product
appears on. Per-subcategory `mapped.json` is left untouched (per-shelf views stay valid for shelf-level
use cases). **This file is the ONLY legal source of a headline number.**

---

### Stage 4 — AI JUDGES (double-verify)

`judge_prep.py` → `stage4_judges.workflow.js` → `judge_apply.py` (plus an alternative split variant,
`judge_prep_split.py`/`judge_apply_split.py`).

**Job:** apply the **double-verify** gate — every candidate is judged by **two independent AI judges**
(a **NEUTRAL** stance and an **ADVERSARIAL** stance that actively tries to prove DIFFERENT); a decision
requires **both to agree**. The judge reads *only* the evidence (names, pack, price, and for image pairs
the two real photo URLs) — no ids, no confidence numbers, no bias.

**`judge_prep.py`** builds one queue with two origins, plus a *token-discipline* short-circuit:

| Origin | What it is | If both judges say SAME |
|---|---|---|
| **auto-tier** | `conf ≥ 0.90` + status `auto` masters | **certified by rules, no judge spent** (the bulk, free) — written to `_auto_certified.json` |
| **TEXT** | the uncertain sliver of already-merged masters (agent/human tier) | the merge is **certified** |
| **IMAGE** | brand-bridged candidates from `_image_candidates.json` (7 gates passed, brand-string disagreed) | a **new** cross-app merge to apply next run |

**`stage4_judges.workflow.js`** is the repeatable runner (agent orchestration): it batches all pairs into
one call per judge, runs neutral + adversarial in **parallel**, routes TEXT pairs to text judges and IMAGE
pairs to *vision* judges (which read the actual photos; cosine is routing metadata only, never headline
evidence), and returns one line per pair: `PAIR <n>: <SAME|DIFFERENT|UNSURE> | conf | reason`. Uses a cheap
model at low effort — never a top-tier model for routine same/different.

**`judge_apply.py`** intersects the two verdict files into three honest buckets:

```
both SAME       → TEXT: certified (_judge_certified.json)   ·  IMAGE: new merge (_image_confirmed.json)
both DIFFERENT  → TEXT: mapper over-merged, flag to split (_judge_split.json)  ·  IMAGE: look-alike rejected (dropped)
disagree/UNSURE → the hard pile (_review_queue.json)  →  STAGE 5
```

**The split variant** (`judge_apply_split.py`) is the *cluster-level* form of double-verify used to
recover matches inside held clusters: each judge splits a held cluster into same-product groups; two items
are "confirmed same" **only if BOTH judges put them in the same group** (precision guard); connected
components of the confirmed-same graph that span 2+ platforms are real matches. It merges those with the
already-clean certified clusters, applies a twin/size guard (≤1 listing per platform), and writes
`_shown_groups.json` — the certified "shown match" set. **[NOTE]** Regenerating `_shown_groups` across a
whole shelf after a mapper change is a known deferred step (§12) — it needs the judge stage to run.

---

### Stage 5 — CASCADE (held gate)

`cascade_prep.py` → `stage5_cascade.workflow.js` → `cascade_apply.py`.

**Job:** resolve every **held** case (stage-4 judge disagreements + mapper plausible-unverified
counterparts) with a **3-check cascade** decided by **majority (2-of-3)**:

| Check | Source of truth |
|---|---|
| **fresh agent** | product logic in the names/pack only — no web, no images |
| **web** | web search to verify the same real product (brand/variant/size) — a *general-purpose* agent |
| **vision** | fetch the two real photo URLs and judge by what the PACKS show; unviewable ⇒ UNSURE |

`cascade_prep.py` assembles each held pair with both display names, pack/size, *why* it's held, and the two
photo URLs. `cascade_apply.py` tallies the three verdicts:

```
2+ SAME       → MATCHED   → _cascade_matched.json  (mapper unions it next run)
2+ DIFFERENT  → SINGLE    → _cascade_single.json   (counterpart resolved → mapper can earn 'single')
still split   → HUMAN     → _cascade_human.json    (the rare residue a person looks at)
```

`single` is not stamped here — resolving the counterpart merely **releases** the mapper's earned-single on
the next build. This is the "agent fleet resolves the grey zone, human only the rare residue" model.

---

### Guards (report-only, never auto-fix)

- **`reconciler.py`** — audits `clean → normalized → mapped` per shelf: every mapped `source_id` must
  exist in clean data (**no invention**), and it accounts for every normalized item (a same-platform
  collision keeping only the cheaper is the one legitimate "drop", reported explicitly). Writes
  `reconciliation_report.md` with PASS/FAIL. It **only reports** — fixes are escalated, never auto-applied.
- **`completeness_guard.py`** — flags a field ~0% on one platform but present on others (extraction gap).
- **`healthcheck.py` / `preflight.py`** — pre-run sanity.

---

## 6. The publish gate (`publish_gate.py`) — "safe to show?"

Nothing goes to a stakeholder unless this exits **0 (GREEN)**. It makes "verify before showing"
automatic. It runs six checks over every processed shelf:

| Check | What it proves |
|---|---|
| **A. CONVERGED** | re-runs every mapper; the counts must be **identical** before/after (no mid-flight state, no un-applied feedback) |
| **B. NO STALE HELD** | every current held pair has a stage-5 cascade verdict (nothing left un-cascaded) |
| **C. FEEDBACK APPLIED** | every cascade-**matched** pair is actually unioned; every cascade-**single** released |
| **D. COUNTS RECONCILE** | `matched + single + held = total` per shelf (internally consistent) |
| **F. GLOBAL DEDUP PRESENT + FRESH** | regenerates stage-3.5 dedup and requires `products_global.json` to be **newer** than the `mapped.json` it was built from (staleness guard) |
| **E. REGRESSION** | the regression test(s) pass (e.g. `tests/test_flavour_tail.py`) |

On GREEN it prints the **deduped** headline (from `products_global.json`) and *also* prints the per-shelf
sums explicitly labelled **"do NOT quote"**. On RED it lists exactly which checks failed and exits 1.

**Why "GREEN ≠ CLEAN":** the gate proves the numbers are *consistent*, not that a match is *correct in the
real world*. A gate checking arithmetic can never notice "Sprite competing with Sprite" — that needs a
consumer (the rival engine) or a field audit. Correctness is a separate discipline (gold-set,
`data_sanity`, field audits) layered on top.

---

## 7. Key algorithms, consolidated

### 7.1 Attribute normalization
- **Quantities** are always stored in **base units** (ml / g / piece / m) via a config-driven unit map
  (`units.json`); multipliers convert `L→ml×1000`, `kg→g×1000`, `dozen→12`, etc. Unknown units are
  **flagged, never defaulted**. Display L/kg is a downstream concern only.
- **`canonical_brand` / `company`** solve the "one brand → many strings" mess *additively*. `norm_brand`
  is left untouched (so the matcher's existing grouping can't regress); `canonical_brand` is a **new**
  field that collapses `kitkat`/`kit-kat`/`nestle kitkat` → `KitKat` **without** merging different brands
  (`5 Star ≠ Fuse`), via an AI-clustered map (`brand_canonical.json`, ~178 keyed entries). `company`
  comes from `brand_registry.json` (~999 brand entries → owning parent + product lines), learned once by
  AI and cached; normalization only *looks it up*. Blank company stays blank — never guessed.

### 7.2 CLIP image embeddings
- One L2-normalized `clip-ViT-B-32` vector per listing, cached in `_embeddings.npz`, model swappable.
- Used two ways: (1) mapper **candidate generation** — cosine ≥ 0.80 is one of three tickets to nominate
  a brand-mismatch pair to the judges; (2) **vision judges** read the *actual photos* (not the cosine) for
  the final call. Image is always a *scout / witness*, never the gatekeeper — the objective gates
  (size/pack/flavour/sugar) are blind to it and can never be overridden by it.

### 7.3 Grouping listings into products
- **Block** by `(family, size, pack)` → compare only cross-platform pairs inside a block → pass the gate
  set → **union-find** the matches (plus fed-back confirmed merges) → connected components = masters →
  golden title + stable `CLY` id. Then **stage-3.5 union-find across shelves** on shared listings →
  distinct global products.

### 7.4 The double-verify AI judge
- **Two independent stances (neutral + adversarial) must agree** for any auto-decision; the cluster
  variant confirms two items same **only if both judges group them together**; the held gate uses
  **2-of-3** (fresh-reason + web + vision). Cheap models, batched, low effort, parallelized. The AI's job
  is *accuracy on the grey zone*, not to re-derive the arithmetic.

### 7.5 Global dedup (stop double-counting)
- Share-a-listing ⇒ same product, unioned across shelves. This is the ONLY thing that produces a legal
  headline count. It is the fix for a **recurring** counting bug (per-shelf sums measured 802→769 and
  8,901→7,699 when deduped).

---

## 8. The veda knowledge layer (`garuda-veda/`)

The brain. The `.py` code holds **no** matching knowledge — it reads everything from `garuda-veda/` at
runtime through `veda.py` (with graceful built-in fallbacks if a file is missing). When veda learns
(a file is updated), the next run auto-uses it. Key files:

| File | Contents | Consumed by |
|---|---|---|
| `data/brand-aliases.json` | raw-brand → canonical string (`thumsup→thums up`, `coke→coca-cola`) | normalizer `norm_brand` |
| `data/variant-config.json` | `flavours[]`, `flavour_synonyms{}`, `zerosugar/diet/light` tokens & phrases, `price_disagree_ratio` (1.35) | normalizer + mapper gates |
| `units.json` | unit → `[family, base_unit, multiplier]` (India Legal Metrology aligned) | normalizer `parse_qty` |
| `brand_registry.json` (~999) | brand → `company` (+ confidence/evidence) + `sub_brands[]` | normalizer `company`/`sub_brand` |
| `brand_canonical.json` (~178) | `company\|\|brand` → canonical brand | normalizer `canonical_brand` |
| `data/formulation-axis.json` | add-in axes (malai / masala / probiotic / organic …) | normalizer `add_in`, mapper tiers |
| `data/competitor-sets.json`, `parent_company.json`, `segment_families.json`, `categories/` | rival + segmentation knowledge | rival engine (separate) |

Human-readable companions (`.md`) explain the machine-readable JSONs. The knowledge is **append-only**
and grows via a *surface → suggest → decide → encode* loop: a new category surfaces new edge cases
(expected), which become a rule + a guard + a regression test.

---

## 9. Output shapes (the data contract)

**Normalized listing** (`normalized.json`, one per app listing) — the ID card, ~30 fields; see §5. Load-
bearing keys downstream: `platform, source_id, norm_name, norm_brand, canonical_brand, company,
qty_ml_or_g, qty_unit, qty_family, pack_count, flavour, sugar, add_in, form, price, mrp, in_stock`.

**Master product** (`mapped.json`, one per real product on a shelf):
```json
{
  "master_id": "CLY0000443",
  "display_name": "Sprite Lemon · 2.25 L",
  "brand": "sprite", "company": "Coca-Cola", "variant": "lemon+lime",
  "qty_ml_or_g": 2250, "pack_count": 1,
  "platforms": ["blinkit","instamart","zepto"], "n_platforms": 3,
  "matches":  { "blinkit": {"source_id","price","mrp","in_stock","name"}, "instamart": {…}, "zepto": {…} },
  "extras":   [ … same-platform collisions kept, never dropped … ],
  "confidence": 0.9,
  "review_status": "auto",              // auto | agent | human | single
  "flag_reason": null                    // e.g. "prices disagree 40% across platforms — verify"
}
```

**Deduped global product** (`products_global.json`, the count source): same fields + `cat`, `sub`,
`type` (`matched`/`single`/`held`), `shelves[]`, `n_shelves`, a flattened `listings[]`. The file header
carries `distinct_products`, `merged_duplicates`, `counts`, and freshness timestamps.

---

## 10. Testing & the gold-set harness

- **Gold set** (`tests/goldset/flipped_pairs_labeled.json` + `rescore_gate.py`): 124 cross-app pairs the
  distinctive-token gate *split* that the old vocab-only mapper had *merged*, each labelled SAME/DIFF by
  an adversarial review. The scorer tracks three quantities after any mapper/veda change:
  ```
  OVER-MERGE  (gold=DIFF, now merged)  → MUST stay 0   (precision guard)
  OVER-SPLIT  (gold=SAME, split)       → drive toward 0 (recall cost)
  CORRECT-SPLIT (gold=DIFF, split)     → the wins
  ```
  Locked baseline: over-merge **0**, over-split **8/124** (~4% recall floor for the gate alone), master-
  level blobs **126 → 14**. Pushing over-split below ~8 re-introduced over-merge, so ~4% is treated as the
  safe recall floor for the gate; deeper gains need normalizer size fixes + veda vocabulary growth, not a
  riskier gate.
- **Regression suite** (`tests/`): `test_flavour_tail.py` (run by the publish gate), `regression_test.py`,
  `test_multipack_size.py`, `test_size_standards.py`, etc., plus per-category `ground_truth_*.json` and
  `accuracy_check.py` (precision + recall). Historical measured result on the first shelf: 100% precision
  and 100% recall on a 14-pair labelled soft-drinks set — a *small, hand-verified slice*, not a catalog-
  wide guarantee.

---

## 11. The counting rule (read this before quoting any number)

The apps list the same product on 2+ shelves, so **summing per-subcategory files double-counts**
(measured 802→769 matched, 8,901→7,699 products). The **only** legal sources of a headline number are:

1. `garuda-intel/products_global.json` (written by stage-3.5 dedup), or
2. `python3 garuda/src/publish_gate.py` (which regenerates and prints the deduped headline).

Per-shelf `mapped.json` sums exist and are valid for *shelf-level* views, but must **never** be quoted as
a catalog headline. This bug has recurred; the dedup stage + the gate's freshness check exist specifically
to prevent it.

---

## 12. Known limitations & backlog (high level)

The engine is deliberately **frozen** as the protected foundation; issues are *tracked*, not hot-patched,
and are meant to be resolved in **one dedicated pass validated against the gold set** (so a rushed change
never regresses the matcher). The first real consumer (the rival engine) surfaced most of these — which is
the system working as intended: *you only discover whether data is correct when something depends on it.*

**Matching / normalization (from `MAPPING_ENGINE_BACKLOG.md`, tracked):**
- **M1 — brand-string fragmentation.** `norm_brand` lowercases + exact-alias only, so `kitkat` /
  `kit-kat` / `nestle kitkat` / degenerate `nestle` are 4 strings for 1 brand (~44 companies / 178
  strings for ~117 real brands). Mitigated by the additive `canonical_brand` field; **pending: have the
  mapper group by `canonical_brand`** (needs gold-set validation).
- **M2 — cross-platform under-grouping.** Same product on 2 apps shown as two "only you" products because
  the split `norm_brand` (and unhandled spelling/abbreviation variants — `Otoki↔Ottogi`,
  `Tbh↔To Be Honest`) prevented grouping. Fix rides on M1 + fuzzy brand dedup.
- **M3 — type-label granularity** (rival-side taxonomy, not identity matching).
- **M4 — `other` catch-all too broad** (rival-side pooling).
- **M5 — blank `form` leaking into "only you"** (a blank-form SKU should be held, not published as single).
- **M6 — form detector substring-matches without word boundaries** (`can` matched inside "Cotton Candy",
  "Pecan"). Harmless while form-gating is off, but must be `\bcan\b` before form is ever gated on.

**Recall floor (from `MAPPER_FIX_STATUS.md`):** ~8/124 gold over-splits remain — roughly 3 are genuinely
different sizes (correctly split; the gold labeller was lenient on size), 2 are measurement noise, 3 are
edge cases where every attempted fix re-introduced over-merge. Several are a **normalizer size-parse**
issue (e.g. `150g` meaning `75g×2` vs `1000g` block differently), not a gate issue.

**Deferred engine steps:**
- Regenerate `_shown_groups` per shelf via the 2-judge split stage now that masters are clean (needs the
  judge run).
- Sub-brand gate remains **off** by design (word-order instability) — a useful field, not a gate.
- `company` filled on ~89% of products; `sub_brand` intentionally parked (~9%). Blank is normal, not a bug.

**Data / scrape gaps (for the data-collection team, tracked — not engine bugs):**
- **D1 — empty pack structure** (missing `pack_text`/pack count; Instamart `quantityDescription` blank,
  Blinkit no net weight) → per-unit size sometimes uninventable → some mid-size packs *fail safe* to held.
- **D2 — off-shelf items** filed under the wrong shelf (whiteners/probiotics in *milk*, vanaspati in
  *ghee*).
- **D3 — wrong `pack_count` scrape flags** (single hero-shots tagged pack-of-N).
- **D4 — scraper name aliases / brand typos** (Kannada aliases, "Nestl munch").

**Architectural direction (not yet built):** move from "AI judges everything while data is small" to a
cheap filter in front of the agent fleet (judge only the grey ~10%), event-driven incremental matching
(match only new/changed listings, not the whole catalog daily), and a self-tightening loop that shrinks
manual work over time. Accuracy-first sequencing means these are cost/scale upgrades layered on later —
they must never lower accuracy.

---

## 13. Operating the engine (quick reference)

Per shelf, selected by `GARUDA_SUBCAT=<subcategory>` (raw paths from `subcategories.py`):

```bash
# stage 1 — extract (per platform)
GARUDA_SUBCAT=soft-drinks python3 garuda/src/blinkit_extractor.py
GARUDA_SUBCAT=soft-drinks python3 garuda/src/instamart_extractor.py
GARUDA_SUBCAT=soft-drinks python3 garuda/src/zepto_extractor.py
# stage 2 — normalize + 2b embed
GARUDA_SUBCAT=soft-drinks python3 garuda/src/normalizer.py
GARUDA_SUBCAT=soft-drinks python3 garuda/src/embed_listings.py
# stage 3 — map (the brain)
GARUDA_SUBCAT=soft-drinks python3 garuda/src/mapper.py
# stage 4 — judges (prep → workflow agent → apply); stage 5 — cascade (prep → workflow → apply)
#   the .workflow.js runners orchestrate the neutral/adversarial (stage4) and 3-check (stage5) agents
# stage 3.5 — global dedup (the count source)
python3 garuda/src/dedup_products.py
# the gate — must be GREEN before anything is shown (it re-runs mappers + dedup + regression)
python3 garuda/src/publish_gate.py        # exit 0 = GREEN, exit 1 = RED
```

Strict order: **stages 1→5 → 3.5 dedup → publish-gate GREEN → (only then) rival mapping**. The mapper is
run repeatedly because it consumes stage-4/5 verdicts as feedback; the gate's convergence check confirms
the loop has settled.

---

## 14. File index (the identity engine)

| Concern | File(s) |
|---|---|
| Config (shelf→raw paths) | `garuda/src/subcategories.py` |
| Knowledge loader | `garuda/src/veda.py` → `garuda-veda/**` |
| Stage 1 extract | `garuda/src/{blinkit,instamart,zepto}_extractor.py` |
| Stage 2 normalize | `garuda/src/normalizer.py` (+ `normalize_part2.py`) |
| Stage 2b embed (CLIP) | `garuda/src/embed_listings.py` |
| Stage 3 map (brain) | `garuda/src/mapper.py` |
| Stage 3.5 dedup | `garuda/src/dedup_products.py` → `garuda-intel/products_global.json` |
| Stage 4 judges | `garuda/src/judge_prep.py`, `judge_apply.py`, `judge_apply_split.py`, `stage4_judges.workflow.js` |
| Stage 5 cascade | `garuda/src/cascade_prep.py`, `cascade_apply.py`, `stage5_cascade.workflow.js` |
| Publish gate | `garuda/src/publish_gate.py` |
| Guards | `garuda/src/reconciler.py`, `completeness_guard.py`, `healthcheck.py`, `preflight.py` |
| Gold-set / regression | `garuda/tests/goldset/rescore_gate.py`, `garuda/tests/*.py` |
| Ownership & backlog | `garuda/ENGINE_OWNERSHIP.md`, `garuda/MAPPER_FIX_STATUS.md`, `garuda/MAPPING_ENGINE_BACKLOG.md` |
| Design narrative | `MAPPING.md`, `garuda/README.md`, `garuda/AGENTS.md`, `garuda/CONSTITUTION.md` |

---

*Grounded in the code and docs at handoff. Where the code and an on-disk output disagree, the code is the
contract — re-run normalize+map+dedup+gate to refresh a shelf. When in doubt about which engine a file
belongs to, read `garuda/ENGINE_OWNERSHIP.md` first.*
