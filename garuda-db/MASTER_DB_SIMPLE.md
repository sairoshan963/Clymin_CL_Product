# Master Database — Simple Guide (Mapping Engine)

**What it is:** one clean, organized place (a Postgres database) that holds everything the mapping engine produced — the raw listings, the cleaned data, the matched products, and their prices. Instead of digging through hundreds of files, you ask the database one question and get the answer.

**The flow in one line:**
> Engine makes files → **build** tidies them + gives our own ids → **load** shelves them in Postgres → you query.

```
garuda-intel (JSON files)  →  build  →  data/*.csv  →  load  →  Postgres  →  you query
```

---

## What it contains (18 tables, in 4 groups)

### 1. The pipeline stages — every listing, step by step
| Table | What's inside | Purpose |
|---|---|---|
| `clean` | raw scraped listings, exactly as collected | the untouched input (traceability) |
| `normalized` | the cleaned "ID card" of each listing (brand, size, flavour…) | the tidy version the matcher reads |

### 2. The answer — the matched products (the core)
| Table | What's inside | Purpose |
|---|---|---|
| `products` | one row per **real product** (Coke 750ml = one row) | the golden catalog — the distinct products we found |
| `listings` | that product **on each app** (Coke on Blinkit, on Zepto…) | where each product is sold + its status |
| `observations` | each listing's **price · MRP · in-stock · date** | the price story over time (this one grows) |

### 3. The labels — descriptors, stored once
| Table | Purpose |
|---|---|
| `brands` | every brand, once |
| `categories` | category + subcategory (the shelf) |
| `segments` | the product type / rival arena (cola, potato-chips…) |
| `platforms` | Blinkit / Instamart / Zepto |
| `snapshots` | which date + city a scrape is from |

### 4. The dictionary — what the engine "knows"
| Table | Purpose |
|---|---|
| `veda_flavours`, `veda_forms`, `veda_add_ins` | known flavours / pack formats / add-ins |
| `veda_sugar_tokens`, `veda_flavour_synonyms` | sugar words, flavour spellings |
| `veda_brand_aliases` | brand name fixes (thumsup → thums up) |
| `veda_segment_families`, `veda_category_config` | segment groups, price unit per category |

---

## The 3 tables that matter most
- **`products`** = the real products (deduplicated — same product across apps = one row).
- **`listings`** = each product on each app (one product → up to 3 listings).
- **`observations`** = each listing's price on each date → **this is what lets us track prices over time** (the whole point of competitive intelligence).

## Every product has a status
- **matched** — found on 2+ apps (we can compare it)
- **single** — on one app only
- **held** — doubtful (big price gap / bundled SKUs) → **never shown as a real match** (we protect trust)

## Quick example
```sql
SELECT * FROM v_matched WHERE display_name LIKE 'Coca-Cola Zero%';
→ blinkit ₹38 · instamart ₹37 · zepto ₹38
```

## The one rule to remember
> **Change anything on disk → run `bash garuda-db/refresh_db.sh` → the database matches disk exactly.**
> New category, new prices, deleted shelf — all reflected after that one command. (Price history keeps piling up; it's never wiped.)

## Current contents (snapshot 2026-06-29, Bangalore)
- 5 categories · 40 subcategories · 3 apps
- **5,943 products · 6,811 listings · 6,811 price observations**
- clean, verified: every listing on the right product, nothing double-counted, doubtful groupings held back.
