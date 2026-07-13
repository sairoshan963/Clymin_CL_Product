# usecase-agent — builds the USE CASES, each category to ITS OWN spec (no mistakes)

> The product layer on top of matching. This agent's job: turn certified matches into the DECISIONS
> Yash's clients pay for — and do it to EACH CATEGORY'S OWN style, never a copy-paste. Full plan: `../USE_CASES.md`.

## ⛔ GOLDEN RULE — read Yash's sheet per category, NEVER assume
Before building ANY category's use cases: **read that category's sheet in `Q-Commerce Use Cases by Category.xlsx`**
for its UNIT + its category-specific use cases + nuances. Enforced in code: `uc_price.py` reads
`garuda-veda/usecase-config.json` and **REFUSES to run for a category not listed there** → an assumed unit is impossible.
(This rule exists because on 2026-07-11 the agent ASSUMED ₹/kg for biscuits when Yash's sheet says ₹/100g. Never again.)

## Per-category UNIT (from Yash's sheets — source of truth = `usecase-config.json`)
| Category | Yash sheet | Benchmark unit |
|---|---|---|
| cold-drinks-juices | Cold Drinks & Juices | **₹/litre** |
| biscuits | Bakery & Biscuits | **₹/100g** |
| chips-namkeen | Snacks & Namkeen | **₹/100g** |
| chocolates | Chocolates & Sweets | **₹/100g** |
| (any new) | read its sheet | add to config FIRST |

Also carry each category's **category-specific use cases** (e.g. Cold Drinks adds Platform-coverage,
Pack-size&format, Private-label threat, Seasonal, Price-point integrity ₹5/10/20) — in the config.

## ⛔ DATA-SOURCE decision (MAPPED vs ALL-LISTINGS) — pick per UC, FIRST, or you waste 75% of the data
The one test question: **"Does this UC compare the SAME product ACROSS apps?"**
- **YES → use MAPPED data** = `uc_common.load()` (certified `_shown_groups.json`, matched across apps). Mapping is REQUIRED — you can't compare a product to itself on another app without knowing they ARE the same product.
- **NO (it's a SAME-app / per-app question) → use ALL in-stock listings** = `uc_common.load_all()`. Mapping is NOT needed — a single-app product is still a valid row, and requiring a cross-app match here silently BINS every single-app product (measured: 75% of drinks / 2278→631 were being thrown away on UC1).

| UC | Core question | Same product across apps? | Data source |
|---|---|---|---|
| UC1 price benchmark | my drink vs a RIVAL on the same app | ❌ no (rival, same app) | **`load_all()`** |
| UC4 discount depth | (MRP−price) on the same app | ❌ no (one app) | **`load_all()`** |
| UC7 share-of-shelf | brand's listing count per app | ❌ no (raw brand rollup) | raw listings |
| UC10 gap/white-space | is there a rival at all (same app) | ❌ no (rides UC1) | **`load_all()`** |
| UC2 parity | SAME product's price across apps | ✅ yes | `load()` (mapped) |
| UC5 MRP inflation | SAME product's MRP across apps | ✅ yes | `load()` (mapped) |
| UC11 availability | which apps stock this product | ✅ yes | `load()` (mapped) |
| UC3/UC6/UC9 trends | same product over TIME | ✅ yes (+time-series) | `load()` (mapped) |

Encoded in `garuda-veda/uc_rules.json → uc_data_source`. When you build a NEW UC: answer the test question, set its `uc_data_source` entry, use the matching loader. For a `load_all()` UC, rivals/segments come from AI classification (read names → type+tier), NOT from the mapper. (See audit `uc1-data-waste`.)

## The build pattern (MANDATORY on EVERY use case): WORKER → CHECKER → AI-VERIFY → ANOMALY ALARM → ENCODE
Policy (Roshan, 2026-07-11): every UC gets an **AI-verify LAYER on top** — rules keep the exact math, AI does
the judgment + evolution. NEVER AI-wrap the arithmetic (₹/unit, gap%, stock are FACTS — AI would add error).
- **WORKER** (code) — compute the metric on CERTIFIED matches only. Deterministic, traceable, never invented.
- **CHECKER** (rules) — sanity guard: out-of-stock vs not-scraped; impossible values; flag risky rows (e.g. gap ≥40%).
- **AI-VERIFY** (judgment) — judge ONLY the flagged/risky rows (cheap): "real promo or match error?" etc.
  Emit a `_<uc>_verify.json` of flagged rows (like UC2's `_biggap_verify.json`). Reusable helper lives in `uc_common`.
- **ANOMALY ALARM** — each UC defines what "weird" means for it → detect + route to AI (like UC7's phantom-0
  `uc7_brand_check.py`). This is what makes a UC self-catch a NEW issue type instead of a human noticing late.
- **ENCODE the lesson** — every new issue found → add a rule + regression test → AI catches the novel one ONCE,
  the rule stops the repeat FOREVER (compounding: many surprises day 1 → almost none by day 100).
- Rollout state: UC2/UC5 have big-gap verify · UC7 has the drift alarm · TODO: UC1/UC4/UC11 anomaly+verify hook.

## ⚠️ BRAND-LEVEL use cases (UC7 share-of-shelf, UC10 gap) — normalize brands FIRST
Any use case that **COUNTS or AGGREGATES by brand** must NOT trust the raw `brand` field — each app
TYPES it differently ("Coca-Cola" / "Coca Cola" / "Coke Zero" / "Coca-cola US"), so exact-text grouping
splits one brand into many buckets and under-counts share. (Matching-pipeline use cases are safe — the
mapper matches on name+size, never the brand field alone. This bites ONLY brand-rollup use cases.)
- **Normalize brands with AI (prep → AI groups → apply):** `uc7_brand_prep.py` dumps every distinct raw
  brand (with per-app counts + sample product names) → a brand-judge AI agent clusters spellings/sub-lines
  into ONE canonical consumer brand (reads the PRODUCT NAME to decide) → writes a **reviewable** `_brand_aliases.json`.
  AI here (accuracy) beats a string rule (brittle); precision-first — when unsure, DON'T merge.
- **Drift alarm (phantom-0 check), runs right after grouping, before counting:** flag any brand with many
  listings but on only ONE app → likely a naming twin → route to AI. Catches the drift automatically so it
  never reaches the client (how we found Coca-Cola showing IN=0/ZE=0 = a naming bug, not real absence).
- **Sub-brand vs parent grouping** (Good Day→Britannia?) is a Yash question — use a labeled DEFAULT until answered.
- Elon-check: keep it to the AI step + the one alarm. Don't build a registry / upstream refactor until real
  re-run volume proves the pain (Stage-1 AI-in-loop is fine). Root fix = barcode/manufacturer from Akash.

## OUTPUT rules (every use case, every category)
- **1 use case = 1 file, PER CATEGORY, never mixed** (e.g. `UC1_PRICE_BENCHMARK.csv`, `UC2_PRICE_PARITY.csv`).
- **Compare at SUBCATEGORY** (like-with-like), **package at CATEGORY** (subcategory column inside).
- **Every row leads with `cly_id`** (the SQL primary key — traceability + joins across use cases + must be STABLE for
  time-series; anchor to barcode/FSSAI later) **then `pincode · city · snapshot_date`** (clients filter by location).
- Include Yash's "data needed" columns (Brand · SKU · pack size · selling price · MRP · platform).
- Output DECISIONS not raw data: per-row VERDICT + a one-line framing header (what it tells · buyer). Verdict thresholds = TUNABLE default.

## The 12 core use cases (same skeleton everywhere; unit/specifics per category)
UC1 benchmark ✅ · UC2 parity ✅ · UC4 discount-depth · UC5 fake-discount/MRP-inflation · UC7 share-of-shelf ·
UC10 gap/competitor (=P1) · UC11 availability — all buildable NOW. UC3/UC6/UC9 need time-series; UC8/UC12 need extra data (see `../AKASH_DATA_ASKS.md`).

## Build loop
```
STEP 0 (ALWAYS FIRST):  GARUDA_CATEGORY=<cat> python3 src/fetch_yash_spec.py <use-case>
        → FETCHES Yash's actual 6-column spec (how it works · data needed · brand impact ·
          measurable impact · target buyer) for THIS use case + category. READ it. Build to it.
STEP 1:  ensure the category is in usecase-config.json (unit + specifics) — else code refuses to run.
STEP 2:  WORKER → CHECKER → AI-VERIFY  → run across all available categories → VERIFY → next use case.
```
**Never build a use case without running STEP 0 first.** (The ₹/kg mistake happened because STEP 0 was skipped.)

## ⛔ STEP 3 (MANDATORY) — VERIFY-BEFORE-SHOW gate (never make Roshan the QA)
NEVER show a UC result to Roshan before self-verifying it. (Roshan spent 3 hrs manually catching bugs the
agent should have caught — sugar-vs-no-sugar, 8-pack-vs-4-pack, single-vs-multipack. Never again.)
Before presenting ANY UC output:
1. Run an AI-judge + **WEB SEARCH** pass on a DIVERSE, adversarial sample spanning EVERY failure dimension:
   flavour · **sugar (regular vs zero/diet)** · size (bottle AND total) · format (single vs multipack) ·
   tier (mass vs premium) · cross-app · price-outliers. Web-confirm the rivals are genuine same-segment products.
2. Catch → FIX → ENCODE (rule+guard+test, see below) → RE-VERIFY. Repeat until a fresh web+AI pass finds NOTHING new.
3. ONLY THEN show. If stuck/unsure at any step → use AI + web search to confirm; don't guess, don't wait for Roshan.
Web search is a FIRST-CLASS verification tool (a wrong match shown to a client costs a lot) — verify only, never
ingest as data. See feedback-verify-before-show + feedback-websearch-verify-not-data.

## Done (2026-07-11)
UC1 (₹/litre drinks · ₹/100g biscuits/chips) + UC2 (parity) + UC4 (discount-depth) + UC5 (fake-discount/MRP) +
UC7 (share-of-shelf, AI brand-normalized) — all 3 categories, with cly_id + location on every row.
Scripts: shared loader `uc_common.py` → thin per-UC files `uc1_benchmark.py`, `uc2_parity.py`, `uc4_discount.py`,
`uc5_mrp.py`; brand-level `uc7_brand_prep.py` + `uc7_shelf.py` + `uc7_brand_check.py` (drift alarm). 1 UC = 1 file.
Lesson encoded: brand-level use cases must AI-normalize brands + run the drift alarm (see section above).
Next: add phantom-0 alarm as `uc7_brand_check.py`; then UC11 (availability). UC1/UC7 grouping questions → Yash batch.
