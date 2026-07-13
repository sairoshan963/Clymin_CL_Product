# Platform: Instamart — extraction pattern (reusable across ALL categories)

> How Instamart (Swiggy) structures its data. CATEGORY-INDEPENDENT — reuse
> `instamart_extractor.py`; only change the category folder path.

## Data format
- Raw = **Swiggy "Gandalf" widget JSON**, deeply nested. Files: `.../<category>/<subcategory>/page_*.json`.
- Top keys include `instamart`, `categoryListingV2`, `searchPLV2`, etc.
- Products (SKUs) live deep inside `gridElements/.../variations[]`.

## Where the product is
A product SKU = a dict with `skuId` + `displayName` + a `price` dict. (Walk the tree for these.)

## Field mapping
| clean field | from |
|---|---|
| source_id | `skuId` |
| name | `displayName` |
| brand | `brandName`  ← real brand field ✅ (richest platform) |
| pack_text | `quantityDescription` ("750 ml x 4") |
| price | `price.offerPrice.units` → int (selling price) |
| mrp | `price.mrp.units` → int |
| in_stock | `inventory.inStock` |
| image_url | `imageIds[0]` (raw Swiggy image id) |

## Quirks / gotchas
- **Deep nesting:** must walk the tree; don't assume a fixed path. (OBS-004)
- **Duplicates:** dedupe by `instamart:source_id`.
- **Category is NARROW:** Instamart splits into many subfolders (soft-drinks / diet-soft-drinks / soda-and-mixers separate). One broad Blinkit folder may map to SEVERAL Instamart folders. (OBS-008)
- **Multipack-heavy:** many SKUs are "750 ml x 4" etc. → pack_count matters for matching.
- Prices are in **rupees** (units field).

## Reuse checklist for a new category
1. Point extractor at the right `.../<category>/<subcategory>/` — may need SEVERAL subfolders to cover one concept.
2. Same field mapping + dedupe apply.
3. If Swiggy changes its widget schema, inspect one file, log a new OBS here + add a regression check.
