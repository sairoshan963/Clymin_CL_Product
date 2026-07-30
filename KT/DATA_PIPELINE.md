# Data Pipeline & Data Reality

**Audience:** the incoming technical owner (CTO). **Purpose:** everything about the DATA — where it comes from, its
shape on each platform, how raw becomes clean, the folder/data contract every engine relies on, and — most important —
**what the data actually is vs. what it is not**, so nothing gets designed around data we do not have.
**This document names work, not people.** Everything below is grounded in the code and data in this repo.

> **One-line mental model:** three platforms, three completely different raw shapes, three diverging taxonomies →
> one per-platform extractor each → a shared clean schema → a normalized "ID card" per listing → and everything
> keyed by **subcategory** (`GARUDA_SUBCAT`). A single snapshot of Bangalore `560001` on `2026-06-29`. No time
> series yet. No sales, no velocity, no checkout price.

---

## 1. Where the data comes from

We do **not** scrape. A separate **scrape/data team** runs the extraction and hands us raw response dumps. The engine
(`garuda`) builds strictly **on top of** that raw input and treats it as **read-only, source-of-truth input**.

- **Location of the raw input:** `garuda-data/` at the repo root. It is **local-only, git-ignored** (~4 GB — git is
  not for large blobs). For a new machine, the folder is copied over from the data team's bucket. The engine finds it
  via `subcategories.py → DATA_ROOT = <repo>/garuda-data`.
- **Current coverage (the whole dataset on disk today):** one city / pincode (**Bangalore, 560001**), **one snapshot
  date (~2026-06-29)**, full category trees per platform. From `garuda-data/manifest.json`:

| Platform  | Raw folder                          | Files | Size    | Raw format |
| --------- | ----------------------------------- | ----- | ------- | ---------- |
| Blinkit   | `Blinkit_raw_responses_560001`      | 2,716 | 2.87 GB | JSON (display-widget tree) |
| Instamart | `Instamart_raw_responses_560001`    | 2,004 | 1.34 GB | JSON (Swiggy "Gandalf" deep nesting) |
| Zepto     | `zepto_56001`                       | 218   | 0.13 GB | HTML (Next.js RSC, embedded escaped JSON) |

**Reality check to internalize now:** this is a **single-snapshot, single-city POC dataset**, not a live feed. The
sizes and taxonomies are real, but nothing in the current pull is a time series, and everything is pincode `560001`.

---

## 2. Three platforms, three taxonomies (this is the core data problem)

The single most important data fact: **each platform organizes its catalog differently.** The same real-world
subcategory lives in a different folder, under a different parent, split or lumped differently, on each app. There is
no shared category ID across platforms. Our `subcategories.py` registry exists **precisely to absorb this divergence**
— it maps *our* subcategory to *each platform's* folder/file path.

Concrete divergence for one subcategory — **`soft-drinks`** (from `subcategories.py`):

```
OUR SUBCATEGORY: soft-drinks
   ├─ Blinkit   → garuda-data/.../raw_responsessssssss/drinks-juices/soft-drinks/        (page_*.json)
   ├─ Instamart → garuda-data/.../raw_responses/snacks-drinks/cold-drinks-and-juices/soft-drinks/  (page_*.json)
   └─ Zepto     → garuda-data/.../zepto_56001/cold-drinks-juices/cold-drinks-juices_soft-drinks.html  (single file)
```

The divergence takes several distinct shapes, and each one is handled in the registry:

| Divergence pattern | Example | How the registry handles it |
| --- | --- | --- |
| Different parent-category names | Blinkit `drinks-juices`, Instamart `snacks-drinks/cold-drinks-and-juices`, Zepto `cold-drinks-juices` | per-platform path helpers (`_bl`, `_in`, `_ze`) |
| One app **lumps** what another **splits** | Instamart puts all of chips+namkeen+nachos+popcorn in one `chips-and-namkeens` folder; Blinkit/Zepto split them | multiple our-subcats point at the **same** Instamart folder |
| One app **splits** what another **lumps** | Oil/ghee: apps split by oil TYPE across many folders | folder value is a **LIST** of folders; extractors accept a list |
| A subcategory exists on **only some** apps | `mango-drinks`, `coconut-water` (no Zepto); `concentrates-syrups` (Blinkit only) | that platform's path is `None` → extractor emits **0 products** for it |
| One app files a product under a **wrong/coarse** shelf | Zepto lumps ketchup into `breakfast-sauces`; kombucha lands in `cold-coffee-iced-tea` | downstream type-labeller / rival gate separates within the shelf |

**Why this matters to a CTO:** you cannot assume any cross-platform join on category. The only thing that ties a
Blinkit shelf to an Instamart shelf to a Zepto file is the **hand-curated registry entry**. Onboarding a new
subcategory is *mostly* the work of discovering where it lives on each of the three apps.

The registry has grown to ~60 subcategories across ~11 categories (drinks, biscuits, chips/namkeen, chocolates,
tea/coffee, oil/ghee, dairy, instant-food, sauces/spreads, dry-fruits/cereals, atta/rice, ice-cream). Each was added
as a config line, not new code.

---

## 3. The raw shape on each platform (what the extractor must dig through)

Each platform buries the product in a totally different structure. The extractors walk each shape and pull the same
logical fields out. Real examples below are from the `soft-drinks` snapshot.

### 3.1 Blinkit — display-widget JSON tree
Top level: `{ is_success, response, postback_params }`. Products are **display widgets** scattered through a deep
tree. A product = a dict whose `data` has `name.text` **and** a `normal_price` dict. The extractor recursively walks
the tree (`iter_products`) and yields the parent snippet (so it can also read the sibling `tracking` block).

```
data.identity.id          → "206598"                          (source_id)
data.name.text            → "Coca-Cola Diet Coke Diets & Lights"
data.brand_name.text      → "Coca-Cola"                        (Blinkit DOES give brand)
data.variant.text         → "330 ml"                           (pack_text)
data.normal_price.text    → "₹50"                              (parsed to int 50)
data.mrp.text             → (often ABSENT → mrp null)
data.inventory            → 18                                 (>0 ⇒ in_stock)
data.image.url            → https://cdn.grofers.com/...
tracking.common_attributes.ptype  → platform_type (~100% present)
group_actions…variant sheet title → platform_form (packaging word, ~18–36%)
```
Blinkit carries **no** net weight and **no** manufacturer. Prices are rupee strings (`"₹50"`, `"₹1,250"`).

### 3.2 Instamart — Swiggy "Gandalf" deep-nested JSON
Each SKU is a `variation`-style dict identified by `skuId` + `displayName` + a `price` dict. The extractor threads the
nearest `parentProductId` down to each SKU (that's the master id grouping a product's size variants).

```
skuId                          → "G6VL6CIRD3"                  (source_id)
parentProductId                → master id (groups size variants) → product_id
displayName                    → "Coca-Cola Zero Soft drink Pet Bottle"
brandName                      → "Coke Zero"
quantityDescription            → "750 ml x 4"                  (pack_text — note the multipack)
price.offerPrice.units         → 148                           (selling price; required)
price.mrp.units                → 160
inventory.inStock              → true
weightInGrams                  → 3000                          (net_weight_g — real, matters for solids)
subCategoryType                → "Cola Soft Drinks"            (platform_type, ~100%)
imageIds[0]                    → raw Swiggy imageId
```
Instamart is the richest single-SKU shape (it even carries `weightInGrams`), but carries **no** manufacturer.
The raw also has many fields we **do not** extract (`rating`, `sla`, `podId`, `attributeTags`, `aiAttributeTags`,
`offerCallouts`, `vegClassifier`, …) — see §9.

### 3.3 Zepto — HTML with embedded RSC JSON
No JSON API. Zepto ships **HTML** (Next.js React-Server-Components streaming) with product JSON embedded and
`\"`-escaped inline. The extractor: reads the file, un-escapes, finds each `"baseProductId"` occurrence, and
**brace-matches** the enclosing `{…}` object (no BeautifulSoup). **Prices are in PAISE (÷100).** Also note: one
subcategory = **one HTML file** (not a folder of pages).

```
d.id / d.objectId              → source_id
d.baseProductId                → master product_id (100% present)
d.discountedSellingPrice       → 3800 paise → ₹38   (selling; falls back to sellingPrice)
d.mrp                          → 4000 paise → ₹40
d.availableQuantity            → >0 ⇒ in_stock (unless outOfStock)
product.name / product.brand   → name / brand
product.manufacturerName       → manufacturer (Zepto is the ONLY app that gives this)
productVariant.formattedPacksize → "1 pc (750 ml)"   (pack_text)
productVariant.weightInGms     → net_weight_g
product.l3CategoryDetails.name → platform_type (~89%)
```
Zepto raw also carries `discountPercent`, `discountAmount`, `ratingSummary`, `ingredients`, `countryOfOrigin`, etc.
that we do not currently materialize (see §9).

### 3.4 Side-by-side summary

| Logical field | Blinkit | Instamart | Zepto |
| --- | --- | --- | --- |
| Format | widget JSON | Gandalf JSON | RSC HTML + embedded JSON |
| Unit on disk | folder of `page_*.json` | folder of `page_*.json` | one `.html` per subcat |
| Price encoding | `"₹50"` string | integer `units` | **paise** (÷100) |
| Brand | ✅ `brand_name` | ✅ `brandName` | ✅ `product.brand` |
| Net weight (g) | ❌ | ✅ `weightInGrams` | ✅ `weightInGms` |
| Manufacturer | ❌ | ❌ | ✅ `manufacturerName` |
| Platform product-type | ✅ ~100% | ✅ ~100% | ✅ ~89% |
| Master/parent id | = source_id | `parentProductId` | `baseProductId` (100%) |

---

## 4. The scrape contract: cadence + fields per cycle

There are **two layers** here, and a CTO must not conflate them:

**(A) What the extraction engine is designed to capture per store per cycle (the target contract).**
The scrape/data team's engine captures the full app surface per location: **catalog presence, stock / PDP status,
price, discount, listing/search rank, timestamps, and scrape-health markers**, ideally across thousands of dark-store
locations, multiple times a day.

**(B) What is actually on disk and flowing through the engine today (the current reality).**
The delivered pull we process is **one snapshot** (`560001 @ 2026-06-29`), and the extractors materialize only a
**subset** of fields into the clean schema. The gap between (A) and (B) is real and is tracked as explicit asks in
`garuda/AKASH_DATA_ASKS.md`. **Design against (B), not (A).**

| Field / capability | In the target contract (A) | In the clean data today (B) | Notes |
| --- | --- | --- | --- |
| Catalog presence (is the SKU listed) | yes | **yes** | one row per listed SKU per platform |
| Stock status | yes | **yes** — `in_stock` bool | derived from inventory/availableQuantity |
| PDP / product-state | yes | partial | Blinkit `is_sold_out`/`product_state` seen in raw, not carried |
| Price (selling) | yes | **yes** — `price` | required; row dropped if missing |
| MRP | yes | **yes (when present)** — `mrp` | often null on Blinkit |
| Discount | yes | **derived, not stored** | computable as `mrp − price`; raw discount fields not materialized |
| Listing / search rank | yes | **NO** | only page-order via `raw_ref` (`page_3.json#12`); true rank is a pending ask (#4) |
| Timestamps (per-cycle) | yes | **NO per-row** | one run-level snapshot constant (`SNAPSHOT`), not a per-row scrape time |
| Scrape-health / completeness | yes | **NO** | we cannot tell "full listing captured" from "partial pull" (ask #6) |
| Time series (repeat cycles) | yes | **NO** | single snapshot only; blocks any over-time use case (ask #3) |
| Ratings & reviews | yes | **NO** | present in raw (all 3 apps) but not extracted (ask #4) |

**Consequence:** three use cases that need time (repricing-speed, promo-calendar, new-SKU detection) and two that
need rank/ratings **cannot be built on the current pull** — not an engine limitation, a data-availability one.

---

## 5. Raw → clean extraction

Three per-platform extractors, one per raw shape, all driven by the same registry and all writing the **same clean
schema**. They are **pure readers** — they never modify `garuda-data/`.

```
garuda-data/<platform tree>/…            (RAW, read-only, per platform)
        │
        │   GARUDA_SUBCAT=<subcat> python3 garuda/src/<platform>_extractor.py
        │     • blinkit_extractor.py   → walks widget tree,  page_*.json
        │     • instamart_extractor.py → walks Gandalf nesting, page_*.json
        │     • zepto_extractor.py     → brace-matches embedded JSON, single .html
        ▼
garuda-intel/<category>/<subcat>/<platform>_clean.json  (+ .csv for eyeballing)
        │
        │   python3 garuda/src/normalizer.py   (merges the 3 clean lists)
        ▼
garuda-intel/<category>/<subcat>/normalized.json  (+ .csv)   ← the per-listing "ID card"
```

**Clean schema (identical across all three platforms)** — the extractors' output columns:

```
platform · category · subcategory · source_id · name · brand · pack_text ·
net_weight_g · manufacturer · platform_type · platform_form · product_id ·
price · mrp · in_stock · image_url · raw_ref · pincode
```

Key extraction behaviors worth knowing:
- **`page_*.json` glob only.** Extractors read `page_*.json`; sidecar files like Blinkit's `_complete.json` are
  ignored on purpose.
- **De-dupe within a platform** by `source_id` (first occurrence wins) — the app repeats the same card across widgets.
- **A row is dropped if it has no selling price** (all three extractors require a price).
- **"Not carried" is a clean exit, not an error.** If the registry path is `None` or the folder is missing, the
  extractor writes an **empty** `<platform>_clean.json` and exits 0. (This is convenient but is also where the
  silent-empty trap lives — see §7.)
- **Provenance is preserved.** `raw_ref` records the exact source (`soft-drinks/page_1.json#0`) so any clean row can
  be traced back to the raw object. An audit step (`audit_raw_to_clean.py`) independently re-parses raw to prove no
  product was silently lost and no field dropped.

---

## 6. `normalized.json` — the per-listing ID card

`normalizer.py` merges the 3 `*_clean.json` lists and adds **normalized, matchable attributes**. It only *cleans and
standardizes* — it does **not** match across platforms (that's the mapping engine's job). The design intent is to
**break each product into all its pieces** so every piece is visible and auditable in the file, not hidden in a
matcher.

Fields added on top of the clean schema (real example: `Coca-Cola Diet Coke`, `330 ml`):

| Field | Meaning | Example |
| --- | --- | --- |
| `norm_name` | lower-cased, punctuation-stripped name | `coca cola diet coke diets lights` |
| `norm_brand` | brand run through the veda alias map | `coca-cola` |
| `company` / `sub_brand` / `canonical_brand` | brand hierarchy from `garuda-veda/brand_registry.json` + `brand_canonical.json` | `Coca-Cola` / `` / `coca-cola` |
| `qty_value` / `qty_unit` / `qty_ml_or_g` / `qty_family` | quantity parsed to base ml/g (config-driven from `units.json`) | `330 / ml / 330 / volume` |
| `pack_count` / `is_multipack` | multipack count from `"750 ml x 4"`, `"pack of 6"` | `1 / false` |
| `flavour` / `add_in` / `sugar` / `form` | the ID card — from veda vocab | `cola / / diet / ` |
| `card_confidence` / `card_flags` | how trustworthy the card is (low = held) | `high / ` |
| `prov_brand` / `prov_size` | provenance: field vs derived vs missing | `field / structured` |
| `single_product_brand` | brand with only one product (can't self-learn variants) | `false` |
| `dedupe_key` | `platform:source_id` | `blinkit:206598` |

Two important **guardrails** encoded here (both learned the hard way):
- **Unknown units are flagged, never defaulted.** `parse_qty` keeps everything in base ml/g; a unit it has never
  seen is collected into `_unknown_units.json` and printed as a smoke-alarm — it is **not** silently assumed to be ml.
- **Blank beats wrong.** Missing size/brand ⇒ the row gets `card_confidence: low` and a flag, rather than a guessed
  value. Downstream stages hold low-confidence cards instead of showing them.

---

## 7. The subcategory is the unit of processing (and its silent-0 trap)

**Everything runs one subcategory at a time**, selected by the `GARUDA_SUBCAT` env var and resolved through
`subcategories.py`:

```bash
GARUDA_SUBCAT=energy-drinks python3 garuda/src/blinkit_extractor.py
GARUDA_SUBCAT=energy-drinks python3 garuda/src/instamart_extractor.py
GARUDA_SUBCAT=energy-drinks python3 garuda/src/zepto_extractor.py
GARUDA_SUBCAT=energy-drinks python3 garuda/src/normalizer.py
```

`cfg()` reads `GARUDA_SUBCAT` (default `soft-drinks`), looks it up in the `CONFIG` dict, and returns that subcat's
per-platform paths. `out_dir()` maps it to `garuda-intel/<category>/<subcategory>/`.

### ⚠️ The trap: a missing registry entry silently yields 0 products
`cfg()` **does** raise on a subcat that is not in `CONFIG` at all (`Unknown subcategory …`). The dangerous case is the
**half-onboarded** one: a subcategory that exists in one config (e.g. `usecase-config.json`) but **not** in
`subcategories.py`, or whose platform paths point at a folder that isn't there. Then:

- the extractor finds no folder → writes an **empty** clean file → **exits 0**;
- normalize runs on empty input → writes an empty `normalized.json` → **exits 0**;
- every downstream stage runs clean and green — on **nothing**.

The result is a report that looks "done" but is **silently empty**. This has actually happened (the `chocolates`
config mismatch, documented in `NEW_CATEGORY_READINESS.md` #1/#2). The mitigations now in place:
- **`preflight.py`** — checks every required config + data file exists for a category and prints a **ready / not-ready**
  report, turning "silent empty" into "loud: missing X, Y" before use cases run.
- **Non-empty verification** in the onboarding recipe — a new subcat must produce non-empty output *and* pass the
  publish gate before it is considered done.

**Rule for the CTO:** treat "0 products, exit 0" as a **red flag to investigate**, never as a valid empty result,
until preflight says the category is ready.

---

## 8. The folder / data contract (the four homes)

Four top-level homes, each with a distinct owner and direction of flow. Nothing writes upstream of itself.

```
garuda-data/                RAW scrape input, per platform, by category folder.  LOCAL-ONLY, git-ignored.
   │                        Owned by the scrape/data team. READ-ONLY to every engine.
   │   stage-1 extractors  (blinkit/instamart/zepto_extractor.py)  +  normalizer.py
   ▼
garuda-intel/               MAPPING-engine output.  <category>/<subcat>/…
   │                        <platform>_clean.json · normalized.json · mapped.json · _shown_groups.json …
   │                        THE ONLY legal global count source: garuda-intel/products_global.json
   │   the rival engine READS normalized.json here (read-only) — deliberately not the final product view
   ▼
garuda-rival-intel/         RIVAL-engine output.  <category>/<subcat>/…
   │                        rivals.json · the rival CSVs · the HTML review pages · gate_status.json …
   ▼
(dashboards / use-case layer consumes both)

garuda-veda/                SHARED KNOWLEDGE (mapping) — ONE copy, never duplicated.
                            brand_registry.json · brand_canonical.json · units.json · variant-config.json ·
                            segment_families.json · usecase-config.json · categories/ · data/ …
garuda-rival-veda/          rival-side cumulative knowledge (type/flavour/form caches, size/price bands, tunables)
```

Contract rules that are **load-bearing** (from `CLAUDE.md` / `ENGINE_OWNERSHIP.md`):
- **Rival reads engine output; never writes it and never `import mapper`** (the mapper executes on import and would
  rewrite outputs). Shared logic is *copied* into `rival/` with a resync header, not imported.
- **Never quote a number summed from per-subcategory files.** The same product is listed on 2+ shelves, so per-shelf
  sums double-count (measured: 802→769, 8,901→7,699). The only legal headline sources are
  `garuda-intel/products_global.json` (written by stage-3.5 dedup) and `publish_gate.py`.
- **veda is shared, single-copy.** Both engines read it; it is the knowledge that makes them compound over time.

---

## 9. Location & snapshot tagging

Every clean/normalized row carries **location** so clients can filter by market:
- `pincode` is written onto **every row** by every extractor (currently always `560001`).
- `city` resolves from pincode via `PINCODE_CITY` in `subcategories.py` (`560001 → Bangalore`) — resolved from the
  code, **not** hard-coded downstream.
- `SNAPSHOT` (default `560001@2026-06-29`, overridable via `GARUDA_SNAPSHOT`) stamps *when/where* a
  brand/flavour was first/last seen in the veda knowledge layer. Note: snapshot is a **run-level constant**, not a
  per-row scrape timestamp — there is currently no per-row capture time (see §4).

The convention downstream (use-case output layer) is that every client-facing row leads with **pincode + city +
snapshot date** so a location filter is always possible. Adding a new market = a new sibling raw folder + a
`PINCODE_CITY` entry + a snapshot label; the pipeline is otherwise location-independent.

---

## 10. What the data is NOT (do not design around imaginary data)

This is the section to re-read before scoping any feature. All of these are **genuinely absent**, not "somewhere we
haven't looked":

| Not available | Why it matters | Status |
| --- | --- | --- |
| **Sales / units sold / velocity** | We see the shelf, never the till. No revenue, no throughput, no "best-seller by sales." | Not scrapeable from the app surface. |
| **Checkout / personalized / member price** | Prices are the public listing price. No cart-level, coupon-applied, or user-segment pricing. | Not captured. |
| **"Why a platform delisted / hid a product"** | Absence is observable; the *reason* (delisted vs out-of-stock vs scrape-miss) is not. | Ambiguous by nature — see completeness ask (#6). |
| **Time series** | No repricing-speed, promo-calendar, or new-SKU-over-time. | Single snapshot; ask #3. |
| **Listing / search rank** | Share-of-search / visibility use cases blocked. | Only page-order via `raw_ref`; ask #4. |
| **Ratings & reviews** | Present in raw, not extracted; ratings-tracking blocked. | Ask #4. |
| **Hard identifiers (barcode / FSSAI)** | Matching stays *judged*, not *provable*; no autonomous gold set. | Largely absent, esp. Blinkit; top ask (#1). |
| **Private-label / platform own-brands** | "Is the platform's own cheap brand eating my sales?" cannot be built. | Zero own-brands in the current scrape; ask #7. |

**Principle:** *blank beats wrong, and a field nobody depends on is never wrong — only unverified.* Do not invent a
proxy for any of the above and present it as the real thing.

---

## 11. Known data-reality gotchas (already discovered)

Real data bugs and thin spots already found and documented (`AKASH_DATA_ASKS.md`) — carry these forward:

1. **Instamart catalog cloned across subcategories (data bug, #1b).** On Instamart, the *same* category catalog file
   was written into **every** subcategory folder of that category, each just re-tagged with the folder's name (e.g.
   the identical 62-product chips catalog in all four chips subcats). The **true per-SKU subcategory is lost**
   (overwritten with the folder name) and cannot be recovered downstream. Stopgaps: `uc_common.load_all` de-dupes by
   `(app, source_id)`; `uc_guards.audit_duplicate_platform_catalog` detects it so it can't ship silently. **Blinkit
   and Zepto are clean.** The real fix is a re-delivery with correct per-SKU subcats.
2. **Thin overlap ceiling (#2).** ~85–90% of products appear on only **one** app, so they have nothing to match
   against. Blinkit is thick; Instamart and Zepto are comparatively thin. **The match count is capped by scrape
   depth, not by the engine.** Some subcats are single-platform-only in the current pull → 0 matches possible there.
3. **Mixed / coarse subcategory tags at source (#5).** Source shelves mix unrelated types (kombucha filed under
   cold-coffee; ORS + sports-drinks + flavoured-water lumped as "hydration"; many namkeen types compared to each
   other). Handled downstream by segment-family grouping + AI verify, but cleaner source tags would remove the need.
4. **Completeness is unknown (#6).** We can't distinguish a genuine platform gap ("brand X truly not on Blinkit")
   from an incomplete scrape, because there's no "full listing captured" signal. Ubiquitous national brands showing
   as "absent" are treated as *likely scrape-miss*, not truth.

---

## 12. Onboarding a new subcategory's DATA (the practical contract)

The minimum to make a new subcategory's data flow (from `NEW_CATEGORY_READINESS.md`, data steps only):

1. **Find where it lives on all three apps** and add a `CONFIG` entry in `subcategories.py` (the hard part — the
   taxonomies diverge; §2). Use `None` for any app that doesn't carry it; use a **list** if an app splits it across
   folders.
2. Ensure raw data actually exists at those paths in `garuda-data/` (delivered by the scrape/data team).
3. Run the three extractors → `<platform>_clean.json` per platform.
4. Run `normalizer.py` → `normalized.json`.
5. **Verify non-empty** and run `preflight.py` → must report **READY** (this is what defeats the silent-0 trap).
6. Run `audit_raw_to_clean.py` whenever new raw is added → proves the clean files faithfully represent the raw scrape
   (no product lost, no field mangled); `preflight.py` enforces this.

A new subcategory is **config + a run**, not new code — *provided* the raw data is present and the registry paths are
correct. If either is wrong, the failure mode is silent emptiness, which is why preflight and the non-empty check are
mandatory.

---

### Appendix — the files that define the data contract

| File | Role |
| --- | --- |
| `garuda/src/subcategories.py` | the registry: our subcat → per-platform raw folders/files; `PINCODE`, `PINCODE_CITY`, `SNAPSHOT`, `DATA_ROOT` |
| `garuda/src/blinkit_extractor.py` | Blinkit widget-JSON → clean rows |
| `garuda/src/instamart_extractor.py` | Instamart Gandalf-JSON → clean rows |
| `garuda/src/zepto_extractor.py` | Zepto RSC-HTML → clean rows (paise ÷100) |
| `garuda/src/normalizer.py` | 3 clean lists → `normalized.json` (the ID card) |
| `garuda-data/manifest.json` + `README.md` | raw coverage: pincode, date, per-platform file counts/sizes, formats |
| `garuda/AKASH_DATA_ASKS.md` | the ranked data gaps / asks (barcode, fuller scrapes, time series, rank, private-label) |
| `garuda/NEW_CATEGORY_READINESS.md` | the onboarding playbook + the silent-empty failure modes |
| `garuda-intel/products_global.json` | the ONLY legal global product count (post-dedup) |
```
