# RIVAL ENGINE — Deep Dive (Competition Engine)

**Audience:** the incoming technical owner (CTO). **Purpose:** a complete, code-grounded transfer of the
rival engine — what it does, every stage, the exact rival rules, the config-driven model, and the QA layers
that keep it honest. Everything here is drawn from the actual code under `garuda/src/rival/` and the config
under `garuda-rival-veda/`. **This document names work, not people.**

Companion docs: [`README.md`](README.md) · [`MAPPING_ENGINE.md`](MAPPING_ENGINE.md) · [`LEARNINGS.md`](LEARNINGS.md).
The authoritative in-repo spec is [`garuda/src/rival/RIVAL_PIPELINE.md`](../garuda/src/rival/RIVAL_PIPELINE.md)
(locked); the backlog is [`garuda/src/rival/RIVAL_IMPROVEMENTS.md`](../garuda/src/rival/RIVAL_IMPROVEMENTS.md).

---

## 1. What the engine's job is

The rival engine answers exactly **one question, per product**:

> **"Which OTHER products would a shopper genuinely buy INSTEAD of this one?"** — i.e. which products
> *substitute* for it, across need / type / flavour / size / price tier / pack occasion / form.

The mapping engine answers *identity* ("are these listings the SAME product?"). The rival engine answers
*competition* ("which DIFFERENT products compete?"). These are opposite questions, so the rival engine owns its
own code, config, labels, output tree, and gate — a tool shaped for "same product" is the wrong shape for
"competing product" (`rival_paths.py` header).

### 1a. It doubles as the QA layer of the mapping engine

The rival engine is the **first real consumer** of mapped data, and that is deliberate. A producer can only
check its *own* arithmetic ("do my counts reconcile? did I converge?") and the answer is always yes. A consumer
asks the question the producer cannot ask itself: **"does this answer make sense in the real world?"** — Sprite
competing with Sprite is obviously absurd to a human and completely invisible to a gate that checks arithmetic.

Building rivals is what surfaced (and continues to surface) real upstream bugs the mapping engine's own gates
could never see:

- the engine's **brand-normalization inconsistency** — one brand stored as many strings (`kitkat` / `kit-kat` /
  `nestle kitkat` / `nestle`), producing products shown rivalling **themselves** (`RIVAL_IMPROVEMENTS.md` IMP-8,
  `RIVAL_PIPELINE.md` L8/L11).
- **scraper brand/pack errors** and **inconsistent size encoding** (per-unit vs pack-total) — IMP-11.
- a **stage-3 recall-miss / under-grouping** class (same product listed twice not deduped across apps) — surfaced
  as false "only you" claims.

The rule that falls out of this: when the consumer trips, **fix the ROOT upstream** (the mapping-engine branch),
never patch around it in the rival consumer. Rival-side fixes for upstream bugs are explicitly flagged as
band-aids (e.g. IMP-8c → the real fix is IMP-8/L11 at the normalizer).

### 1b. The isolation contract (hard rule)

```
Rival READS mapping OUTPUTS (read-only).  It NEVER writes them and NEVER imports mapping code.
  reads:   garuda-intel/<cat>/<sub>/normalized.json      (per-listing attributes)
           garuda-intel/<cat>/<sub>/_embeddings.npz       (CLIP image vectors, for form)
           garuda-intel/products_global.json              (OPTIONAL cross-check only)
           garuda-veda/brand_canonical.json               (SHARED veda data, not code)
  writes:  garuda-rival-intel/<cat>/<sub>/...             (its own output tree)
           garuda-rival-veda/...                          (its own knowledge/config)
```

Why never `import mapper`: the mapping modules **execute on import** and would rewrite engine outputs. If engine
logic is genuinely needed, the small helper is **copied** into `rival/` with a resync header
(`# COPIED FROM <file>:<fn> on <date> — resync if the original changes` — see `rival_paths.size_label`,
`rival_paths` PINCODE/paths block). After `rival_paths.py`, the rival engine crosses the mapping boundary only
via **data**, never code — which makes a future repo split "move one folder."

All the shared path/config/helper logic lives in **`garuda/src/rival/rival_paths.py`** (zero engine imports).

### 1c. Two-level identity (nothing invented)

| Level | Key | Where minted |
| --- | --- | --- |
| **listing** | `platform\|source_id` (`riv_listing_id`) — natural, already unique/stable | Stage 1, copied from the data |
| **product** | `CLY-RIV-000000` (`cly_riv_id`) — assign-once, reuse-forever, globally unique | Stage 3, from a persistent registry `garuda-rival-intel/rival_catalog.json` |

The mapping engine's `cly_id` is **deliberately not used** — it collides across different products (measured:
one engine `cly_id` held Coca-Cola Zero + Cherry Zero + Cherry Float; Mountain Dew Black shared one with Blue
Shock). Rival does its **own grouping** whose key includes `form`, so a 300ml can and a 300ml bottle stay
distinct (the engine lacks form and would merge them — critical for ghee-class shelves).

---

## 2. The pipeline at a glance

Every subcategory (`GARUDA_SUBCAT=<sub>`) is onboarded the same way. Stages are separate scripts, run in order.

```
  garuda-intel/<cat>/<sub>/normalized.json   (mapping-engine output — read only)
        │
        ▼
  [1] stage1_extract.py    LISTINGS: clean 1 row/listing, fix image URLs, carry price as a fact
        │   → rival_clean.csv
        ▼
  [2] stage2_enrich.py     the 3 DECISION FIELDS: type · flavour · form
        │   ├─ type/flavour ← AI-label cache (product_types_<sub>.json); unlabelled → agent pass
        │   └─ form ← CASCADE  (form_brain > text > CLIP > Claude-vision > blank)
        │       rival_form.py · form_brain.py · stage2_vision.py
        │   → rival_enriched.csv   (every field carries a SOURCE + confidence)
        ▼
  [3] stage3_group.py      listings → DISTINCT PRODUCTS (exact key incl. form), mint CLY-RIV ids
        │   → rival_products.csv / .json   (platforms + per-app prices)
        ▼
  [3.5] stage3_5_bandsetter.py   DATA-DERIVE this shelf's size band + price-tier cutoff
        │   → bands.json
        ▼
  [PR] pack_resolver.py    PER-UNIT truth for multipacks (pack_text 'NxM' > name > AI-vision > pack_count)
        │   → pack_units.json   (unit_size, unit_count, unit_price, is_multi, resolved)
        ▼
  [4] stage4_map.py        FIND RIVALS with the locked rules; bucket every product; split output
        │   → rivals_matched.csv · rivals_uncontested.csv · rivals_form_unconfirmed.csv
        │     · rivals_cross_tier.csv · rivals.json
        ▼
  [5a] stage5_gate.py      INDEPENDENT re-derivation of every rule (CONSISTENCY) → GREEN / RED
  [5b] stage5_review.py    the review HTML (browse each product beside its rivals) + FILTER_PAGE.html
        ▼
  [6] stage6_review.py     QA AUDIT (CORRECTNESS): every encoded lesson as a check + an AI "think-like-a-
                           skeptic" pass over a sample → REVIEW_REPORT.md
```

**The crucial split between [5a] and [6]:** the **gate proves the rules were applied CONSISTENTLY** — it is
always GREEN, because it is the producer checking its own arithmetic. It *cannot* catch a wrong **decision**
(e.g. `form_matters=false` on a shelf where bottle ≠ pouch) or a real-world-absurd rival. The **review agent
(stage 6) audits CORRECTNESS** against everything we've agreed — an independent consumer. **GREEN ≠ CLEAN.**

---

## 3. Each stage — I/O and logic

### Stage 1 — `stage1_extract.py` · EXTRACT + CLEAN (deterministic, no AI)

- **In:** `normalized.json` (mapping stage-2 output). **Out:** `rival_clean.csv` — one row per **listing**.
- **Key decisions encoded:** rival works on **listings, not the engine's products** (the engine `cly_id`
  collides); the listing key is `platform|source_id` (nothing invented); **price is carried as a fact only**,
  never analysed or filtered here.
- **Cleaning:** `clean_image(platform, url)` fixes the broken-photo bug — Instamart stores a bare Cloudinary id
  and Zepto a bare path; both are prefixed to real CDN URLs (Blinkit already stores full URLs). Exact-duplicate
  listing rows (same `platform|source_id`) are collapsed to one; `has_price` / `has_size` flags are set.
- **Columns are ordered so the rival-decision block leads** (type/flavour/form/sugar/size/pack), then
  provenance, then price facts, then secondary/audit fields. `type`/`flavour`/`form` are blank here (copied
  from the engine if present) — Stage 2 fills them, but the column positions are set here so both files line up.
- **Guarantee:** `assert` that `riv_listing_id` is unique.

### Stage 2 — `stage2_enrich.py` · ENRICH the 3 decision fields

The whole rival mapping rides on **type · flavour · form**, so this stage makes them correct. Four duties:

1. **LABEL type + flavour** from the AI-label cache `garuda-rival-veda/product_types_<sub>.json`
   (`{name: {type, flavour, confidence}}`). Day-1 learn / day-100 free lookup: it **reads** the cache; names not
   in it are written to `_stage2_unlabelled.txt` so an agent labels only the new ones. Type comes from a
   **controlled vocabulary** per shelf (never invented). Source is honestly tagged `rival-ai-label` (not
   "verified" — these are AI labels, web-checked only when the cache was first built).
2. **FILL form** by running `rival_form.py` (the cascade — see §4).
3. **VERIFY** — prints coverage, label-confidence histogram, and the form **text-accuracy** number; low/medium
   labels are flagged to `_stage2_review_labels.csv`. **Hard stop** (`exit 1`) if type coverage < 95% or flavour
   < 50% — *do not map on rubble*.
4. **WRITE** `rival_enriched.csv` — every field carries a **source** and **confidence**, so before mapping you
   can see what was checked vs inherited. Blank stays blank; never guessed.

### Stage 3 — `stage3_group.py` · GROUP listings → distinct products

- **In:** `rival_enriched.csv`. **Out:** `rival_products.csv` / `.json`.
- **`gkey(r)` = exact match on** `norm_brand + type + flavour + sugar + size + pack_count + form`. This is
  **identity, not competition** — EXACT (not the rival bands): Coke Zero ≠ Coke Diet here (different products);
  they only become *rivals* in Stage 4. A blank form does **not** split; only a *known different* form does.
- **`cly_riv_id`** is minted from the persistent registry `rival_catalog.json` (`riv_id(key)`: assign-once by a
  stable hash of the group key → same product keeps the same id across runs; new products just get the next
  number). One registry across all subcategories → globally unique ids.
- **Per product it records:** the platforms it's on, **per-app prices** (cheapest listing per platform — a fact
  carried, never filtered), min price, mrp, listing ids, `n_listings`, and a representative (cheapest) listing's
  name/image.
- **Safety nets:** a `norm_name` divergence flag (same key but clearly different names → `_stage3_name_flags.csv`,
  never silently merged); an `assert` on id uniqueness; and a **cross-check vs the engine's grouping count**
  (sanity validator only — flags if it diverges by >5, never blocks).

### Stage 3.5 — `stage3_5_bandsetter.py` · DATA-DERIVE the bands (deterministic, no AI)

Each shelf has its own size ladder and price structure, so the tolerances that decide "same size" and "same
price tier" are **derived from that shelf's own data**, not one global magic number. **Out:** `bands.json`.

- **SIZE band (`size_delta`):** the natural break in the size-ladder's gaps. Rungs = sizes carried by ≥2 products
  (ignoring one-off odd sizes). It looks only at gaps ≤30%, sets the band at the biggest absolute jump in that
  region (the "rounding-noise vs real-step" valley — 195≈200 merges, 250≠300 stays), then **clamps to
  [0.10, 0.20]**.
- **PRICE tier cutoff (`price_ratio`):** a conservative max/min ratio that kills the "₹100 vs ₹300" cross-tier
  wrong rival. It scans the price ratios of candidate pairs (same slot, same size band, different brand). The
  ratio distribution is **smooth (no valley)**, so any cutoff slices through pairs — therefore it leans
  conservative: `max(2.5, min(3.5, p98))`, **floored at 2×** so moderate gaps stay (a 30%-cheaper rival is the
  INSIGHT, never hidden). Cross-tier drops are counted, never silent.
- **Optional agent advice:** if `bands_advice.json` exists (an advisor agent that read this shelf's full
  distribution), its value is used but **CLAMPED** (size [0.08, 0.30], price [1.4, 4.0]) so a hallucinated band
  can never break the shelf. The pattern is **agent advises · rule clamps · gate re-verifies · agent unsure →
  formula.**
- Precedence for reads (`rival_paths.size_delta` / `price_ratio`): `bands.json` (data-derived) > a hand-set
  `rival_config.json` entry > default.

### Pack resolver — `pack_resolver.py` · PER-UNIT truth for multipacks

The reason multipacks are hard: pack structure is encoded **inconsistently** across the scrape — the same
12-pack appears as `qty=60g × pack12` (clean), `qty=840g × pack1` (units baked into qty), and `qty=840g × pack2`
(hybrid) — so per-unit size and price can't be trusted. But the platform **already states the pack**: `pack_text`
says "2 x 300 g" (count AND per-unit size) for ~71% of multipacks (agreeing with qty 98%). This stage recovers
the canonical per-unit truth. **Out:** `pack_units.json` = `{cly_riv_id: {unit_size, unit_count, unit_price,
is_multi, source, resolved}}` + `pack_residual.json` (the AI work-list).

**Layered resolution (platform truth first, inference second, AI last)** — `resolve()`:

| Tier | Signal | Yields |
| --- | --- | --- |
| 0 · single | `pack_count==1`, not multipack | unit = qty (trivially true) |
| 1 · `pack_text N x M` | "2 x 300 g" in pack_text (~100%) | count **and** per-unit size, EXPLICIT |
| 1b · pack_text single + count | plain "300 ml" + a count from name/pack | unit = stated size, count from name |
| 2 · reconcile | qty + count + shelf size prior | pick qty (per-unit) or qty/count (total) that lands in range |
| 3 · AI vision | residual — read the pack PHOTO | count + legible per-unit read |
| else | unresolved | stays `missing-data` (a tiny honest tail) |

- **COUNT priority:** name `Pack of N` (the SKU title is authoritative) > AI-vision count > `pack_count`.
- **The AI vision pass earns its keep two ways** — a few legible per-unit reads, and (bigger) **correcting wrong
  `pack_count` scrape flags**: many single-unit hero shots are tagged pack-of-2/3, so a vision `count=1` turns a
  false-multipack back into a scorable single. (Flow mirrors the vision helpers: `pack_resolver.py` → `prep` →
  spawn a pack-vision agent per batch → `ingest`.)
- **Hidden-multipack guard `_guard_single()`:** on a **unit-based shelf** where the config declares
  `single_max_ml_g` (e.g. noodles 500), a "single" whose size exceeds the biggest a real single reaches is a pack
  hiding in the size (Maggi 840g `pack_count=1` = really a 12-pack). It is **quarantined** to `missing-data`
  (blank beats wrong), never scored as an 840g single. Fires **only** where the shelf declares `single_max`, so
  genuine large singles (a 5L oil bottle) are untouched.
- **Result of the L9→L10 journey:** the "quarantine every multipack" approach parked 32% of the catalog;
  the pack resolver drops that to ~0.04% and lets multipacks score **multi-vs-multi on the per-unit basis** (a
  12-pack rivals a 6-pack of the same product). The residual honestly stays in `missing-data`.

### Stage 4 — `stage4_map.py` · MAP (find rivals — the one job)

For each distinct product, find the products it competes with (rivals are de-duplicated for free because Stage 3
already made distinct products). It loads per-unit truth from `pack_units.json`, name-facets from config, and the
canonical brand, then applies the locked rules (§5). **Out:** the four CSVs + `rivals.json`.

Core predicates:
- `_slot_size(me, o)` — same competitive **slot**: everything except form and price (different brand via
  `same_family`, same type/flavour/sugar-tier, name-facet bands equal where both stated, same pack occasion,
  per-unit size within the derived band, both `resolved`).
- `_price_ok(a, b)` — same price tier (unknown price on either side → don't filter).
- `is_rival` = `_core_match` (slot + price) **and** (if `form_matters`) both forms known and equal.
- `unconfirmed_counterpart`, `is_cross_tier` — for the held / cross-tier buckets.

It buckets each product (see §6), applies the **R1 duplicate guard** (see §8), then writes the split output.

### Stage 5a — `stage5_gate.py` · GATE (independent CONSISTENCY re-derivation)

Nothing reaches a stakeholder unless this is GREEN. It **does not trust `stage4_map.py`** — it re-derives every
pair with **its own copy of the rules**, so a bug in the mapper cannot pass its own homework. The pairing is
*definitional*, so re-deriving the rule **is** the verification (no AI on the pairs; the AI-verified inputs are
the Stage-2 type/flavour/form). Seven checks:

| Check | What it proves |
| --- | --- |
| **G1 FRESH** | `rivals.json` newer than the `rival_products.csv` it was built from |
| **G2 RULES HOLD** | re-derive every emitted pair: different-brand (`same_family`) + same type/flavour/sugar-tier + name-facet bands + pack occasion + **symmetric** size band + STRICT form + price tier |
| **G3 NO SELF** | no product is its own rival; no rival shares the product's brand family |
| **G4 NO DUP** | no rival appears twice in one product's list |
| **G5 NO SILENT DROP** | every Stage-3 product appears in the output (incl. zero-rival) |
| **G6 IDS** | `cly_riv_id` unique across products |
| **G7 UNCONTESTED EARNED** | no emitted pair has a blank form; AND no "uncontested" product has (a) its own form blank, (b) a same-slot counterpart whose form is unread, or (c) a fully-valid same-known-form rival that actually exists — the guard "single must be earned" rides on this |

It also **surfaces (does not verify) the price band** — the cutoff is a judgment the gate reads from the same
`bands.json` stage 4 used, so GREEN only proves it was applied consistently; it prints the value and flags when
too many drops sit in a dense borderline region. It writes `gate_status.json` (read by the dashboard/index),
exits 0=GREEN / 1=RED.

### Stage 5b — `stage5_review.py` · the REVIEW page

Self-contained `RIVAL_REVIEW.html` — each product card shows its photo/attributes beside its rival cards, so
"why is this a rival?" is answerable at a glance, with filters (type/flavour/brand/form/pack/status/platform) and
honest empty-state copy per bucket (only-you / held / missing-data messages spelled out). It also (re)generates
`FILTER_PAGE.html` — the **foundation view** (browse the shelf by Type/Flavour/Brand/Form/Platform, **no
rivals**, generic, no shelf-specific hardcoding). Two different files, never mixed; every shelf gets both.
`build_index.py` ties all shelves together into `garuda-rival-intel/INDEX.html` (per-shelf counts only — never a
summed grand total, because the same product sits on 2+ shelves and summing double-counts).

### Stage 6 — `stage6_review.py` · QA AUDIT (independent CORRECTNESS)

The point of stage 6 is to catch what the gate structurally cannot: **wrong decisions and real-world-absurd
answers**, and to hand a feedback report to the reviewer *before* they review. Two parts:

- **Part 1 (deterministic):** every encoded lesson becomes a check (A–J below), each mapping to a bug we've hit.
  The review only gets *stronger* as we encode more.
- **Part 2 (AI pass):** reads `review_packet.json` (a hashed, deterministic sample of matched pairs, uncontested,
  cross-tier) and **thinks like a skeptical reviewer** — flags questionable decisions, absurd rivals, label
  errors, deviations. Flow: run the script → spawn the AI agent → `review_ai.json` → `stage6_review.py ingest`
  merges the findings into `REVIEW_REPORT.md`. (Proven: it flags the `form_matters=false` mistake as HIGH, and it
  reads NAMES not norm_brand, so it caught the self-rivals the gate — re-deriving from the same broken field —
  reported as zero, L8.)

| Check | Lesson it guards |
| --- | --- |
| A · form gate | no bottle/pouch/tin mixing (ghee/oil); if `form_matters=false` yet ≥2 forms present → **HIGH decision flag** |
| B · price-tier cutoff | borderline-drops in a dense region → the ratio is a proxy, note before showing |
| C · no silent drops | every product bucketed (matched+uncontested+held+... = total) |
| D · self / same-brand | the Sprite-vs-Sprite class must be 0 |
| E · "only you" is a claim | review the uncontested % |
| E2 · false only-you vs cross-tier | a product can't be "only you" AND someone's cross-tier peer |
| E3 · under-grouping | same name+size+pack split into >1 product = a duplicate → false single (the true root) |
| F · label confidence | type/flavour are AI labels, not web-verified per run |
| G · brand-slot sanity | brand's first word should appear in the name (the brand-slot bug) |
| H · grouping vs engine | POC-grade honesty on the divergence |
| I · per-shelf decisions | surfaces `form_matters` / `trust_clip` / bands for human eyes |
| J · form-coverage regression | tracked against a per-shelf high-water mark (`form_hwm.json`); flags HIGH if it drops >2 pts (L2b) |

---

## 4. The FORM cascade (text → CLIP → vision, resolved only where form is a real price tier)

Form is the hardest of the three decision fields (frequently blank — only ~29 of 397 soft-drink listings state
it in text) and the most consequential (a wrong form → a wrong rival, or a false "only you"). The cascade
combines four sources, spread across `rival_form.py` (orchestrator), `form_brain.py`, and `stage2_vision.py`.

**Effective priority (highest wins):**

```
  TEXT (app's own words)   — always wins; it's the app's own statement, never overridden
     │  text_form(): matches the shelf's OWN form names, then safe synonyms.
     │  Material words (PET) ignored — the SHAPE word decides ("PET Jar" = jar).
     ▼
  FORM BRAIN (form_brain.json)  — an AI brain that reasons with a per-shelf PRIOR + skepticism + the
     │  image, overrides CLIP/vision on look-alike errors (a flat foil bag CLIP called 'can' → pouch),
     │  EXPLAINS every call, leaves the truly-unclear BLANK. Runs on the DOUBTFUL subset only
     │  (minority forms + blanks, or ALL for a common-form swap). Never overrides TEXT.
     ▼
  CLIP zero-shot (rival_form.py)  — free/offline: classifies the CLIP image vectors the engine already
     │  computed (_embeddings.npz) against the shelf's form phrases. A label is kept ONLY when the
     │  winner beats runner-up by MARGIN (swept + measured against text controls; 0.01 chosen = last
     │  perfect point). ONLY runs where trust_clip_form=true.
     ▼
  CLAUDE VISION (form_vision.json)  — reads the bundle/box/lifestyle shots CLIP abstains on. Built once
     │  per shelf by spawning vision agents over the blanks WITH HIDDEN TEXT-FORM CONTROLS: the agents
     │  don't know which are tests; if verdicts disagree with the text on controls, ingest REFUSES
     │  (accuracy must clear the bar, default 90%). Measure, never assume.
     ▼
  BLANK → HELD  (form-unconfirmed bucket; never guessed, never mixed, never "only you")
```

**Per-shelf CLIP trust is measured, not inherited (`trust_clip_form`):** CLIP reliability is shelf-specific.
On drinks (can/bottle obvious, ~100%) CLIP stays on. On form-critical look-alike shelves (ghee jar/tin/pouch
~84%; cookies ~71% — flat pouches look box-like; noodles 56% photo-vs-text agreement; ketchup 42%) CLIP is
**switched off** and vision is the reader. The signal is data-driven: stage 2 prints "photo agreed with text: X%"
against text controls — below ~90% ⇒ flip `trust_clip_form=false` (`RIVAL_PIPELINE.md` L4, config notes).

**The form vocabulary is per-shelf** (`garuda-rival-veda/forms_<sub>.json`): every container form on the shelf +
photo phrases. CLIP must pick one of the offered buckets (it has no "none of these"), so **a bucket that doesn't
exist can't be wrongly assigned** — listing every real form matters (a forgotten form = a silent pile of blanks,
L2), but on a CLIP-trusted shelf adding a *rare* form can regress the *common* ones (L2b).

---

## 5. The RIVAL RULES (precise, locked)

A product `o` is a **confirmed rival** of `me` iff **all** hold (all in `stage4_map.py`, re-derived in
`stage5_gate.py` G2/_core):

| # | Rule | Where | Detail |
| --- | --- | --- | --- |
| 1 | **DIFFERENT brand** | `same_family()` returns False | different brand *family* (see §7). Same-company siblings (e.g. Coke × Thums Up) are **allowed for POC**, tagged `same_company`. |
| 2 | **SAME type** | `me.type == o.type` (and non-empty) | a cola never rivals a mixer / juice / water |
| 3 | **SAME flavour** | `me.flavour == o.flavour` | cola ≠ orange (hard partition) |
| 4 | **SAME sugar TIER** | `tier(sugar)` via `segment_rules.json` | `zero`/`diet`/`light` → one `no_sugar` tier; `regular` → `full_sugar` separate. Settled by 6 web checks; diet and zero are sibling rivals, never merged. |
| 5 | **name-facet bands equal** | `_facets` gate (§6) | e.g. cocoa% 70 ≠ 99. Gates **only when BOTH** products state the attribute (blank never over-separates). |
| 6 | **PACK occasion matches** | `me._ismulti == o._ismulti` | single↔single, multi↔multi. Per-unit size handles the rest (a 12-pack can rival a 6-pack of the same product). |
| 7 | **SIZE within the band** | `max/min <= 1 + δ` (per-unit) | δ from `bands.json`. **SYMMETRIC** (order-independent) — mirrors the price test. |
| 8 | **PRICE same tier** | `max/min <= price_ratio` | kills ₹100-vs-₹300 cross-tier. Unknown price → don't filter. Conservative (floored 2×) so moderate gaps stay as the INSIGHT. |
| 9 | **FORM gate (STRICT when it matters)** | `is_rival` form clause | if `form_matters`: pair **only** when BOTH forms are KNOWN and EQUAL. A **blank form is UNCONFIRMED → never mixed**. If `form_matters=false`, the gate is off and form never holds. |
| 10 | **data reliable** | both `_resolved` | products the pack resolver couldn't score → `missing-data`, never a rival and never "only you" |
| — | **PRICE carried as a fact** | throughout | shown (₹ and %), never used to hide a rival beyond the tier cutoff; cross-tier peers kept VISIBLE |

**Rule 7 was a real bug (L6):** the size test used to be direction-dependent (`1-δ ≤ o/me ≤ 1+δ`), so A→B and
B→A disagreed — an invented one-directional rival *and* a false "only you" (the most expensive error). Fixed to
`max(a,b)/min(a,b) ≤ 1+δ` at all three sites; guard = gate G7 re-derives the "only you" claim; regression test
`tests/test_symmetric_size.py`.

**Rule 9 was a real bug (L1/L3):** the form gate began *soft* ("block only when both forms known and differ").
Safe on drinks (can/bottle obvious, size separates) but wrong on ghee (jar/tin/pouch look alike, all share the
1L size so form is THE separator) — a TIN was shown competing with a BLANK that was really a pouch. Fixed to
STRICT; guard G7 fails RED on any blank/mismatched pair; test `tests/test_form_gate.py` locks the case.

---

## 6. The buckets (every product lands in exactly one; nothing dropped)

`stage4_map.py` assigns each product a `bucket`; the buckets **reconcile** to the product count (checked by
stage 6 C and `build_index.py`):

| Bucket | Meaning | Client-facing framing |
| --- | --- | --- |
| **matched** | has ≥1 confirmed same-form rival | "here's who competes" |
| **uncontested** | form KNOWN and no counterpart at all | a true **"only you sell this"** — an *earned* claim |
| **cross-tier-only** | no same-price rival, but a same-slot+form peer exists in a different price tier | NOT "only you" — a cheaper/pricier alternative exists (kept VISIBLE) |
| **form-unconfirmed** (held) | own form blank, OR a same-slot counterpart's form unread | HELD — shown separately, never a rival, never "only you" |
| **missing-data** (held) | pack resolver couldn't derive reliable per-unit size/price (multipack/bulk) | HELD until the pack data is collected correctly — shown, never scored |
| **duplicate** (held) | an "uncontested" product with a *contested* near-duplicate twin | demoted by the R1 guard (§8) so a false single is never shown |

The three CSVs keep these physically separate so an unconfirmed form is **never** mixed into a rival list or
masqueraded as a proven "only you": `rivals_matched.csv` (pairs), `rivals_uncontested.csv`,
`rivals_form_unconfirmed.csv`, plus `rivals_cross_tier.csv` (the price-band's dropped peers, kept visible so
nothing the band removed disappears without a trace).

---

## 7. Brand identity: `same_family` and the canonical map

"Different brand" is the first rival rule, and it is subtle because the engine's `norm_brand` **drifts** — the
same product line gets many strings. Rival defends against this in layers (all in `rival_paths.py`, used by
stage 4 and re-derived in the gate):

- **`same_brand(a, b)`** — clean token-prefix case (`bingo` ⊂ `bingo mad angles` = same sub-brand), punctuation-
  insensitive. Kills the obvious self-rival without over-blocking (`sunfeast dark fantasy` ≠ `sunfeast mom's
  magic` — they diverge at token 2).
- **`same_family(name_a, brand_a, co_a, name_b, brand_b, co_b)`** — the messy case the AI review surfaced
  (`munch` vs `nestle munch`, `bournville` vs `cadbury bournville`, Red Label 4 ways). Two products are the same
  family if `same_brand`, **or** same company AND their NAMES are the same sub-brand line (≥3-token leading
  prefix, or token subset). **Conservative by design:** a genuine cross-brand same-company rival keeps a
  distinctive brand token and survives (Coca-Cola × Thums Up share "cola soft drink 300ml" but neither name is a
  prefix/subset of the other → kept). **Jaccard was tried and rejected** — shared descriptors outweighed the
  brand token and killed the cola rivalry. Test: `tests/test_same_family.py`.
- **`load_canonical_map` / `map_canonical` / `recover_brand_from_name`** — read the AI-clustered
  `garuda-veda/brand_canonical.json` (SHARED veda data): collapse spelling/umbrella/variant strings to one
  canonical brand while keeping genuinely different brands apart (5 Star ≠ Fuse ≠ Dairy Milk). For the
  **degenerate case** (the engine stored `norm_brand='nestle'` and threw the brand away), `recover_brand_from_name`
  scans the product NAME for a known brand string of that company ("Nestle KitKat 4 Fingers" → KitKat).
- **`build_brand_umbrella` / `canonical_brand`** — a data-driven fallback for brands the AI map doesn't cover:
  detect umbrella prefixes per company (a leading token shared by ≥2 distinct brands is the umbrella, not the
  brand) and strip them.

**Root vs band-aid:** the *real* fix (L11) is upstream — `canonical_brand` added as a field at mapping stage 2 —
which took self-rivals from 26→1 with zero over-block. The rival-side canonicalizer is the interim consumer-side
guard; the standing rule is *fix the root upstream, don't patch the consumer* (self-rivals recurred, so the fix
moved to the normalizer). Test: `tests/test_canonical_brand.py`.

---

## 8. The honest "only you" rule + the duplicate guard

**"single must be earned":** an `uncontested` bucket is a **claim** shown to a client ("only you sell this"), and
crores can ride on one row, so it is only assigned when the product has truly *earned* it — form KNOWN, and not a
single same-slot counterpart (of any kind) exists. Anything unresolved lands in a HELD bucket, never "only you".
The gate independently re-derives the claim (G7c): if a fully-valid same-known-form rival actually exists, the
product was never uncontested → RED.

**The R1 duplicate guard (`stage4_map.py`, `_dupsig`):** because `is_rival` is symmetric (verified: 0 asymmetric
edges), a *false* "only you" is not a gate bug — it's a product **split into near-duplicates** where one copy
matched rivals and the twin narrowly missed them (an upstream grouping / brand-norm issue). So a product marked
`uncontested` that has a near-dup twin (same canonical_brand + type + flavour + ~same per-unit size, bucketed to
50-unit granularity) which is CONTESTED (matched / cross-tier) has **not** earned the claim → it is demoted to
`duplicate` (held). This is the honest client-facing guard; the ROOT (grouping/brand-norm) is tracked upstream.
Stage 6 (E2/E3) independently reconciles uncontested against cross-tier peers and against exact name+size+pack
duplicates, so a false single is caught two more ways.

---

## 9. The config-driven model (a new shelf = config, not code)

The engine code **never changes** for a new shelf. Everything shelf-specific lives in `garuda-rival-veda/`:

| Config / data | File | What it controls |
| --- | --- | --- |
| **per-shelf dials** | `rival_config.json` → `subcategories.<sub>` | `form_matters`, `trust_clip_form`, `single_max_ml_g`, `name_facets`, optional `size_delta`/`price_ratio` overrides |
| **type/flavour labels** | `product_types_<sub>.json` | the AI-label cache (controlled vocabulary) |
| **form vocabulary** | `forms_<sub>.json` | every container form on the shelf + CLIP/vision photo phrases |
| **segment rules** | `segment_rules.json` | the sugar-tier partition + flavour rule (shared across shelves) |
| **brand canonical map** | `garuda-veda/brand_canonical.json` | AI-clustered canonical brands (shared with mapping) |
| **data-derived bands** | `garuda-rival-intel/<cat>/<sub>/bands.json` | written by stage 3.5 (not hand-tuned) |

The per-shelf **dials** (`rival_paths.py` accessors) and their defaults:

| Dial | Default | Set it when… |
| --- | --- | --- |
| `form_matters` | **TRUE** | almost always stays true (bottle/pouch/tin/jar are different SKUs at different prices). Set **false ONLY with strong evidence** pack shape is not a competitive distinction. **Do NOT** turn off just because form is mostly blank — RESOLVE it instead (that re-introduces the ghee bug). |
| `trust_clip_form` | **TRUE** | set **false** on look-alike shelves where CLIP control-agreement < ~90% (ghee/cookies/noodles/ketchup) → use text→vision→blank |
| `single_max_ml_g` | 0 (off) | set for **unit-based** shelves (noodles/chips ~120-500g) where a large "single" must be a hidden pack; leave 0 for shelves with genuine large containers (oil 5L, ghee 1kg) |
| `name_facets` | `{}` | declare a segment attribute parsed from the name (§10) |

**Per-shelf human work ≈ 2 decisions (form_matters? trust_clip?) + 1 labelling-agent pass.** Everything else
(bands, grouping, pairing, gate) is automatic — this is what makes bulk onboarding tractable.

### Onboarding recipe (from `RIVAL_PIPELINE.md`)

```bash
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage1_extract.py    # scan rival_clean.csv for TYPE + FORM signals
#   → write forms_<sub>.json (every container form + phrases)
#   → add rival_config.json entry (only toggles that differ from default)
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage2_enrich.py     # 1st run: flags unlabelled names
#   → spawn ONE labelling agent over _stage2_unlabelled.txt → product_types_<sub>.json
#   → (if CLIP weak on this shelf: stage2_vision / form_brain prep → agents → ingest for the blanks)
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage2_enrich.py     # 2nd run: labels applied
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage3_group.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage3_5_bandsetter.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/pack_resolver.py     # (+ prep/ingest if residual multipacks)
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage4_map.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_gate.py       # must be GREEN
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_review.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage6_review.py     # + spawn AI pass → ingest
```

---

## 10. The name-facet framework (segment attributes parsed from the name)

Some segments are defined by an attribute stated **in the product name** — cocoa% (chocolate), SPF (sunscreen),
ABV (beer), fat% (dairy), or a categorical claim (diet, high-protein, ancient-grain). A new such facet is a
**config line, not engine code** (`rival_paths.name_facets` / `facet_band` / `extract_facets`). Two kinds:

**Numeric facet** — `{"from_name": <regex with one numeric group>, "bands": [cut, cut, ...]}`. `facet_band`
captures the number and returns a band index (`bands [55,75,90]` → <55=0, 55-75=1, 75-90=2, 90+=3), or **None
when the number is absent** (the facet then never gates that product). Example (chocolates):

```json
"cocoa_band": { "from_name": "(\\d{2,3})\\s*%\\s*(?:cocoa|cacao)", "bands": [55, 75, 90] }
```

**Categorical facet** — `{"classes": {label: [keywords]}, "default": label}`. Returns the label whose keyword
appears in the name, else the default. Categorical facets classify **every** product (default is non-None), so
they **always gate** — a `diet` ice-cream never rivals a `regular` full-sugar one. Examples in config: ice-cream
`sugar_class` (diet vs regular), muesli `protein_class` (high-protein vs regular), atta `grain_class` (ancient
vs regular).

**The gating rule is the same for both:** the facet fires **only when BOTH products carry the attribute**
(numeric) / always (categorical), so the unlabelled majority is never over-separated — *blank beats wrong*.
Stage 4 (`_slot_size`) and stage 5 (`_facets_differ`) apply it identically (independent re-derivation stays
consistent).

**The completeness critic — `detect_name_facets.py`:** cocoa% was first caught by eye. To be future-ready, this
read-only detector scans a shelf's matched pairs for a numeric qualifier both names share by keyword but differ
in value ("70% cocoa" ⇄ "90% cocoa", "SPF 30" ⇄ "SPF 50"); if it isn't already a declared facet, it flags a
CANDIDATE — a likely wrong-rival class hiding in the names — to be verified and then encoded as one config line.

---

## 11. The form-relevance decision (name signal → evidence → CLIP+vision only where it's a real tier)

`form_matters` used to be a manual per-shelf guess. `detect_form_relevance.py` proposes it **from data** (no
vision), so the expensive form-vision step runs **only where form is actually a competitive distinction**. The
principle it encodes:

> Form matters when two products identical on brand/type/flavour/size/price but DIFFERENT in form are a different
> purchase (ice-cream tub vs cone; ghee jar vs tin) — NOT when the shelf sells ~one form (atta = bags) or form is
> just packaging that a price tier already separates.

It scans product **names** (word-boundary matched, with a stop-list so a brand like "Yoga Bar" doesn't inflate
"bar") and reports: format-word coverage, how many distinct formats have ≥8% share, the headline set, and a
heuristic verdict (`form_matters=FALSE` when coverage < 15% or ≤1 diverse format; else `CONFIRM`). It is a
**proposer** — an AI+web pass confirms and a business/segmentation owner makes the final call.

The decision then flows into two toggles: **`form_matters`** (is the strict form gate on?) and, if it is,
**`trust_clip_form`** (is CLIP reliable here, or must vision read the form?). Worked examples baked into config:

- **ketchup — `form_matters=TRUE` (evidence-backed):** within the same size, form segments price 3-7× (pouch
  ~₹11/100g vs glass ~₹36 vs squeeze ~₹83); the 3.5× price-tier is too loose to catch glass-vs-pouch, so form IS
  the separator. `trust_clip_form=false` (CLIP only 42%) → vision reads it.
- **cooking-oil — `form_matters=TRUE`:** a bottle and a pouch are different SKUs at different prices; do **not**
  turn form off just because it's mostly blank — RESOLVE it (CLIP 96% here, so `trust_clip_form` stays true, run
  vision on the CLIP-blanks).
- **jam/spreads, peanut-butter, dates, corn-flakes, atta, rice, muesli — `form_matters=false` (PROVISIONAL):**
  pack shape isn't a competitive tier; still to be confirmed with the segmentation owner.
- **ice-cream tubs/cones — `form_matters=false`:** the subcategory IS the format (the split pre-isolates form).

---

## 12. What is AI vs rules (the accuracy boundary)

- **AI / CLIP / web touch ONLY the 3 inferred INPUT fields** — type, flavour, form — each verified against
  controls/answer keys and cached (day-1 learn / day-100 free lookup). The pack resolver also uses AI vision on
  the residual (count-correction + legible per-unit reads).
- **The pairing is RULES only.** It is *definitional*, so the **gate re-deriving the rules IS the verification** —
  no AI on the pairs. This is why the engine can be provably consistent while the AI stays confined to the
  fuzzy input-labelling where it belongs. Rules do ~90% at scale; AI catches the residual the rules can't.
- **Every fix is encoded three ways** — a rule (in config/code) + an automated guard (a gate/stage-6 check) + a
  regression test (`garuda/src/rival/tests/`) — so a lesson cannot recur. Current locked tests include
  `test_form_gate.py`, `test_symmetric_size.py`, `test_same_family.py`, `test_canonical_brand.py`,
  `test_missing_data.py`, `test_pack_resolver.py`.

---

## 13. File reference (all under `garuda/src/rival/`)

| File | Role |
| --- | --- |
| `rival_paths.py` | shared config + helpers (paths, `same_family`, canonical-brand map, `name_facets`/`facet_band`, `single_max`, `form_matters`, `data_reliable`, `size_label`) — **zero engine imports** |
| `stage1_extract.py` | listings, image-URL fix, price-as-fact |
| `stage2_enrich.py` | type/flavour (cached labels) + form (runs the cascade) + verify + hard-stop |
| `rival_form.py` | form cascade orchestrator (text → brain → CLIP → vision → blank) |
| `form_brain.py` | AI form brain (reasons with a shelf prior + skepticism; prep/ingest) |
| `stage2_vision.py` | Claude-vision form step with hidden text-form controls (prep/ingest, accuracy-gated) |
| `stage3_group.py` | listings → distinct products, mint `CLY-RIV` ids |
| `stage3_5_bandsetter.py` | data-derived size band + price-tier cutoff → `bands.json` |
| `pack_resolver.py` | per-unit truth for multipacks → `pack_units.json` (build/prep/ingest) |
| `stage4_map.py` | the rival rules; bucketing; R1 duplicate guard; split output |
| `stage5_gate.py` | independent consistency re-derivation (G1-G7) → GREEN/RED |
| `stage5_review.py` | `RIVAL_REVIEW.html` + `FILTER_PAGE.html` |
| `stage6_review.py` | correctness QA audit (A-J) + AI think-like-a-skeptic pass |
| `detect_name_facets.py` | completeness critic — surfaces hidden numeric segment attributes |
| `detect_form_relevance.py` | proposes `form_matters` from name data |
| `build_index.py` | the cross-shelf landing page (per-shelf counts only) |
| `make_filter_page.py` · `make_dashboard.py` | foundation filter view · tracking dashboard |
| `tests/` | regression tests locking every encoded fix |

**Output tree:** `garuda-rival-intel/<cat>/<sub>/` — `rival_clean.csv`, `rival_enriched.csv`,
`rival_products.{csv,json}`, `bands.json`, `pack_units.json`, `rivals.json`, the four split CSVs,
`gate_status.json`, `RIVAL_REVIEW.html`, `FILTER_PAGE.html`, `REVIEW_REPORT.md`, plus `rival_catalog.json`
(the id registry) and `INDEX.html` at the tree root.

---

## 14. The load-bearing principles (why it's built this way)

- **Accuracy > coverage. Blank beats wrong.** An unknown value stays empty; an unearned claim is HELD, not shown.
- **GREEN ≠ CLEAN.** The gate proves consistency (arithmetic), not correctness. Correctness is only found when a
  consumer depends on the data — so the rival engine (consumer of mapping) and stage 6 (consumer of rival) both
  ask "does this make sense in the real world?"
- **Fix the root, not the symptom.** A recurring problem is upstream; encode every fix as rule + guard + test.
- **Config, not hardcodes.** Per-shelf dials in config; the code carries no category names. A new shelf inherits
  every prior improvement — the system compounds (day-1 rough → day-100 sharp).
- **Verify before you fix.** An AI-flagged issue is a hypothesis; two of one review's "bugs" were false alarms a
  blind fix would have broken. Verify with an *independent* signal, never the same predicate you changed (L8).
- **Measure, never assume.** No number that hasn't been computed. When quoting a headline count, use the deduped
  source — never sum per-subcategory files (the same product sits on 2+ shelves → double-counts).
</content>
</invoke>
