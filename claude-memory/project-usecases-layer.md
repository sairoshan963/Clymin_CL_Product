---
name: project-usecases-layer
description: "Building the 12 core use cases on top of the matching engine — worker→checker→AI-verify, certified matches only, 1 use case = 1 file per category"
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**The use-cases layer (started 2026-07-11)** — the product ON TOP of the proven matching engine. Yash's original ask (~2 days before P1). The 12 core use cases (see [[reference-qcommerce-files]]).

**Buildable NOW on current single-snapshot matched data:** UC1 price-benchmark, UC2 cross-platform parity, UC4 discount-depth, UC5 fake-discount/MRP-inflation, UC7 share-of-shelf, UC10 gap/white-space, UC11 availability (point-in-time).
**Needs TIME-SERIES (ask Akash to scrape repeatedly):** UC3 repricing-speed, UC6 promo-calendar, UC9 new-SKU.
**Needs EXTRA data (Akash):** UC8 listing-position, UC12 ratings/reviews.

**The build pattern (Roshan's, = same discipline as matching):** WORKER (code — compute the metric) → CHECKER (rules — sanity/garbage guard, e.g. out-of-stock vs not-scraped) → AI-VERIFY (judgment — correct/sensible/actionable, double-verify high-stakes). Rated 8/10 as a design (strong but unproven; AI-verify for insight-quality is softer than for matching).

**HARD RULES:**
- Use cases run ONLY on CERTIFIED matches (`_shown_groups`) → the insight inherits the match's trust (garbage-in guard).
- **1 use case = 1 file, per category, NEVER mixed** (Roshan: he hands Yash one clean sheet per use case). e.g. `UC1_PRICE_BENCHMARK.csv`, `UC2_PRICE_PARITY.csv`.
- Every output row tagged with pincode+city+snapshot_date ([[feedback-tag-location-on-every-output]]).
- Output DECISIONS not raw data ("sell decisions not data").
- Big price gaps (>=40%) → AI-verify ("real promo or match/pack error?") before showing client.

**Done:** UC1 (per-unit ₹/100g benchmark) + UC2 (cross-platform parity, cheapest app + gaps + promo alerts) built for all 3 categories, split into separate files, location-tagged. Big-gap AI-verify caught 1 suspect (Britannia Choco Stars, sizes mismatch) → held. Scripts: `uc_price.py`, `uc_price_page.py`. **Next: UC5 fake-discount/MRP-inflation.** (P1 competitor-mapping = UC10 gap/competitor, parked for now; worker built in `competitor_worker.py`, too broad → needs product-type checker + AI-verify.)
