# Mapping-Engine Backlog — issues surfaced by the RIVAL engine (its QA / consumer)

**Why this file exists.** The rival engine is the first real CONSUMER of the mapping engine's output, and
consuming it surfaced bugs the mapping engine's own publish-gate can never see about itself (the producer
checks its own arithmetic; the answer is always "green"). This is CLAUDE.md's principle in action:
*"A consumer finds what the producer cannot see — you only discover whether data is CORRECT when
something DEPENDS on it."*

**How to use.** While we're in the rival phase we do NOT fix these in the mapping engine (it's the
protected foundation; a rushed change there regresses the matcher). We TRACK them here and resolve them
**in one dedicated mapping-engine pass**, each validated against the **gold-set** (so we never over-merge
or mislabel). Rival-side band-aids are noted where they buy time, but the ROOT fix is upstream.

Legend: **status** = `TRACKED` (not started) · `PART` (partial / rival-side done, root pending) · `DECISION` (needs Yash/Roshan call).

---

## A. MAPPING ENGINE — normalization & grouping (`normalizer.py`, stage-3 mapper)

| # | Issue | Symptom (from rival QA) | Root | Fix (mapping-engine) | Status |
|---|-------|-------------------------|------|----------------------|--------|
| M1 | **Brand normalization splits one brand into many strings** | Self-rivals: a product rivals itself (KitKat↔KitKat, Maggi↔Maggi, Red Label↔Red Label). 44 companies / 178 strings for ~117 real brands. | `norm_brand()` lowercases + exact-alias only, passes the RAW brand through (no canonicalization). `kitkat`/`kit-kat`/`nestle kitkat`/`nestle` = 4 strings, 1 brand. | **`canonical_brand` field ADDED at stage 2 (additive, `norm_brand` untouched)** via AI-clustered `garuda-veda/brand_canonical.json`. Rival adopts it (self-rivals 26→1). **PENDING: mapper GROUPS by `canonical_brand`** (needs gold-set). | **PART** |
| M2 | **Cross-platform under-grouping** | Same product on 2+ apps shown as TWO products, each "only you" (Red Label Natural Care ×2, Taj Mahal ×2; Nissin Veggi↔Veggie Manchow). | Mapper groups by the split `norm_brand`, and doesn't catch spelling/abbreviation variants. | Mapper group by `canonical_brand` (M1) **+ fuzzy/spelling dedup** for `Otoki↔Ottogi`, `Tbh↔To Be Honest`. | **TRACKED** |
| M3 | **Type mislabels** | `Standardized` milk labelled `full_cream_milk`; wellness/ayurvedic teas mis-typed; `black_tea` too coarse (Darjeeling lumped with CTC/dust). | Type labeller granularity. | Tighten the type vocabulary + labeller per category. | **TRACKED** |
| M4 | **`other` catch-all too broad** | kimchi cross-matched to tom-yum / mi-goreng / udon (noodles); chicken-vs-veg crisps; biscuit vs tapioca. | Products that don't fit a type fall into one `other` bucket and then "match". | Drop `type=other` from the rival pool OR give it finer types. | **TRACKED** |
| M5 | **Blank form leaks into "only you"** | Amul Pure Ghee "(Tuppa)" published as uncontested (blank form isolated it). | A blank-form SKU should be HELD, not published as "only you". | Gate/normalizer: blank form ⇒ HELD, never a clean single. *(Rival gate G7 partly guards this — verify it fires.)* | **TRACKED** |

## B. SCRAPE / DATA — for Akash (raw capture)

| # | Issue | Symptom | Fix (scrape) | Status |
|---|-------|---------|--------------|--------|
| D1 | **Pack data empty** | Multipacks with no `pack_text` / pack structure → per-unit undecidable → mid-size/price-hidden packs become false "only you" (Maggi Chicken 304g, ₹143 "single" 7UP can). ~126 SKUs measured with empty pack_text. | Capture per-unit size + pack count consistently (esp. Instamart `quantityDescription` coming back blank; Blinkit has no net-weight at all). | **TRACKED** (hand Akash the SKU list) |
| D2 | **Off-shelf items in a shelf** | Amulya Dairy Whitener + Yakult in *milk*; Dalda Vanaspati in *ghee*; curry-mix + rice-cakes in *noodles*; namkeen (450g chana) inflating *chips*. | Shelf-membership: don't file whiteners/probiotics/vanaspati/rice-cakes under the wrong shelf. | **TRACKED** |
| D3 | **Wrong `pack_count` scrape flags** | Single-unit hero shots tagged pack-of-2/3 (systematic on cooking-oil: all 28 were singles). Rival vision-pass corrects many, but it's a scrape defect. | Fix the pack_count extraction. | **TRACKED** |
| D4 | **Scraper name aliases / typos** | Client-facing names carry Kannada aliases ("Hasuvina Tuppa", "Tuppa") + repeated tokens; brand typos ("Nestl munch"). | Clean display names; fix brand typos at extract. | **TRACKED** |

## C. DECISION — for Yash / Roshan (segmentation, not bugs)

| # | Issue | Symptom | Decision needed | Status |
|---|-------|---------|-----------------|--------|
| C1 | **`form_matters` on commodity shelves** | Form-as-packaging makes flagship SKUs falsely "only you" (Amul ghee/milk peerless only because no rival in that exact pack). | Keep form strict (current, accepted) vs demote form to a soft facet for ghee/oil/milk. | **DECISION** |
| C2 | **Tea form/format vocab** | `box`/`pouch`/`tin` gates PACKAGING, not FORMAT → loose tea shown rivalling tea-BAGS + instant premix. | Add a loose-vs-bags-vs-dust FORMAT axis (IMP-12). | **DECISION** |
| C3 | **`price_ratio` tiers per shelf** | Mass↔premium leak (Amul Cow ₹78 ↔ Akshayakalpa Organic ₹135; Red Label ↔ Twinings). | Tune the tier cutoff per shelf / add a premium-tier facet. | **DECISION** |
| C4 | **Segment facets missing** | Zero-sugar prebiotic matched to full-sugar soda; olive grade (virgin vs pomace); cocoa % (70 vs 99). | Add functional/sugar/grade facets (IMP-4/5/6). | **DECISION** |
| C5 | **Same-company portfolio pairs** | Tiger↔Good Day, 5 Star↔Fuse, ~18% of tea rivals are intra-portfolio. | Are portfolio-mates rivals? (engine already tags `same_company` → filterable). | **DECISION** |

---

## Rival-side items already DONE (recorded so we know what the rival layer owns vs the engine)
- **Self-rivals** → `canonical_brand` map + name-recovery (26→1). *(root of M1)*
- **Multipack size-hidden** → per-shelf `single_max` guard (Maggi 840g family packs quarantined).
- **Multipack missing-data bucket** → unscorable packs shown, never claimed "only you".
- **Symmetric size band · honest "only you" gate · form-brain · data-derived bands** → see `RIVAL_PIPELINE.md` L1–L11.

**Sequencing (agreed 2026-07-24):** finish the rival phase (rival is the QA lens) → then ONE mapping-engine
pass to resolve M1–M5 (+ hand Akash D1–D4, and Yash C1–C5), each gold-set-validated. Do NOT patch the
mapping engine piecemeal now.
