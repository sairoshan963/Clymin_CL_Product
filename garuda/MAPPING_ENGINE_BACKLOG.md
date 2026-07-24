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
| M6 | **Form detector substring-matches (no word boundary)** | Ice-cream TUBS tagged `form=can` — the detector matched "can" *inside* "Cotton **Can**dy", "Ameri**can** Nuts", "Pe**can**" (Roshan caught it in the filter dropdown 2026-07-24). Harmless while form is off, but pollutes the dropdown and would MIS-GATE if form were on. | The engine form detector matches the raw substring `can`, not `\bcan\b`. | Word-boundary match in the normalizer's form detector (`\b…\b`), + a controlled per-shelf form vocab. | **TRACKED** |

## B. SCRAPE / DATA — for Akash (raw capture)

| # | Issue | Symptom | Fix (scrape) | Status |
|---|-------|---------|--------------|--------|
| D1 | **Pack data empty** | Multipacks with no `pack_text` / pack structure → per-unit undecidable → mid-size/price-hidden packs become false "only you" (Maggi Chicken 304g, ₹143 "single" 7UP can). ~126 SKUs measured with empty pack_text. | Capture per-unit size + pack count consistently (esp. Instamart `quantityDescription` coming back blank; Blinkit has no net-weight at all). | **TRACKED** (hand Akash the SKU list) |
| D2 | **Off-shelf items in a shelf** | Amulya Dairy Whitener + Yakult in *milk*; Dalda Vanaspati in *ghee*; curry-mix + rice-cakes in *noodles*; namkeen (450g chana) inflating *chips*. | Shelf-membership: don't file whiteners/probiotics/vanaspati/rice-cakes under the wrong shelf. | **TRACKED** |
| D3 | **Wrong `pack_count` scrape flags** | Single-unit hero shots tagged pack-of-2/3 (systematic on cooking-oil: all 28 were singles). Rival vision-pass corrects many, but it's a scrape defect. | Fix the pack_count extraction. | **TRACKED** |
| D4 | **Scraper name aliases / typos** | Client-facing names carry Kannada aliases ("Hasuvina Tuppa", "Tuppa") + repeated tokens; brand typos ("Nestl munch"). | Clean display names; fix brand typos at extract. | **TRACKED** |

**Evidence pinned (2026-07-24, from Kinder-Joy probe).** Across all 9 shelves only **10 products** land in
missing-data. **Zero** are name-parse failures — the resolver already reads parenthetical counts
(`name_count("…(Pack of 3)…")=3`) and vision resolves size (Kinder Joy Super Mario/Blue → 20g×3, published).
The 10 held rows split as: **1** truly size-less (Kinder Joy Pink "(Pack of 3)" — count present, **no size in
name/qty**, so per-unit is uninventable → correct hold); **9** noodles with a known TOTAL size but
**`name_count=None` AND `pack_text=''`** (Maggi 560/840/900/600g, Ching's Hakka 560g, MTR Seviyan 850g,
Nongshim 600g, Samyang 650g, Yu 600g). The count is absent from **every** source → `single_max=500` guard
holds them. **This is D1 (empty pack structure), failing SAFE — not a parse bug.**

- **Rival-side refinement (TRACKED, not urgent — held rows are safe, never shown wrong):** `single_max=500`
  for noodles can't tell a *hidden multipack* (Maggi 840g = ~12×70g, correctly held) from a *genuine bulk
  single* (MTR Seviyan Vermicelli 850g, Yu Whole Wheat 600g — likely real 1-unit bulk bags, over-held).
  Root fix is D1 (capture pack_text → Maggi resolves to 12×70, vermicelli to 1×850). Interim option if it
  ever matters: per-TYPE `single_max` (instant-noodle 500 · vermicelli/bulk-noodle ~1000) or a `bulk` form.

## C. DECISION — for Yash / Roshan (segmentation, not bugs)

| # | Issue | Symptom | Decision needed | Status |
|---|-------|---------|-----------------|--------|
| C1 | **`form_matters` on commodity shelves** | Form-as-packaging makes flagship SKUs falsely "only you" (Amul ghee/milk peerless only because no rival in that exact pack). | Keep form strict (current, accepted) vs demote form to a soft facet for ghee/oil/milk. | **DECISION** |
| C2 | **Tea form/format vocab** | `box`/`pouch`/`tin` gates PACKAGING, not FORMAT → loose tea shown rivalling tea-BAGS + instant premix. | Add a loose-vs-bags-vs-dust FORMAT axis (IMP-12). | **DECISION** |
| C3 | **`price_ratio` tiers per shelf** | Mass↔premium leak (Amul Cow ₹78 ↔ Akshayakalpa Organic ₹135; Red Label ↔ Twinings). | Tune the tier cutoff per shelf / add a premium-tier facet. | **DECISION** |
| C4 | **Segment facets missing** | Zero-sugar prebiotic matched to full-sugar soda; olive grade (virgin vs pomace); cocoa % (70 vs 99). | Add functional/sugar/grade facets (IMP-4/5/6). | **DECISION** |
| C5 | **Same-company portfolio pairs** | Tiger↔Good Day, 5 Star↔Fuse, ~18% of tea rivals are intra-portfolio. | Are portfolio-mates rivals? (engine already tags `same_company` → filterable). | **DECISION** |

**C4 evidence pinned (2026-07-24, cocoa%).** Roshan/Yash caught **Amul 99% Cacao ⇄ Galaxy 70% Cocoa** as a
wrong rival. Measured: cocoa% is **not a captured field** (only in the name; 9/333 chocolate products state it),
and **3 matched pairs cross a big cocoa gap** — 99⇄70, 64⇄90, 70⇄90. Fix = a new **`cocoa_band` FACET** on the
chocolate shelf (Kind-3, config-declared, no engine `if`): parse `N% cocoa/cacao` from the name → gate on band,
**only when BOTH products state it** (blank never over-separates the 324 unlabelled → no new false only-you).
Proposed bands (confirm with Yash): `<55 / 55–75 / 75–90 / 90+`. Batches with sugar-tier (drinks) + olive-grade
(oil) as one facet-cutoff decision.

**Status: WIRED 2026-07-24.** Built a general **name-facet framework** (config-declared, not a cocoa hack):
`rival_paths.name_facets/facet_band/extract_facets` + a gate in `stage4_map._slot_size` + the mirror gate in
`stage5_gate` (G2 & G7) so the independent re-derivation stays consistent. `cocoa_band` declared on chocolate in
`rival_config.json`. Verified: 3 wrong pairs separated (99⇄70, 64⇄90, 70⇄90), **8 other shelves byte-identical**
(rival-relationship hash unchanged), all 9 **GREEN**, regression `test_name_facets.py` added (8+1 pass). Blank-safe:
fires only when BOTH state a % → the ~324 unlabelled bars untouched. **Bands remain PROVISIONAL — Yash confirms the
cutoffs.** A **detector** (`detect_name_facets.py`) now auto-flags the next such attribute (SPF/ABV/fat%) so it
surfaces itself. Next shelf's attribute = one config line, no code.

---

## Rival-side items already DONE (recorded so we know what the rival layer owns vs the engine)
- **Self-rivals** → `canonical_brand` map + name-recovery (26→1). *(root of M1)*
- **Multipack size-hidden** → per-shelf `single_max` guard (Maggi 840g family packs quarantined).
- **Multipack missing-data bucket** → unscorable packs shown, never claimed "only you".
- **Symmetric size band · honest "only you" gate · form-brain · data-derived bands** → see `RIVAL_PIPELINE.md` L1–L11.

**Sequencing (agreed 2026-07-24):** finish the rival phase (rival is the QA lens) → then ONE mapping-engine
pass to resolve M1–M5 (+ hand Akash D1–D4, and Yash C1–C5), each gold-set-validated. Do NOT patch the
mapping engine piecemeal now.

---

## Batch-rollout pilot findings (tomato-ketchup, 2026-07-24)
- **P1 · Silent-empty trap CONFIRMED (process guard).** With `pack_units.json` missing, every product was
  `_resolved=False` → bucket `missing-data` → **0 rivals, yet `stage5_gate` returned GREEN.** GREEN ≠ non-empty.
  Guard now in the recipe: **verify `matched > 0`, never trust the gate alone.** (Matches NEW_CATEGORY_READINESS #1.)
- **D5 · Platform taxonomy over-scope (SCRAPE/mapping).** The `tomato-ketchup` folder pulls **46 ketchup + 31
  non-ketchup** (Zepto lumps all "ketchup-sauces"; Blinkit's folder carries chilli sauces). The rival type-gate
  separates them, but the shelf isn't pure. Root: per-platform subcategory granularity differs (OBS-008). Options:
  tighter subcat scoping at extract, or accept + rely on the type-gate.
- **C6 · `form_matters` per shelf — now AI+web CONFIRMED for the batch-10 (2026-07-24).** Built
  `detect_form_relevance.py` (name-signal PROPOSER: format-word coverage/diversity, word-boundary + brand
  stoplist) → an **AI+web agent CONFIRMED** `form_matters=false` on all 10 (high/very-high conf; ketchup
  web-verified: the pouch is a labeled "Refill Pack" of the same formula → same product). Real distinctions
  (PB powder, date powder) already carried by TYPE, so form is redundant. **Method to KEEP:** detector proposes →
  AI+web confirms → Yash owns the final policy. (Phase-1 note: `noodles` cup-vs-packet and `chocolates` DO have
  real form axes — detector under/over-reads them; the AI pass is the arbiter, not the name signal.)
- **C6-RESULT · form audit COMPLETE (2026-07-24, evidence-backed).** Ran form-vision (CLIP + Claude-vision) +
  a within-size ₹/100g test on the debatable shelves. **KETCHUP: form MATTERS** (same size → 3-7× price across
  pouch/glass/squeeze; the 3.5× tier can't catch glass-vs-pouch) → `form_matters=true`, 98 forms vision-resolved,
  0 cross-form rivals, products 77→83 (form split wrongly-merged Heinz/Maggi glass-vs-squeeze). **jam / corn-flakes /
  dates / muesli: form does NOT matter** (within-size ≤1.4× or single-form) → `form_matters=false`, now EVIDENCE-backed
  not a guess. **atta/rice/peanut-butter: one form; ice-cream: split-isolated → false.** Net: of the batch-10, only
  ketchup needed form. Lesson: don't blanket-skip form — test within-size price spread per shelf (the `detect_form_relevance`
  proposer under-reads it; the price test + vision is the arbiter).
- **M7 · form vocab missing `jar` + `carton/tetra` (rival-veda + engine).** The ketchup form-vision agents flagged
  wide-mouth glass JARS (chilli-oil, pasta sauce) and a TETRA carton (Dabur puree) with no matching form → mapped to
  glass_bottle / left unsure. Only affects the non-ketchup TYPES that over-scoped in; add `jar` + `carton` forms.
- **C8 · rice TYPE gate is the real guard (VERIFY → now CONFIRMED LIVE).** On `rice`, raw vs boiled/parboiled vs
  steamed vs puffed (murmura) vs idli-rava vs broken are different purchases sharing ONE pack form → form can't
  separate them; the TYPE gate must. **Stage-6 confirmed it's LEAKING**: raw↔steam (24 Mantra raw ↔ Whole Farm
  Steam), broken-basmati (Mogra) ↔ whole basmati. Type/processing labels need raw≠boiled≠steamed≠broken.

## Stage-6 AI audit findings — batch-10 (2026-07-24). 20 HIGH · 29 MED · 16 LOW. Triaged:
**REAL rival-engine bugs (verify → fix in rival):**
- **R1 · False "only you" from under-grouped DUPLICATES — FIXED 2026-07-24.** The AI called it "asymmetric",
  but VERIFY showed is_rival is **symmetric (0 asymmetric edges across 4288)** — so it's NOT a gate bug. Root: a
  product split into near-duplicates (same canonical_brand+type+flavour+~size) where one copy matched and the twin
  narrowly missed → the twin falsely claims "only you". **Measured 60 across the batch-10.** Fix: stage-4 R1 guard
  demotes such a product to a `duplicate` held bucket ("single must be earned") → **60→0, all GREEN**, regression
  `test_no_false_only_you.py`. The deeper dedup (merge the twins) stays upstream (M1 brand-norm / M2 grouping).
- **R2 · Multipack per-unit price — FALSE ALARM (verified, no fix).** The AI's "8–10× inflated ratio, multipack
  total not per-unit normalized" did NOT hold up: all "Pack of 2/3" products ARE correctly resolved (`unit_count=2/3`,
  `unit_price=total÷count`); the 13 flagged were COMBOS (ketchup+samosa, cereal+chips — `unit_count=1` is correct)
  and cross-tier-by-design pairs. Zero true multipacks missed. (Verify-before-fix earned its keep.)
**FACET gaps — BUILT PROVISIONAL 2026-07-24 (name-facet framework extended to CATEGORICAL keyword→class):**
- **C9 · sugar/diet (ice-cream) — BUILT.** `sugar_class` facet {diet: no-added-sugar/sugar-free/keto/go-zero/dietz/
  low-cal...} → diet (7 tubs, 6 cones) no longer rivals full-sugar; 0 cross-segment matches, GREEN. **Keyword list +
  "is diet a separate segment?" → CONFIRM with Yash.**
- **C10 · functional tier — BUILT.** `protein_class` on muesli (high_protein 30 vs regular 95; matched 79→66) and
  `grain_class` on atta (ancient/khapli 12 vs regular 85). 0 cross-segment matches, GREEN. **CONFIRM cutoffs/keywords
  with Yash.** Framework now does categorical facets (not just numeric cocoa%-style) — reusable for any claim-segment.
**UPSTREAM mapping (backlog):**
- **M8 · type mislabel from name (ice-cream cones).** "Frozen Dessert" dropped from a scraped name → relabeled
  `ice_cream` → matched to dairy (different segment). Root: type inferred from name; needs a brand×line registry.
- (M1 recurs: `amul`/`amul gold` brand-norm split → duplicate/self-rival on ice-cream.)
**LIKELY FALSE ALARM (verify, don't fix blindly — "AI can false-alarm"):**
- Generic "cross-tier ratio exceeds the price cap" — cross-tier is BY DEFINITION beyond the cap (that's why it's
  cross-tier, not matched). Mostly expected; the exception is where the ratio is inflated by R2 (multipack per-unit).
- (D5 over-scope leaks recur: ketchup vinegar/pizza-sauce, corn-flakes biscuit+combos, dates laddu — type-gate mostly holds.)
- **C7 · Price-tier width per shelf (DECISION).** Default 3.5× let Del Monte ₹239/1190g rival Kissan ₹116/1100g
  (~2× price). Fine under 3.5×, but is premium-vs-mass ketchup a real rivalry? Tune tier per shelf (same as C3).
- **Recipe cost note:** form-gating shelves need the HEAVY vision step (forms vocab + embeddings + CLIP + vision).
  Non-form shelves (sauces, staples) skip it. Ice-cream (form = format) WILL need it.
