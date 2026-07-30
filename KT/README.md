# Knowledge Transfer — Q-Commerce Competitive Intelligence Platform

**Audience:** the incoming technical owner (CTO). **Purpose:** a complete, end-to-end transfer of the product idea,
the system, how data flows, and every hard-won learning — enough to own and extend the platform without the
original context. **This document names work, not people.**

---

## 1. What the product is (the idea)

A **competitive-intelligence (CI) product for consumer brands selling on quick-commerce platforms** (Blinkit,
Zepto, Swiggy Instamart). A brand logs in and sees, for its own portfolio and its competitive landscape:
where it's listed, where it's out of stock or delisted, how it's priced vs rivals, who competes with each of its
products, and where its whitespace is — all filterable by platform, city, and time.

The hard problem underneath it is **matching**: the same real-world product is listed differently on every
platform (different names, sizes, packs, images), and "who competes with what" is a judgment about
substitutability. Get matching wrong and every downstream number is wrong. So the platform is built
**accuracy-first**: it would rather show less and be right than show more and be wrong.

The data comes from a **proprietary extraction engine**. Be precise about two layers (the KT hands over truth, not
the pitch):
- **Target contract** (the product's design assumption): ~5,000 dark-store locations scraped 4× daily across the
  three platforms — full app-surface capture with time-series, search rank, and scrape-health markers.
- **Current working dataset** (what the engines actually consume today): a **single point-in-time snapshot** — one
  city (Bangalore, pincode **560001**), **one date (~2026-06-29)**, full category trees per platform. Per listing
  it carries catalog presence, price, size/pack, stock, and image, **location-and-date stamped**. Time-series,
  search rank, and scrape-health belong to the *target*, **not** the current pull — so nothing downstream is
  designed around data that isn't there yet. (Full detail + the pending data asks: `DATA_PIPELINE.md`.)

---

## 2. The two-engine architecture (the core mental model)

Everything is built as **two separate engines**. Keeping them separate is the single most important architectural
decision — conflating them caused real bugs.

```
   RAW SCRAPE (3 platforms)
        │
        ▼
   ┌─────────────────────────── MAPPING ENGINE ───────────────────────────┐
   │  "Is this listing the SAME product across platforms?"                 │
   │  extract → normalize+embed → map → dedup → judge → cascade → reconcile │
   │  output: clean, deduped MASTER PRODUCTS (one record per real product) │
   └───────────────────────────────────────────────────────────────────────┘
        │  (rival reads the NORMALIZED per-listing output — not the final product view)
        ▼
   ┌──────────────────────────── RIVAL ENGINE ────────────────────────────┐
   │  "Which OTHER products COMPETE with this one?" (substitutability)      │
   │  1 extract → 2 enrich(type/flavour/form) → 3 group → 3.5 bands →       │
   │  pack-resolver → 4 map → 5 gate → 5 review → 6 QA audit                │
   │  output: per product, its genuine RIVALS + honest "only you" claims    │
   └───────────────────────────────────────────────────────────────────────┘
        │
        ▼
   USE-CASE / DASHBOARD LAYER  → the client-facing CI product (price benchmark, listing presence,
                                 availability, whitespace, rival landscape …)
```

- **Mapping engine** answers *identity* (same product?). Built, working, protected.
- **Rival engine** answers *competition* (which products substitute?). It is also the **QA layer of the mapping
  engine** — being the first real consumer of mapped data, it surfaces mapping bugs the mapping engine's own
  checks can never see (a producer only checks its own arithmetic; a consumer asks "does this make sense in the
  real world?").
- **Hard rule:** the rival engine READS mapping output (read-only); it never writes it and never imports mapping
  code (which would execute on import). Shared logic is copied with a resync header.

**Deep dives:** [`MAPPING_ENGINE.md`](MAPPING_ENGINE.md) · [`RIVAL_ENGINE.md`](RIVAL_ENGINE.md) ·
[`DATA_PIPELINE.md`](DATA_PIPELINE.md) · [`LEARNINGS.md`](LEARNINGS.md)

---

## 3. Data flow, end to end (where data "faces")

```
   garuda-data/        RAW scrape per platform (Blinkit / Instamart / Zepto), by category folder.  NOT in git.
        │  stage-1 per-platform extractors normalize each app's shape into clean listing rows
        ▼
   garuda-intel/<category>/<subcategory>/    CLEAN + NORMALIZED + MAPPED products (mapping-engine output)
        │   key file: normalized.json  (per-listing attributes: brand, company, canonical_brand, size, form, …)
        │   the rival engine reads normalized.json — deliberately NOT the final product view
        ▼
   garuda-rival-intel/<category>/<subcategory>/   RIVAL output: rivals.json, the CSVs, the HTML views, the hub
        │
        ▼
   veda knowledge layers   garuda-veda (mapping) + garuda-rival-veda (rival): the CUMULATIVE, config-driven
                           knowledge — brand registries, type/flavour label caches, form vocabularies, size/price
                           bands, per-shelf tunables. This is what makes the engines COMPOUND (day-1 rough → day-100 sharp).
```

The unit of processing is a **subcategory** (e.g. `soft-drinks`, `tomato-ketchup`), driven by an env var
(`GARUDA_SUBCAT`) and a registry (`subcategories.py`) that maps each subcategory to its raw folders per platform.
Every output row carries **location + snapshot** (pincode, city, date) as leading columns — clients filter by location.

---

## 4. The two engines at a glance

### Mapping engine (identity)
Turns messy per-platform listings into clean master products. Stages: per-platform **extract** → **normalize +
embed** (a config-driven attribute model + CLIP image vectors) → **map** (group listings that are the same
product) → **dedup** (the same product appears on 2+ shelves; de-double-count) → **AI judges** (double-verify a
match before it's trusted) → **cascade** (promote/hold) → **reconcile**. A **publish gate** must be green before
anything is shown. Full detail: [`MAPPING_ENGINE.md`](MAPPING_ENGINE.md).

### Rival engine (competition)
Determines, for each product, which OTHER products a shopper would genuinely buy instead — across need, type,
flavour, size band, price tier, pack occasion, and form. Stages: **extract → enrich (type/flavour/form, with a
CLIP+vision form cascade) → group → band-setter (data-derived size/price bands) → pack-resolver (per-unit
truth for multipacks) → map (the rival rules) → gate (independent consistency check) → review → QA audit
(think-like-a-skeptic correctness pass)**. Everything is **config-driven per subcategory** — a new shelf is
config, not code. Full detail: [`RIVAL_ENGINE.md`](RIVAL_ENGINE.md).

---

## 5. The product / dashboard layer

The client-facing app is a **three-pane dashboard product** (left nav of ~16 dashboards, center dashboard, right
"chat-as-explainer"), built from **six widget primitives** (KPI card, trend line, heatmap grid, event table,
ranked list, matrix) with a universal **drill grammar** (KPI → breakdown → record) and a design rule that every
number clicks down to the exact SKU × platform × city behind it. Dashboards are judged by a **business lens** —
not "does it look good" but "when the client opens it, do they get every answer they came for, and can they act?"
The dashboard design system, pattern, and the client-value review process are documented separately in the
dashboard workspace.

---

## 6. Current state

- **Mapping engine:** built and working; a phase-1 category verified to high precision; a tracked backlog of
  upstream fixes to be resolved in one dedicated, gold-set-validated pass.
- **Rival engine:** locked pipeline; **19 subcategory shelves live** (9 phase-1 + a 10-shelf new-category batch),
  all passing the consistency gate, each QA-audited (form relevance verified with evidence, a false-"only-you"
  duplicate guard added, name-facet framework for segment attributes like cocoa%/sugar-diet/functional-tier).
- **Knowledge/veda layers:** cumulative and config-driven — new subcategories inherit all improvements automatically.
- **Dashboards:** design system + example dashboards exist; the client showcase is the active next phase.
- **Open decisions** (segmentation calls that belong to the business): per-shelf form relevance, price-tier
  cutoffs, and segment facets — all catalogued, not guessed.

Full state + backlog: [`CURRENT_STATE_AND_ROADMAP.md`](CURRENT_STATE_AND_ROADMAP.md).

---

## 7. The operating principles (why the system is the way it is)

These are load-bearing — they explain most design decisions. Full detail with the stories behind them:
[`LEARNINGS.md`](LEARNINGS.md).

- **Accuracy > coverage.** Show less and be right. Blank beats a wrong value. An unearned claim is held, not shown.
- **Measure, never assume.** No number that hasn't been computed; verify before claiming "done".
- **GREEN ≠ CLEAN.** A gate that checks arithmetic proves consistency, not correctness. Real correctness is only
  found when a *consumer* depends on the data. So a separate QA layer (and the rival engine itself) asks "does
  this make sense in the real world?"
- **Fix the root, not the symptom.** If a problem recurs, the cause is upstream; encode every fix as a rule + an
  automated guard + a regression test so it cannot come back.
- **Rules for scale, AI for accuracy.** Deterministic rules do ~90% at scale; AI (judges, vision, labelling)
  catches the residual errors rules can't. Never rely on rules alone for final accuracy.
- **Config, not hardcodes.** Per-subcategory tunables live in config; the engine code carries no category names.
  A new category is a config entry + a run, and it inherits every prior improvement (the system compounds).
- **Verify before you fix.** An AI-flagged issue is a hypothesis — confirm it's real before changing code (two
  of the last review's "bugs" were false alarms that a blind fix would have broken working code).

---

## 8. How to navigate this KT

**New to the project? Read in this order:**
```
   1. GLOSSARY.md  (skim — so no term trips you up)
   2. README.md    (this — the idea + the two-engine mental model)
   3. LEARNINGS.md (the WHY — read before the how; it explains every design choice)
   4. MAPPING_ENGINE.md  →  5. RIVAL_ENGINE.md   (the two engines, in depth)
   6. DATA_PIPELINE.md   (where the data comes from + what it is / isn't)
   7. CURRENT_STATE_AND_ROADMAP.md   (where it stands + what's next)
```

| Doc | What it covers |
| --- | --- |
| `GLOSSARY.md` | plain-language definitions of every domain term — **read first if anything is unfamiliar** |
| `README.md` (this) | the idea, the two-engine model, data flow, current state, principles |
| `MAPPING_ENGINE.md` | identity engine — every stage, the algorithms, the veda layer, the gate |
| `RIVAL_ENGINE.md` | competition engine — every stage, the rival rules, the config model, the QA audit |
| `DATA_PIPELINE.md` | data sources, the 3-platform scrape shape, extraction, the folder/data contract |
| `LEARNINGS.md` | the hard-won lessons + the story behind each principle (the most valuable transfer) |
| `CURRENT_STATE_AND_ROADMAP.md` | what's done, what's open, the tracked backlog, the path forward |
