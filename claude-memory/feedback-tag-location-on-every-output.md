---
name: feedback-tag-location-on-every-output
description: "EVERY output row (use cases, matched data, all deliverables) must carry pincode + city + snapshot_date — clients filter by location at scale"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's rule (2026-07-11): **every output must carry LOCATION metadata — `pincode`, `city`, `snapshot_date` — as leading columns.**

**Why:** at scale the product covers many cities/pincodes, and the CLIENT filters the data by location (and by date/snapshot). If a row isn't tagged with where+when it came from, it's useless once we have >1 location. Same product, different pincode = different price/availability → must be filterable.

**How to apply:** on EVERY deliverable (UC1/UC2/... use-case CSVs, matched-product pages, summary, scoreboard), the first columns are `pincode · city · snapshot_date`. Source: `subcategories.py` `PINCODE` (560001) + `SNAPSHOT` (loc@date). City is a TODO pincode→city map when locations expand. Done for UC1_PRICE_BENCHMARK.csv + UC2_PRICE_PARITY.csv; apply to all future use cases + retrofit older outputs. Ties to [[project-staged-accuracy-plan]] (location scaling) and the "same products, new location → automatic" deal.
