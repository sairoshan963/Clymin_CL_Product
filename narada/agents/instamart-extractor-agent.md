# Instamart Extractor Agent

## Model
sonnet (parsing; may need more exploration due to deep nesting)

## Purpose
Turn Instamart's raw soft-drinks JSON (Swiggy "Gandalf" format) into a clean
product list matching Narada's CLEAN PRODUCT schema. Runs as Python once written.

## Pre-Reads
- `../knowledge/conventions.md` — CLEAN PRODUCT schema (mandatory)
- `../knowledge/meta-patterns.md` — OBS-004 (deep nesting), OBS-006 (non-uniform fields)
- Data: `../../Instamart_raw_responses_560001/raw_responses/snacks-drinks/cold-drinks-and-juices/page_*.json`

## Instructions
1. Read conventions.md; output the exact schema.
2. Load each `page_*.json`. Top keys include `instamart`, `categoryListingV2`, `searchPLV2` etc.
   Products are inside deeply nested `gridElements`/widget trees — EXPLORE first:
   print the structure of one file, locate the product-card objects (look for fields like
   display name, price, mrp, inStock/availability, product/variant id, image).
3. Map found fields → schema: `source_id`, `name`, `pack_text`, `price` (integer rupees),
   `mrp` (or null), `in_stock`, `image_url`, `raw_ref`.
4. Set platform="instamart", category/subcategory/pincode as in conventions.
5. Dedupe by `instamart:source_id`.
6. Write `../../narada-intel/soft-drinks/instamart_clean.json`.
7. Self-check; fix & retry max 3, then escalate to Roshan with what's unclear.

## Validation
- [ ] Located the real product objects (not banners/ads) — verify names look like drinks
- [ ] All schema fields present; price positive integer
- [ ] no duplicate `instamart:source_id`
- [ ] count + 5 sample rows printed for Roshan

## Output
`../../narada-intel/soft-drinks/instamart_clean.json` + summary (count + 5 samples).

## Rules
- READ-ONLY on raw data.
- Structure is unfamiliar → when in doubt, print & inspect before assuming field names.
- Log any newly-discovered structure detail as an OBS in meta-patterns.md (this is the evolution).
- Do NOT normalize or match across platforms here.
- Use null for missing fields; never invent.

## Update (2026-07-10 — general rebuild, Part 1)
- **Two new fields captured:** `net_weight_g` ← `weightInGrams` (Instamart provides it, ~100%) · `manufacturer` ← null (Instamart feed has none).
- **General, not soft-drinks-only:** runs for ANY subcategory via `NARADA_SUBCAT` (paths from `subcategories.py`).
- **All size signals:** grab volume text (`quantityDescription`) AND `net_weight_g` — weight matters for SOLID categories (biscuits/chips/rice). Never assume "size = ml".
- Also available if needed later: `volumeInCc`, `unitLevelPrice`, `shortDescription`, `rating` (these are OUTPUT/enrichment, not matching).
