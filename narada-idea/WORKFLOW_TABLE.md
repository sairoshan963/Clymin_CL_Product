# 🧭 Narada Workflow — Complete Reference (Table View)

> Full detail of how Narada turns the same product across **Blinkit · Instamart · Zepto**
> into one verified "golden" product. Tables render natively in Cursor/VS Code preview
> (`Ctrl+Shift+V`) and on GitHub — no extension needed.

**Flow at a glance:**
`Extract → Normalize → Block → Match → Cluster → Guards → AI-Verify → Golden Title → Empty-box status → Use-cases`

---

## 📐 The flow (visual)

```
     Blinkit  ┐        ┌──────────────────────────────────────────────┐
   Instamart  ┼──────► │  Same product, listed & named 3 different ways│
     Zepto    ┘        └───────────────────────┬──────────────────────┘
                                                ▼
                    ┌───────────────────────────────────────────────┐
                    │ 1 EXTRACT   → clean list per platform          │
                    │              (name·brand·price·size·image)     │
                    └───────────────────────┬───────────────────────┘
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 2 NORMALIZE → brand·size·variant fingerprints  │
                    └───────────────────────┬───────────────────────┘
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 3 BLOCK     → bucket by size + pack (scale)    │
                    └───────────────────────┬───────────────────────┘
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 4 MATCH     → gates: brand·size·pack·flavour   │
                    │               then fuzzy name → confidence     │
                    └───────────────┬───────────────┬───────────────┘
                                    ▼               ▼
                          ❌ any gate fails    ✅ all gates pass
                             (NOT a match)     (conf 0.75 – 0.95)
                                                    ▼
                    ┌───────────────────────────────────────────────┐
                    │ 5 CLUSTER   → union-find → 1 master (CLY id)   │
                    └───────────────────────┬───────────────────────┘
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 6 GUARDS    → prices disagree ≥ 35% ? ─── yes ─┼──► 🔒 hold
                    └───────────────────────┬───────────────────────┘   (review)
                                            │ no
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 7 AI-VERIFY → truly the same product ? ─ unsure┼──► 🔒 needs_review
                    └───────────────────────┬───────────────────────┘   (hidden)
                                            │ certain
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ ✅ verified.csv   (SHOWN · 100% precision)     │
                    └───────────────────────┬───────────────────────┘
                                            ▼
                    ┌───────────────────────────────────────────────┐
                    │ 8 GOLDEN TITLE → "Coca-Cola Zero Sugar·750 ml" │
                    └───────────────────────┬───────────────────────┘
                                            ▼
             💰 price  ·  🏷️ discount  ·  📦 out-of-stock  ·  🔍 white-space  ·  📊 shelf

   🔁 self-learning loop wraps it all:  mistake → rule in veda → test → machine catches it next time
```

> The detailed tables below break down **every stage** of this flow.

---

## 🔵 STAGE 1 — EXTRACT (per platform, read-only)

Each platform stores data completely differently. One extractor per platform pulls a clean list.

| Platform | Raw format | Where price/fields live | Notes |
|----------|-----------|-------------------------|-------|
| Blinkit | widget JSON | `data.name.text`, `brand_name`, `normal_price`, `mrp`, `inventory` | brand IS present (early bug: we assumed it wasn't) |
| Instamart | Swiggy "Gandalf" deep JSON | `skuId`, `displayName`, `brandName`, `price.offerPrice.units`, `price.mrp.units`, `inventory.inStock` | SKUs deeply nested |
| Zepto | HTML with escaped Next.js RSC JSON | brace-match on `"baseProductId"`; prices in **paise (÷100)** | no BeautifulSoup — unescape + brace-match |

| Field extracted | Meaning |
|-----------------|---------|
| `source_id` | platform's internal product id (stable, used for dedup + re-mapping) |
| `name`, `brand`, `pack_text` | as listed |
| `price`, `mrp`, `in_stock` | selling price, MRP, availability |
| `image_url`, `raw_ref`, `pincode` | image ref, provenance, location |

> Guard: if a platform doesn't carry a subcategory → extractor writes an empty list and exits cleanly (pipeline then runs on the platforms that do).

---

## 🔵 STAGE 2 — NORMALIZE (make products comparable)

| Field | How it's normalized | Source of rules |
|-------|--------------------|-----------------|
| `norm_brand` | lowercase + collapse spaces → alias map → canonical | `narada-veda/data/brand-aliases.json` |
| — manufacturer labels | e.g. "Pepsi Imported" / "Perrier Imported" → blanked → brand inferred from the product NAME | veda (empty-string alias) |
| `qty_ml_or_g` | size parsed to a number in ml/g (1.5 L → 1500, 2.25 L → 2250) | unit table |
| `pack_count` | single vs multipack (x2, Pack of 10, etc.) | parser |
| variant flags | flavour + zero/diet/light tokens | `narada-veda/data/variant-config.json` |
| — zero-sugar | "no sugar" / "sugar free" / "zero" → one flag `zerosugar` | veda |
| — flavours (33) | lemon, mango, orange, cola-defaults, coffee (vanilla/chocolate/caramel/hazelnut/mocha), milk-type (almond/soy/oat/cashew)… | veda |
| — synonyms | lychee→litchi, soya→soy, choco→chocolate (so they don't wrongly split) | veda `flavour_synonyms` |
| `dedupe_key` | within-platform duplicate key | derived |

---

## 🔵 STAGE 3 — BLOCK (scale trick)

| Concept | Detail |
|---------|--------|
| Bucket key | `(qty_ml_or_g, pack_count)` |
| Rule | products are only ever compared **within the same bucket** |
| Why | turns an N×N comparison into tiny bucket-vs-bucket ones → count-independent, scales to millions |

---

## 🔍 STAGE 4 — MATCH (`same_product` decision)

Only compares products from **different platforms** in the same bucket. Attributes are **hard gates** (all must pass); the name only sets confidence.

| Order | Gate | If it fails |
|:-:|------|-------------|
| 1 | same `qty_ml_or_g` | ❌ not a match |
| 2 | same `pack_count` | ❌ not a match |
| 3 | same variant flags (flavour, zero/diet) | ❌ not a match |
| 4 | same `norm_brand` (if both present) | ❌ not a match |

Then the fuzzy name (Ratcliff–Obershelp / `difflib.SequenceMatcher`) sets confidence:

| Name similarity | Result |
|-----------------|--------|
| ≥ 0.80 | ✅ match · confidence **0.95** |
| ≥ 0.55 | ✅ match · confidence **0.85** |
| below | ✅ match · confidence **0.75** (same fingerprint, weak name) |
| brand missing → name ≥ 0.75 | ✅ match · confidence 0.80 |

---

## 🔗 STAGE 5 — CLUSTER (into one master)

| Concept | Detail |
|---------|--------|
| Method | Union-Find (disjoint-set) joins all matched pairs into one component |
| Master product | one record with `matches` (best per platform), `extras`, `confidence`, `review_status` |
| `extras` | same-platform collisions are **kept**, never dropped (conservation) |
| Stable id | `CLY#######` assigned once per `identity_key` (subcat\|brand\|qty\|pack\|variant) via `master_catalog.json`, reused forever |

---

## 🛡️ STAGE 6 — GUARDS (catch silent errors)

| Guard | Checks | Action |
|-------|--------|--------|
| Reconciler | every input item is accounted for in output | flags if anything **lost** or **invented** |
| Completeness | field fill-rate anomalies across platforms | flags extraction gaps (e.g. brand ~0% on one platform) |
| Price-fence | matched prices disagree by ratio **≥ 1.35 (35%)** | flag `human` → hold for review |

> Why 35%? Measured: real same-product price gaps top out at 33% → a fence at 35% catches errors (₹60 vs ₹27) with **0 false-flags**. 10% would wrongly hold 21% of good matches. (Not hardcoded blindly — data-validated; roadmap: derive per-category.)

---

## ✅ STAGE 7 — AI-VERIFY (the trust gate)

| Path | Condition | Destination |
|------|-----------|-------------|
| Certify | AI confirms truly same product | `verified.csv` (**shown**) |
| Hold | AI unsure, OR price-fence fired, OR not certified | `needs_review.csv` (**hidden**) |

| Principle | Detail |
|-----------|--------|
| Precision-first | uncertain → held; we never show a match we're not sure of |
| Verdict storage | certified ids in `_certified.json` (survives re-clustering via stable source-ids) |
| Examples caught | Soda ≠ Tonic · Coke Zero ≠ Cherry Zero · Monster regular ≠ Ultra · Real Fruit Power ≠ Activ · Aloe Vera coconut ≠ plain |

---

## 🏷️ STAGE 8 — GOLDEN TITLE + OUTPUT

| Step | Detail |
|------|--------|
| Build title | pick the **most descriptive** raw name (keeps "Zero Sugar", "Mocha") |
| Clean | strip clutter: "Pet Bottle", "Soft Drink", "(750 ml)", "\| marketing tail", empty "()" |
| Keep | the "Coca-Cola" hyphen; the container word "Can" (real SKU difference) |
| Stamp size | "· 750 ml" / "· 1.5 L" / "(Pack of N)" |
| Carry evidence | 3 platform prices + image links + product links per row |

---

## 🚫 EMPTY-BOX STATUS (no blank cells — every gap is labeled)

| Cell shows | Meaning | Insight |
|-----------|---------|---------|
| `₹38` | matched, in stock | a real price |
| `OOS (₹38)` | matched but out of stock | restock / lost-sales signal |
| `not carried` | platform stocks 0 in this subcategory | coverage fact |
| `not found · brand absent` | whole brand missing on that platform | distribution **white-space** |
| `not found · SKU gap` | brand sold there, not this size/variant | assortment gap |

---

## 📊 USE-CASES (what a buyer sees) — 7 per subcategory

| Use-case | Answers | Buyer |
|----------|---------|-------|
| UC1 Price comparison | cheapest platform + gap (₹ **and** %) | Pricing / Revenue |
| UC2 Discounting | discount % off MRP per platform | Trade-marketing |
| UC3 Availability | out-of-stock rate per platform | Supply chain |
| UC4 Assortment gaps | brand-absent / SKU-gap / not-carried | Sales / Distribution |
| UC5 Share of shelf | listings per brand per platform | Category / Brand |
| UC6 Value per 100 ml | unit-price leaders | Pricing |
| UC7 Price positioning | brand vs subcategory rivals (±%) | Brand |

> Rule (CI's first law): **every value carries its unit** (₹ / %) and small gaps never vanish — a ₹1 gap on a ₹18 item shows as "₹2 · 11%", never "0%".

---

## 🔁 SELF-LEARNING LOOP (the moat)

| Step | Action |
|:-:|--------|
| 1 | A mistake / new case appears (e.g. 7UP tagged "Pepsi Imported", glucon-d split in two) |
| 2 | Encode it as a rule in **narada-veda** (alias, variant, precedent) |
| 3 | Add an automated regression test |
| 4 | Next run auto-applies it |
| 5 | The machine catches it itself — forever |

> Backed by a **17-check lessons regression suite** — must be green before shipping. It even caught a mistake on its first run ("Perrier Imported" manufacturer label).

---

## 🧠 THE BRAIN (narada-veda) — what it stores

| File | Holds |
|------|-------|
| `data/brand-aliases.json` | label exceptions (e.g. "coke"→"coca-cola"), manufacturer-label blanks |
| `data/variant-config.json` | 33 flavours/types, zero-sugar tokens, synonyms, price-fence ratio |
| `data/brands.json` + `brand-registry.md` | every brand ever seen (215+), per-platform labels, first/last-seen — **cumulative** |
| `data/product-shapes.json` + `flavours-and-packs.md` | every size/pack/flavour + per-brand range |
| `data/competitor-sets.json` | who competes with whom (default = subcategory) |
| `categories/<cat>/_category.md` | the matching attributes for that category |
| `categories/<cat>/<subcat>.md` | per-subcategory brands + confirmed-DIFFERENT precedents + coverage |
| `precedents.md` · `GAPS.md` | confirmed hard cases (few-shot) · self-critique / known gaps |

> **Cumulative & never forgets:** new brand/flavour → added; known → kept; seen-before-but-absent-today → retained. Products get a permanent CLY id (assigned once, reused).

---

## ⏱️ ACCURACY LOOP (the steering wheel)

| Step | Detail |
|------|--------|
| Gold set | human-labeled SAME/DIFF pairs (the answer key) |
| Score | `score_all.py` → precision (on shown) + recall, per subcategory + overall |
| Acceptance bar | **precision ≥ 99%** (hard gate) · **recall ≥ 70%** |
| Steering | precision solved → don't over-build; recall is the lever → vision-AI on held pairs |

---

## 📌 THE FIVE HOMES

| Home | Role |
|------|------|
| 📥 narada-data | INPUT — raw scrapes (local only, read-only) |
| ⚙️ narada | ENGINE — pipeline code + technical record (decisions, constitution) |
| 🧠 narada-veda | KNOWLEDGE — the cumulative brain |
| 📤 narada-intel | OUTPUT — verified products + use-cases |
| 💡 narada-idea | STORY — diagrams, strategy, pitch (this repo) |

---

## 🧾 SCORECARD (measured today)

| Metric | Result | Bar |
|--------|--------|-----|
| Category coverage | cold-drinks-juices — **complete (14 subcategories)** | — |
| Certified matches shown | **216** | — |
| Precision (on shown) | **100%** ✅ | ≥ 99% |
| Recall | **84%** ✅ | ≥ 70% |
| Brands known (cumulative) | **215+** | — |
| Flavours / types in vocab | 33 | — |
| Automated self-checks | **17 / 17 green** | all pass |

---

> **One line:** many messy listings in → one verified golden product out.
> Rules for scale · AI for accuracy · never show a match we're not sure of — measured at 100% precision.
