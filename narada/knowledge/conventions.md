# Narada Conventions — the shared contract every agent follows

> The single source of truth for data shapes. Every agent reads this so their
> outputs fit together. Append/refine as we learn (log changes in decisions.md).

---

## 1. The CLEAN PRODUCT schema (output of every extractor)

Every extractor must output a list of records with EXACTLY these fields
(use `null` when a field is genuinely absent — never invent):

| field | type | meaning | example |
|---|---|---|---|
| `platform` | string | blinkit / instamart / zepto | "blinkit" |
| `category` | string | our canonical category | "cold-drinks-juices" |
| `subcategory` | string | our canonical subcategory | "soft-drinks" |
| `source_id` | string | the platform's own product id | "385" |
| `name` | string | product display name (raw) | "Thums Up Soft Drink 750 ml" |
| `brand` | string\|null | brand if available | "Thums Up" |
| `pack_text` | string\|null | raw pack/variant text | "750 ml" |
| `price` | number | selling price in rupees (integer) | 40 |
| `mrp` | number\|null | MRP in rupees if shown | 45 |
| `in_stock` | bool | is it available | true |
| `image_url` | string\|null | product image | "https://..." |
| `raw_ref` | string | file + index to trace back to raw | "soft-drinks/page_1.json#12" |
| `pincode` | string | location | "560001" |

Money = **whole-rupee integers** (no decimals/float). (borrowed from brahma MP: money as smallest unit / integer.)

## 2. NORMALIZED fields (added by the normalizer-agent)

The normalizer adds these on top of the clean product:

| field | rule | example |
|---|---|---|
| `norm_name` | lowercase, strip punctuation, collapse spaces | "thums up soft drink 750ml" |
| `norm_brand` | canonical brand (map aliases: "Thumsup"→"thums up") | "thums up" |
| `qty_value` | numeric quantity | 750 |
| `qty_unit` | standardized unit: ml / l / g / kg / piece | "ml" |
| `qty_ml_or_g` | converted to base (ml for liquids, g for solids) | 750 |
| `pack_count` | 1 unless multipack ("Pack of 6" → 6) | 1 |
| `is_multipack` | true if pack_count > 1 | false |
| `dedupe_key` | platform + source_id (drop exact dupes) | "blinkit:385" |

**Unit rules:** "0.75 L" / "750 ML" / "750ml" → qty_value=750, qty_unit=ml, qty_ml_or_g=750.
1 L = 1000 ml, 1 kg = 1000 g.
**Multipack rule:** "6 x 250 ml" → pack_count=6, qty_value=250 (single-unit size). A 250ml single and a 6×250ml pack are DIFFERENT products — never match them.

## 3. The MAPPED MASTER PRODUCT schema (output of mapper-agent)

One row per real product, linking the platforms:

```json
{
  "master_id": "sd_0001",
  "display_name": "Thums Up 750ml",
  "brand": "thums up",
  "qty_ml_or_g": 750,
  "pack_count": 1,
  "matches": {
    "blinkit":   {"source_id":"385","price":40,"mrp":45,"in_stock":true},
    "zepto":     {"source_id":"z12","price":38,"mrp":45,"in_stock":true},
    "instamart": {"source_id":"i77","price":42,"mrp":45,"in_stock":false}
  },
  "confidence": 0.96,
  "review_status": "auto" 
}
```

- `confidence` 0–1. `review_status`: `auto` (>0.90) / `agent` (0.50–0.90 judged) / `human` (needs Roshan) / `rejected` (<0.50).
- A platform absent from `matches` = product not found there (→ white-space / coverage signal).

## 4. Matching rule (for the mapper-agent)

Two products are the SAME only if: **same brand + same qty_ml_or_g + same pack_count**, and names are semantically similar. Different size or pack_count = NOT the same. Only compare within the same `subcategory` (blocking).

## 5. File outputs

```
  narada-intel/soft-drinks/blinkit_clean.json      (extractor)
  narada-intel/soft-drinks/instamart_clean.json
  narada-intel/soft-drinks/zepto_clean.json
  narada-intel/soft-drinks/normalized.json          (normalizer, all 3 merged)
  narada-intel/soft-drinks/mapped.json              (mapper — master products)
  narada-intel/soft-drinks/price_benchmark.csv      (use-case)
```

All results are written to the SEPARATE `../narada-intel/` folder (not inside narada/).

**Human-readable rule:** every stage that writes a `.json` must ALSO write a sibling
`.csv` (same data, flat) so Roshan can open it in Excel and eyeball it easily.
JSON = for the next stage; CSV = for the human. (D-008)
