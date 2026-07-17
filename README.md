> # 🔒 STABLE BASELINE — frozen known-good prototype
>
> **This branch (`stable-baseline-2026-07-17`) is a frozen snapshot of the working prototype** —
> the last-known-good state before heavy mapping-engine changes began. It is kept as the **fallback
> reference**: if a change on the dev line breaks something, this is what you return to.
>
> - ❄️ **Do not commit new work here.** This branch stays frozen on purpose.
> - 🔧 **Active development happens on `mapping-engine-dev`.**
> - 🚫 `main` / `master` are never used.
>
> Snapshot state: 7 categories · 7,573 products · 8,374 listings · 563 cross-app matches (0 false merges) · all guards green.

---

# Garuda — Q-Commerce Competitive Intelligence

Garuda is a competitive-intelligence engine for FMCG brands selling on India's quick-commerce
platforms — **Blinkit, Instamart, and Zepto**. It takes raw scraped product listings from all three
apps, figures out **which listings are the same product across apps** (the hard part), and turns that
into decision-ready intelligence: price gaps, discount depth, share-of-shelf, availability, and
whitespace opportunities.

> **The core bet:** the value isn't the data — it's the *matching*. Once you know "this Blinkit
> listing = this Zepto listing = this Instamart listing," every price/discount/availability question
> becomes answerable. The matching engine is the brain; everything else builds on it.

---

## What it produces

Per category, on **certified** cross-app matches, Garuda generates use-case outputs (in `garuda-intel/<category>/`):

| Use case | Question it answers |
|---|---|
| **Price positioning / Rivals** | Who are my price-comparable rivals, and where do I sit? |
| **Price parity (UC2)** | Is the same product priced differently across apps? |
| **Discount depth (UC4)** | Who's discounting hardest, and how deep? |
| **Fake discount (UC5)** | Is an "MRP" inflated to fake a discount? |
| **Share of shelf (UC7)** | How much of a segment does each brand occupy? |
| **Whitespace (UC10)** | What do rivals sell (platform / claim / price-band) that I don't? |
| **Availability (UC11)** | What's out of stock, where? |
| **Pack-size & format** | What sizes/formats do rivals offer that I'm missing? |
| **Platform coverage** | Which brands are on how many apps? |

Every insight in the risk-sensitive use cases (whitespace, pack-size) passes a **two-judge AI
double-verification** — shown only if two independent judges agree it's real.

---

## How it works (the pipeline)

```
Raw scrape (per app, per category)          garuda-data/
        │
        ▼
1. Extract → clean            per-app listings, deduped by (platform, source_id, pincode)
2. Normalize                  tidy names, brands, sizes, flavours
3. Variant-scan               flavour / size / add-in tags
4. Map (rules)                group same-product candidates across apps   ← the engine
        │
        ▼
5. Certify (2 AI judges)      neutral + adversarial; a match is kept only if BOTH agree
        │
        ▼
6. Master database (Postgres) one row per real product + per listing + price/stock observations
        │
        ▼
7. Use cases                  read the DB → the intelligence outputs above
```

**Key design choices**

- **Trust the platform's product ID.** The same product cross-listed in several category folders
  (a platform sales tactic) collapses to one listing by `(platform, source_id, pincode)` — and keeps
  a `seen_in_categories` tag so no signal is dropped.
- **Location-independent product identity (CLY ids).** A product is the same product in any city;
  only price/stock (observations) change by location — so the design scales to multiple pincodes.
- **Precision first.** The matcher is tuned so **over-merge (gluing different products together) stays
  at 0** on the gold set, even at the cost of a few missed matches. A wrong match is worse than a
  missing one.
- **Counts are deduplicated products, not raw groups.** The number you see is real distinct products,
  never inflated by the platforms' cross-listing.

---

## Repository layout

| Path | What's in it |
|---|---|
| `garuda/` | The engine — `src/` (Python pipeline), `agents/`, `knowledge/`, plus governance docs (`CONSTITUTION.md`, `AGENTS.md`, `AKASH_DATA_ASKS.md`) |
| `garuda-data/` | Raw scraped responses (Blinkit / Instamart / Zepto, pincode 560001) |
| `garuda-db/` | Master database — `build_master_db.py`, `load_postgres.py`, `schema.sql`, `build_all.sh`, guards, `docker-compose.yml` |
| `garuda-intel/` | Outputs — per-category use-case CSVs, coverage, matched pages |
| `garuda-veda/` | The knowledge base — brands, flavours, packs, `usecase-config.json`, `variant-config.json`, category configs |
| `garuda-idea/` | Architecture & concept docs (`ARCHITECTURE.md`, `MAPPING_LOGIC.md`) |
| `mapping-engine-game/` | Strategy notes (rules / embeddings / vision approaches) |

---

## Running it

**Prerequisites:** Python venv (`.venv`), Docker (for Postgres).

```bash
# 1. Start the database
docker compose -f garuda-db/docker-compose.yml up -d      # Postgres on :5435

# 2. Map one category end-to-end (deterministic stages; AI certification is a separate step)
GARUDA_CATEGORY=<category> ./garuda/src/run_category_mapping.sh

# 3. Build / refresh the master DB from the engine output (+ all guards)
./garuda-db/build_all.sh

# 4. Generate the use-case outputs on the current DB
./garuda/src/run_usecases.sh <category ...>
```

`build_all.sh` runs the full chain and **fails loud** if anything is inconsistent — integrity guard
(no over-merge / no data loss), gold-set precision gate (over-merge must be 0), engine↔DB
reconciliation, and an output health check.

---

## Current state

- **7 categories** live end-to-end: cold-drinks-juices, biscuits, chips-namkeen, chocolates,
  tea-coffee, oil-ghee, dairy
- **7,573 products · 8,374 listings** (Bangalore 560001 snapshot)
- **563 cross-app matches**, every one double-verified — **0 false merges**
- All guards green (integrity, gold-set precision, reconciliation, health check)

---

## Branch strategy

| Branch | Role |
|---|---|
| `stable-baseline-2026-07-17` | **This branch** — frozen known-good prototype, the fallback reference. Do not commit here. |
| `mapping-engine-dev` | Active working branch for engine changes. |
| others (`onboard-*`, `master-database`, …) | Historical work branches, kept for reference. |

> Work happens on `mapping-engine-dev` (or feature branches off it). **`main` / `master` are never
> pushed to the remote.**

---

## Roadmap (toward scale)

The matching *logic* is the moat; the rest is standard engineering. Priorities for millions of products:

1. **Tiered verification** — auto-certify obvious matches by rules; send only the ambiguous ~10% to AI.
2. **Incremental processing** — map only new/changed listings; append price/stock for the rest.
3. **Persistent catalog + fingerprint lookup** — resolve new listings against the catalog in O(new).
4. **Multi-modal image matching** — image embeddings + vector search, *gated by size* (never image-only).
5. **Observations partitioning** — time-series/pincode partitions for the price×location×time data.
6. **Trust layer** — match-quality drift monitoring, a continuous-learning gold set, a prioritized
   human-review queue for the genuinely ambiguous.
