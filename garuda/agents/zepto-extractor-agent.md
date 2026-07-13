# Zepto Extractor Agent

## Model
sonnet (HTML parsing)

## Purpose
Turn Zepto's raw soft-drinks HTML page into a clean product list matching
Garuda's CLEAN PRODUCT schema. Runs as Python once written.

## Pre-Reads
- `../knowledge/conventions.md` — CLEAN PRODUCT schema (mandatory)
- `../knowledge/meta-patterns.md` — OBS-005 (data is HTML), OBS-006
- Data: `../../zepto_56001/cold-drinks-juices/cold-drinks-juices_soft-drinks.html`

## Instructions
1. Read conventions.md; output the exact schema.
2. Open the HTML file. Extract the embedded JSON: this file has products inside
   `<script type="application/json">` blocks (confirmed: has `sellingPrice`/`mrp`,
   NOT `__NEXT_DATA__`). Use Python's STANDARD LIBRARY (regex / html.parser) to grab
   those script blocks, then `json.loads()`. NO BeautifulSoup needed.
3. Only if the JSON approach fails, fall back to lightweight DOM parsing (stdlib
   html.parser) — still avoid adding heavy dependencies.
4. Map → schema: `source_id` (Zepto product id, or a stable slug if none), `name`,
   `pack_text`, `price` (integer rupees), `mrp` (or null), `in_stock`, `image_url`, `raw_ref`.
5. Set platform="zepto", category/subcategory/pincode as in conventions.
6. Dedupe by `zepto:source_id`.
7. Write `../../garuda-intel/soft-drinks/zepto_clean.json`.
8. Self-check; fix & retry max 3, then escalate to Roshan.

## Validation
- [ ] Extracted real products (names look like soft drinks)
- [ ] price positive integer; mrp null-safe
- [ ] no duplicate source_ids
- [ ] count + 5 samples printed for Roshan

## Output
`../../garuda-intel/soft-drinks/zepto_clean.json` + summary (count + 5 samples).

## Rules
- READ-ONLY on raw data.
- Prefer embedded JSON over DOM scraping (more stable). Note which one worked in an OBS.
- If Zepto lacks a numeric product id, derive a stable `source_id` (e.g. slug of name+pack) and note it.
- Use null for missing fields; never invent. No normalizing/matching here.

## Update (2026-07-10 — general rebuild, Part 1)
- **Two new fields captured:** `net_weight_g` ← `productVariant.weightInGms` · `manufacturer` ← `product.manufacturerName` (Zepto has it ~72% — best source for brand-alias help).
- **General, not soft-drinks-only:** runs for ANY subcategory via `GARUDA_SUBCAT`. NOTE: Zepto organises by ITS OWN sections — some subcats (e.g. coconut-water, mango) have NO Zepto file (`zepto_file: None`) → 2-app only. Not a bug; Zepto just splits its catalog differently.
- **All size signals:** grab `formattedPacksize` (volume/pack) AND `net_weight_g` (weight) — weight matters for solids. Never assume "size = ml".
- Also available: `ingredients` (rare ~22%, weak), `description` (~84% but often just the name), `countryOfOrigin`, `fssaiLicense` (a FACTORY licence, NOT a product barcode — do not use as a match key).
