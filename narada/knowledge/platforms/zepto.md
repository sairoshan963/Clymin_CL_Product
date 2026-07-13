# Platform: Zepto — extraction pattern (reusable across ALL categories)

> How Zepto structures its data. CATEGORY-INDEPENDENT — reuse `zepto_extractor.py`;
> only change the HTML file path.

## Data format
- Raw = **HTML page** (one file per subcategory): `.../<category>/<category>_<subcategory>.html`.
- Uses **Next.js RSC streaming** — product JSON is escaped inside the HTML (`\"key\"`).
- NO `__NEXT_DATA__` tag. NO BeautifulSoup needed.

## How to extract
1. Read HTML, unescape: `raw.replace('\\"', '"')`.
2. Brace-match each product object anchored on `"baseProductId"` → `json.loads`.
3. Keep dicts that have `discountedSellingPrice` / `sellingPrice`.

## Field mapping
| clean field | from |
|---|---|
| source_id | `id` (variant) or `objectId` / `baseProductId` |
| name | `product.name` (has marketing suffix after "\|" — normalizer strips) |
| brand | `product.brand` |
| pack_text | `productVariant.formattedPacksize` ("1 pc (750 ml)") |
| price | `discountedSellingPrice` ÷ 100 |
| mrp | `mrp` (or `productVariant.mrp`) ÷ 100 |
| in_stock | `availableQuantity` > 0 and not `outOfStock` |
| image_url | `productVariant.images[0]` |

## Quirks / gotchas — CRITICAL
- **Prices are in PAISE → ÷100** (4000 = ₹40). Forgetting this 100×'s every price. (OBS-009)
- Name/brand are in nested `product`; packsize in `productVariant`.
- Names carry marketing suffixes after "|" → normalizer strips them.
- No pagination — one HTML file per subcategory.

## Reuse checklist for a new category
1. Point extractor at `.../<category>/<category>_<subcategory>.html`.
2. Same unescape + brace-match + ÷100 apply.
3. If Zepto stops using RSC / adds `__NEXT_DATA__`, log a new OBS here + add a regression check.
