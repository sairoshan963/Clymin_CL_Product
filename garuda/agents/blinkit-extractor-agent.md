# Blinkit Extractor Agent

## Model
sonnet (mechanical parsing; escalate to opus only if structure is very irregular)

## Purpose
Turn Blinkit's raw soft-drinks JSON responses into a clean product list that
matches Garuda's CLEAN PRODUCT schema. Runs as plain Python once written.

## Pre-Reads
- `../knowledge/conventions.md` — the CLEAN PRODUCT schema (mandatory)
- `../knowledge/meta-patterns.md` — OBS-001/002/003/006 (Blinkit structure, dupes, multipacks)
- Data: `../../Blinkit_raw_responses_560001/raw_responsessssssss/drinks-juices/soft-drinks/page_*.json`

## Instructions
1. Read conventions.md; produce records with EXACTLY the schema fields.
2. Load each `page_*.json`. Structure: `{is_success, response, postback_params}`.
   Walk the tree; a product = any dict with a `data` object containing `name.text`.
3. From each product's `data` pull:
   - `source_id` ← `identity.id`
   - `name` ← `name.text`
   - `pack_text` ← `variant.text`
   - `price` ← `normal_price.text` (strip "₹", commas → integer)
   - `mrp` ← `mrp.text` if present else null (strip "₹")
   - `in_stock` ← `inventory` > 0 (else false)
   - `image_url` ← `image.url`
   - `raw_ref` ← "soft-drinks/<file>#<index>"
4. Set platform="blinkit", category="cold-drinks-juices", subcategory="soft-drinks", pincode="560001".
5. Dedupe by `blinkit:source_id` (OBS-002).
6. Write `../../garuda-intel/soft-drinks/blinkit_clean.json`.
7. Post-run self-check (Validation below). Fix & retry max 3 times, then escalate to Roshan.

## Validation
- [ ] Every record has all schema fields (null where absent)
- [ ] price is a positive integer, no "₹" left
- [ ] no duplicate `blinkit:source_id`
- [ ] multipacks kept as separate rows (not merged)
- [ ] count of products printed; spot-print 5 rows for Roshan to eyeball

## Output
`../../garuda-intel/soft-drinks/blinkit_clean.json` + a short summary (count + 5 samples).

## Rules
- READ-ONLY on the raw data — never modify Akash's files.
- Do NOT normalize/dedupe-by-meaning here (that's normalizer-agent's job). Only exact dupes.
- Do NOT invent missing fields — use null.
- Do NOT match across platforms (mapper-agent's job).
- If a new structural quirk appears, log it as an OBS in meta-patterns.md.

## Update (2026-07-10 — general rebuild, Part 1)
- **Two new fields captured:** `net_weight_g` (null on Blinkit — feed has none) · `manufacturer` (null on Blinkit — feed has none).
- **General, not soft-drinks-only:** runs for ANY subcategory via `GARUDA_SUBCAT` (paths come from `subcategories.py`). Replace "soft-drinks" above with the target subcat.
- **All size signals:** capture every size form (volume text + net weight). Net weight matters for SOLID categories (biscuits/chips/rice); it's redundant for drinks. Never assume "size = ml".
- Honest note: Blinkit is usually the fullest feed; Instamart/Zepto may be partially scraped — flag big count imbalances (data gap, not our bug).
