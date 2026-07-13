# Platform: Blinkit — extraction pattern (reusable across ALL categories)

> How Blinkit structures its data. This is CATEGORY-INDEPENDENT — any new
> category/subcategory follows this same pattern. Reuse `blinkit_extractor.py`;
> only change the category folder path.

## Data format
- Raw = **widget JSON**. One file per page: `.../<category>/<subcategory>/page_*.json`.
- Top structure: `{is_success, response, postback_params}`.
- Products are nested inside display widgets in `response`.

## Where the product is
A product = any dict with a `data` object whose `data.name.text` exists AND
`data.normal_price` exists (this filters out banners/section headers).

## Field mapping (data.*)
| clean field | from |
|---|---|
| source_id | `identity.id` |
| name | `name.text` |
| pack_text | `variant.text` |
| price | `normal_price.text` → strip "₹"/commas → int |
| mrp | `mrp.text` if present else null |
| in_stock | `inventory` > 0 |
| image_url | `image.url` |

## Quirks / gotchas (must handle in every category)
- **Duplicates:** same product appears in multiple widgets → dedupe by `blinkit:source_id`. (OBS-002)
- **Multipacks:** "Pack of N" are separate SKUs with own ids/variant text → keep separate. (OBS-003)
- **Missing MRP:** some items have no mrp → null, never invent. (OBS-006)
- **No brand field:** brand is inside the name; leave `brand=null` (normalizer derives it). 
- **Category is BROAD:** Blinkit folders lump variants together (vs Instamart/Zepto narrow). (OBS-008)
- Prices are in **rupees** (not paise).

## Reuse checklist for a new category
1. Point extractor at `.../<category>/<subcategory>/page_*.json`.
2. Same field mapping applies. Same dedupe. Same multipack handling.
3. If the widget structure differs (Blinkit redesign), log a new OBS here + add a regression check.
