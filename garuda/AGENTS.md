# GARUDA — Q-Commerce Competitive Intelligence Mapping Engine

> Named after the sage who roams all worlds gathering & carrying information.
> Garuda watches Blinkit, Zepto & Instamart, matches products across them,
> and turns the mess into competitive-intelligence insights.
> (Sibling of the older `brahma` framework — same agent-orchestration style.)

---

> 📜 **Read `CONSTITUTION.md` first** — the one-glance list of all governing
> principles (closed-system, count-independent, no-hardcodes, two-axis learning, etc.).

## What Garuda is

Garuda is an **agent-orchestration framework for the mapping engine**. The pipeline
is fixed; each stage is owned by ONE agent (defined in `agents/`). An AI agent
BUILDS each stage; at runtime, mechanical stages run as plain Python code and only
the mapping judgment runs as a live AI agent.

## Operating philosophy

0. **CLOSED SYSTEM — provided data only.** Garuda acts ONLY on the data Roshan
   provides (Akash's platform files). NO outside data ever: no web lookups, no
   external catalogs, no invented products/prices. Every value in the output must
   trace back to a provided raw record. Matching uses only fields present in the
   data (name, brand, size). This is non-negotiable.
1. **Accuracy first.** Cost & speed come later. Prove matches are correct.
2. **Subcategory by subcategory.** Work one small bucket at a time (this is also
   "blocking" — only compare within the same bucket). Prove it, then repeat.
3. **Agent builds, human judges.** Agents do the mechanical mass; Roshan sets the
   rules and judges the truly hard matches.
4. **Evolve via the first subcategory.** The first run (soft-drinks) is the training
   war — every issue permanently upgrades an agent + is logged in meta-patterns.
5. **Bounded fix loops.** Max ~3 autonomous fix attempts per issue, then escalate to
   Roshan. No endless loops. (borrowed from brahma MAP-010)
6. **Append-only decisions.** Never rewrite `knowledge/decisions.md`; add new entries.

## The pipeline (6 stages + 2 guards = 8 agents)

```
  raw ─► ①EXTRACT ─► ②NORMALIZE ─► ③MAP ─► 🔍VERIFY ─► ④USE-CASE ─► insight
        (3 agents)    (1 agent)   (1 agent) (guard)     (1 agent)
        └──────────── 🧾 RECONCILER audits the whole chain ───────────┘
```

| Stage | Agent | Runs as |
|---|---|---|
| ① Extract Blinkit | blinkit-extractor-agent | code (agent writes once) |
| ① Extract Instamart | instamart-extractor-agent | code |
| ① Extract Zepto | zepto-extractor-agent | code |
| ② Normalize + dedupe | normalizer-agent | code |
| ③ Map across platforms | mapper-agent | **live AI agent** (judgment) |
| 🔍 Verify matches (adversarial) | match-verifier-agent | **live AI agent** (guard) |
| 🧾 Reconcile input↔output (no loss/invention) | reconciler-agent | code (guard) |
| ④ Apply use-case | usecase-agent | code |

**Guards (all DETECT & REPORT only — never silently fix; escalate to Roshan):**
- reconciler — nothing lost/invented (input↔output conservation)
- match-verifier — adversarially double-check matches
- completeness-guard — flags extraction gaps (a field ~0% on one platform but present on others, e.g. the Blinkit brand_name bug)

This keeps the engine trustworthy.

## Current scope (v1)

- **City / pincode:** Bangalore, 560001
- **Category → subcategory:** Cold Drinks & Juices → **soft-drinks** (first slice)
- **Platforms:** Blinkit + Instamart + Zepto
- **First use-case:** Price Benchmarking (who's cheapest per product)
- **Language:** Python (per brahma split: Python for data/AI, TS for product later)

## Data locations (Akash's raw data — READ ONLY, never modify)

- Blinkit:   `../Blinkit_raw_responses_560001/raw_responsessssssss/drinks-juices/soft-drinks/`
- Instamart: `../Instamart_raw_responses_560001/raw_responses/snacks-drinks/cold-drinks-and-juices/`
- Zepto:     `../zepto_56001/cold-drinks-juices/cold-drinks-juices_soft-drinks.html`

## Folder layout

```
  garuda/
   ├─ AGENTS.md            ← this file (router + conventions overview)
   ├─ agents/              ← one definition per pipeline stage
   ├─ knowledge/
   │    ├─ conventions.md   ← clean-product schema + output formats
   │    ├─ decisions.md     ← append-only decision log
   │    └─ meta-patterns.md ← lessons learned while running (evolution)
   └─ src/                 ← the Python code agents write

  garuda-intel/            ← SEPARATE sibling folder = all results/insights/reports
   └─ soft-drinks/ ...       (see ../garuda-intel/README.md)
```

## How we run (evolution loop)

```
  run soft-drinks → hit issues → fix the AGENT + log lesson in meta-patterns
  → run again → fewer issues → agent smarter → repeat
  (cap ~3 auto-fixes, then Roshan judges)
```

Related project docs: `../MAPPING.md`, `../PROJECT_NOTES.md`.

---

# Part-by-part build (rebuild 2026-07-10) — verified one part at a time

Fresh rebuild of the engine, built & verified in 5 parts (accuracy first, no time pressure).
Each part is checked before the next.

```
   Part 1 — COLLECT      (extraction)          ✅ done
   Part 2 — NORMALIZE    (rules + AI review)   ✅ done
   Part 3 — MATCH        (the 7 gates)         ⬜ next
   Part 4 — SORT         (super / good / held) ⬜
   Part 5 — MEASURE      (vs answer key)       ⬜
```

**Locked principles for this rebuild:**
- **Precision-first** — never show a wrong match; when unsure, HOLD.
- **Hybrid** — rules do the bulk (fast/cheap); AI only checks/fixes the tricky or doubtful bits ("nurse vs doctor").
- **Escalation ladder (2026-07-15, code: `escalate.py`)** — every doubtful decision runs down 4 rungs, each firing
  only when the one above can't decide (cheap→expensive, precision-first): **①RULES** (confident/structured) →
  **②CLAUDE(AI)** (doubt Claude can judge from name+attributes) → **③WEB SEARCH** (residual Claude doesn't know —
  new/niche product) → **④HOLD** (nothing sure → hold, never guess). GUARDRAIL: web is a JUDGE not a SUPPLIER —
  it CONFIRMS a fact (type/same-ness), NEVER pulls a number into our data; web/AI "unsure" → HOLD. STATUS: rungs
  1&4 live in code; rungs 2 (AI) & 3 (web) run HUMAN-IN-THE-LOOP in the prototype — Claude judges in-chat and, on a
  new/niche product, web-searches to confirm the type (verify-only) — works NOW for small volumes. The AUTOMATED
  hands-free version (scripts calling an LLM / web-search API) needs keys → build after MEASURING how often
  rules+Claude fail (ROI first). Same pattern as vision_run.py + picture-to-picture: prototype = Claude in-chat, automate for scale.
- **Redundancy** — cross-check each field with 2+ sources; agree → trust, disagree → FLAG (never guess).
- **No blind trust** — AI reviews the rules' work (no silent mistakes).
- **No hardcodes / no silent shortcuts** — the engine earns its result; any shortcut is labelled out loud.
- **General engine** — one engine for ALL categories (grab every size form: volume + weight + count).
- **7 gates:** size · pack · brand · flavour · add-in · name · price  (+ picture-check only on the doubtful "beeps").
- Match tiers: **SUPER** (passed all) shown · **GOOD** (most) · **HELD** (doubtful → human, later).

## Part 1 — COLLECT ✅
- **Code:** `blinkit_extractor.py` · `instamart_extractor.py` · `zepto_extractor.py` → `<platform>_clean.json`
- **Fields (built general):** name · brand · **manufacturer** · pack_text · **net_weight_g** · price · mrp · in_stock · image_url · source_id
  - `net_weight_g` added (Instamart/Zepto) — matters for solid categories (biscuits/chips/rice).
  - `manufacturer` added (Zepto ~72%) — helps brand-alias resolution.
- **Soft-drinks result:** Blinkit 336 · Instamart 29 · Zepto 32 = 397 listings. Data clean.
- **Honest flag:** Instamart/Zepto scrapes look partial (~30 vs Blinkit's 336) → matches capped ~30. Data gap, not engine.

## Part 2 — NORMALIZE (rules + AI review) ✅
- **Code:** `normalizer.py` (rules) + `review_scan.py` (red-flag scan) + AI review pass.
- **Job:** turn each messy name into a clean **ID card** (brand · size(any unit) · pack · flavour · add-in).
- **Hybrid flow:** 2a rules extract (near-perfect on size/pack/brand) → 2b AI reviews (name vs structured field vs rule; agree→confirm, disagree→FLAG).
- **Soft-drinks result (397):** 395 clean · 1 messy-name-but-data-confirmed (rule right) · 1 genuine conflict (Coca-Cola No Sugar "Pack of 8" vs data "16") FLAGGED & held. **~99.7% solid, 1 held.**
- **Pattern:** rules-only blindly trusts all 397 (hides the conflict); rules+AI-review turns that silent mistake into a visible flag.
- **Honest note:** AI review currently a manual pass (Claude as reviewer); to be baked into the pipeline. On messier categories it will catch more.

### Part 2 v2 upgrades (2026-07-10) — the crucial foundation, made solid
- **Full ID card written to file:** brand · size(any unit) · pack · `flavour` · `add_in` · `sugar` · `form` (was hidden in the matcher).
- **Self-learning vocab** (`bootstrap_vocab.py`): KILLED the hand-typed flavour seed — the DATA reveals its own words (words that VARY within a brand), Claude classifies them; beat the old seed (found "cola"/"nimbu"/"mojito"). Works for any category.
- **Confidence per card** (`card_confidence` high/medium/low + `card_flags`) → low/medium flagged, not blindly passed.
- **Single-product-brand flag** → self-learning needs 2+ siblings; 1-product brands downgraded + flagged.
- **Provenance** (`prov_brand` / `prov_size`) → where each piece came from.
- **Repeatable runner** (`normalize_part2.py`) → whole Part 2 in ONE command (rough→learn→full→review→measure), no hand-steps.
- **Card-health measure** every run (soft-drinks: 373 high / 20 medium / 4 low).
- Chicken-and-egg order: rough-normalize (brand+size) → LEARN vocab → full-normalize → review.
- Extractors carry `net_weight_g` + `manufacturer` into the cards (see extractor agents).

---

# 🔁 New-Category Playbook (repeat these steps for ANY new category — do NOT reinvent)

Adding a new category (biscuits, chips, dairy…) is the SAME steps every time. Proven on biscuits/cookies (2026-07-10):

```
   1. CONFIG   → subcategories.py: add path helpers (_bl_bis/_in_bis/_ze_bis style) + a subcat entry.
   2. FOLDERS  → outputs auto-land in garuda-intel/<category>/<subcategory>/ (out_dir handles it).
   3. PART 1   → run the 3 extractors → clean.json (grabs name/brand/size(ANY unit)/price/mrp/weight/mfr).
   4. PART 2   → normalize + SELF-LEARN vocab (bootstrap_vocab discovers the category's words from data;
                 Claude classifies flavour/add-in/format) → full ID cards. NO hand-typed vocab.
   5. VEDA     → create garuda-veda/categories/<category>/_category.md (what "same product" means HERE).
                 Scoped knowledge — does NOT leak to other categories.
   6. PART 3-5 → match → tier (super/good/held) → measure vs a SMALL answer key (human helps make it).
```

**Rules for every category (from the deal + principles):**
- **Size unit is per-category** — drinks=ml, biscuits/chips/rice=GRAMS, eggs=count. Never assume ml.
- **Self-learn the vocab** — the data reveals the words; Claude classifies. No hand-typing per category.
- **Scoped knowledge** — per-category rules live in `garuda-veda/categories/<cat>/`, not global.
- **NO counts in veda** — counts (products-per-platform) are LOCATION data → they live in garuda-intel, NOT veda (veda = permanent, location-independent knowledge).
- **Precision-first** — show only sure matches (100% precision), hold the rest; grow coverage later.
- **New location, same category** → automatic (same products, knowledge carries over) + a small answer-key to measure.
