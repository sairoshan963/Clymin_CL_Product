# Current State & Roadmap

**Audience:** the incoming technical owner (CTO).
**Purpose:** where the platform is today, what is built and verified, what is tracked and open, and the path
forward. Companion to [`README.md`](README.md) (the idea + the two-engine model). **This document names work and
roles, not people.**

> Sourced from the live repo state (measured, not assumed): `garuda/BATCH_PROGRESS.md`,
> `garuda/BATCH_ROLLOUT_PLAN.md`, `garuda/MAPPING_ENGINE_BACKLOG.md`, `garuda/ENGINE_OWNERSHIP.md`,
> `garuda/NEW_CATEGORY_READINESS.md`, `REVIEW_AND_ROADMAP.md`, and the on-disk shelf/HTML inventory.

---

## 1. Snapshot — where we are today

| Layer | State | Verified how |
| --- | --- | --- |
| **Mapping engine** (identity: same product across apps?) | Built, working, **PROTECTED**. Phase-1 category verified to high precision. Publish gate GREEN. | Publish gate + `products_global.json` (the only legal count source). |
| **Rival engine** (competition: which products substitute?) | Pipeline **locked**. **19 subcategory shelves live** — 9 phase-1 + a 10-shelf new-category batch. Every shelf gate-green, QA-audited, and published to the hub. | 19 shelves each carry the two published HTMLs (filter page + review); hub `garuda-rival-intel/INDEX.html` fronts them. |
| **Knowledge / veda layers** | Config-driven and cumulative; new subcategories inherit every prior improvement automatically. | Stage-2 normalizer + rival-veda are updated + committed; new shelves onboarded with config only. |
| **Client dashboard product** | Design system + example dashboards exist; the client showcase is the **active next phase** (not yet built out). | KT dashboard workspace. |

**Development posture (from `REVIEW_AND_ROADMAP.md`):** this is an accuracy-first **prototype/demo**, deliberately
narrow and deep. The honest framing to carry forward: matching *accuracy* is the biggest asset to keep proving
(not to assume solved), and the spine (time-series storage, automatic adjudication at scale, a real DB) is the
future rewrite — see the roadmap in §6 and the climb-to-A+ in `REVIEW_AND_ROADMAP.md`.

---

## 2. Mapping engine — built + verified

Turns messy per-platform listings into clean master products:
`extract → normalize + embed → map → dedup → AI judges (double-verify) → cascade → reconcile`, with a **publish
gate** that must be GREEN before anything is shown.

**Verified state (gate GREEN, last full reconciliation):**

| Metric | Value |
| --- | --- |
| Listings scraped | 10,005 |
| Distinct products (after cross-shelf dedup) | 7,699 |
| Matched (same product across apps) | 769 |
| Single (uncontested) | 6,899 |
| Held (awaiting resolution) | 31 |
| Company populated | ~89% of products |
| Sub-brand populated | ~9% (parked) |

> **The counting rule (a bug that has recurred — do not repeat it).** The apps list the same product on 2+
> shelves, so **per-subcategory sums double-count** (measured: 802 → 769 matched, 8,901 → 7,699 products). The
> ONLY legal source of a headline number is `garuda-intel/products_global.json` or `python3
> garuda/src/publish_gate.py`. Never quote a number summed from per-shelf files.

**What is protected here:** the ID-card normalizer (brand/size/pack/flavour/company with provenance +
confidence) and the stable `CLY` product IDs (the correct join key for time-series CI). The AI double-verify
(neutral + adversarial judges, both must agree) gates every trusted match. These are the assets to keep.

---

## 3. Rival engine — built + verified

Determines, per product, which OTHER products a shopper would genuinely buy instead — across need, type, flavour,
size band, price tier, pack occasion, and form. It is also the **QA layer of the mapping engine**: being the
first real consumer of mapped data, it surfaces mapping bugs the mapping engine's own gate can never see about
itself (a producer only checks its own arithmetic; a consumer asks "does this make sense in the real world?").

**Pipeline (locked):** `1 extract → 2 enrich (type/flavour/form) → 3 group → 3.5 band-setter → pack-resolver →
4 map → 5 gate → 5 review → 6 QA audit`. Everything is **config-driven per subcategory** — a new shelf is config,
not code.

### 3a. The 19 live shelves

**9 phase-1 shelves** (one per category, proving the engine): `tea` · `soft-drinks` · `chocolates` ·
`chips-wafers` · `cookies` · `milk` · `ghee` · `cooking-oil` · `noodles`.

**10 new-category batch** (a representative easy→hard slice of previously-unmapped subcategories), all GREEN,
all with rival matches > 0:

| Subcat | Raw category | On shelf | With rivals | Note |
| --- | --- | --- | --- | --- |
| tomato-ketchup | sauces-spreads | 83 | 46 | **form_matters = TRUE** (evidence-backed: within-size 3–7× ₹/100g across glass/pouch/squeeze → form is a real tier). Only shelf of the 10 that needed form. |
| jam-spreads | sauces-spreads | 169 | 71 | Heavy platform over-scope (only 52/171 jam; 45 mayo + others) — the type gate separates them. |
| dates | dry-fruits-cereals | 123 | 94 | Platform lumps dates + seeds; type gate separates. |
| atta | atta-rice-dal | 97 | 83 | whole-wheat / multigrain / high-protein / low-GI flavours. |
| peanut-butter | sauces-spreads | 86 | 61 | creamy / crunchy / chocolate / unsweetened; PB-powder is its own type. |
| corn-flakes | dry-fruits-cereals | 87 | 51 | corn_flakes vs flakes_other. |
| rice | atta-rice-dal | 198 | 165 | basmati vs non-basmati vs brown; processing-type granularity flagged (see backlog). |
| muesli-granola | dry-fruits-cereals | 125 | 79 | muesli / granola / oats; fruit-nut / chocolate. |
| ice-cream tubs | ice-creams | 102 | 72 | ice_cream vs frozen_dessert; form pre-isolated by the tubs split. |
| ice-cream cones | ice-creams | 166 | 132 | form = cone constant; flavour-driven; count-based multipacks. |

> Per-shelf counts above are **rival-engine per-shelf figures** (products on shelf · products with a rival) and
> must **not** be summed into a headline (double-count rule, §2). They are shown per-shelf only.

### 3b. QA + correctness work done on the batch (the differentiators)

- **Form-relevance detection (evidence-backed).** A name-signal proposer (`detect_form_relevance.py`) flags
  whether packaging *form* is a competitive tier; an AI+web pass confirms. Result: of the batch-10, only
  ketchup's form matters (proven by a within-size ₹/100g spread + CLIP/vision form resolution); the other 9 are
  `form_matters = false`, now evidence-backed rather than guessed. **Lesson encoded:** don't blanket-skip form —
  test the within-size price spread per shelf; the price test + vision is the arbiter, not the name signal alone.
- **False-"only-you" duplicate guard (R1).** A product split into near-duplicates (same brand+type+flavour+~size)
  where one copy matched and its twin narrowly missed was falsely claiming "only you". Measured 60 across the
  batch; a stage-4 guard demotes such twins to a `duplicate` held bucket ("single must be earned") → **60 → 0**,
  all GREEN, with a regression test (`test_no_false_only_you.py`). The deeper twin-merge stays upstream (mapping).
- **Name-facet framework (config-declared segment attributes).** A general facet engine — not a per-category hack
  — that gates on a segment attribute **only when BOTH products state it** (blank never over-separates):
  - numeric bands (e.g. `cocoa_band` on chocolate — separated 3 wrong cross-cocoa pairs, 8 other shelves
    byte-identical);
  - categorical keyword→class (e.g. `sugar_class` diet-vs-full-sugar on ice-cream; `protein_class` on muesli;
    `grain_class`/ancient-grain on atta).
  An auto-detector (`detect_name_facets.py`) flags the next such attribute (SPF/ABV/fat%) so it surfaces itself.
  **Bands/keywords remain provisional — cutoffs are a business decision (see backlog group C).**
- **Stage-6 QA audit** (think-like-a-skeptic correctness pass) run on all 10; findings triaged into real bugs
  (fixed + encoded), false alarms (verified, not "fixed" blindly), and upstream mapping items (tracked, §5A).

---

## 4. The knowledge (veda) layers — why the system compounds

Two config-driven knowledge layers make the engines improve over time (day-1 rough → day-100 sharp) instead of
being re-tuned each run:

| Layer | Owns | Examples |
| --- | --- | --- |
| `garuda-veda/` (mapping) | Identity knowledge | brand registry / canonical-brand map, vocab, rules, size standards, family maps. |
| `garuda-rival-veda/` (rival) | Competition knowledge | per-shelf `rival_config.json` (type vocab, size/price bands, `form_matters`, name-facet declarations), type/flavour label caches, form vocabularies. |

**Consequences the CTO should rely on:**
- **A new subcategory is config + a run, not code.** The engine code carries no category names; per-shelf
  tunables live in config, so a new shelf inherits every prior improvement automatically.
- **Every fix is encoded three ways** — a rule + an automated guard + a regression test — so it cannot recur.
- **Rules for scale, AI for accuracy.** Deterministic rules do ~90% at scale; AI (judges, vision, labelling)
  catches the residual. Never rely on rules alone for final accuracy.

---

## 5. Tracked backlog (grouped by owner-type)

**Operating rule:** while in the rival phase we do **not** fix mapping-engine items piecemeal (it's the protected
foundation; a rushed change there regresses the matcher). They are **tracked here** and resolved in **one
dedicated, gold-set-validated pass** (§6). Rival-side band-aids that buy time are noted; the ROOT fix is upstream.

Legend: `TRACKED` (not started) · `PART` (rival-side done, root pending) · `DECISION` (needs a business call) ·
`DONE` (resolved + encoded).

### 5A. Mapping-engine fixes — owner: the **mapping / platform engineering** function

| # | Issue | Symptom (surfaced by rival QA) | Status |
| --- | --- | --- | --- |
| M1 | Brand normalization splits one brand into many strings | Self-rivals (a product rivals itself); ~178 strings for ~117 real brands. `canonical_brand` field **added at stage 2** (additive) and adopted by rival (self-rivals 26→1). **Pending:** the mapper must GROUP by `canonical_brand`. | **PART** |
| M2 | Cross-platform under-grouping | Same product on 2+ apps shown as two products, each "only you"; spelling/abbreviation variants missed (Otoki↔Ottogi). | TRACKED |
| M3 | Type mislabels / coarse types | Standardized milk labelled full-cream; `black_tea` too coarse (Darjeeling lumped with CTC). **Includes rice processing granularity** (raw ≠ boiled ≠ steamed ≠ broken — confirmed leaking). | TRACKED |
| M4 | `other` catch-all too broad | Products that fit no type fall into one bucket and then "match" (kimchi ↔ noodles). Drop `type=other` from the rival pool or give finer types. | TRACKED |
| M5 | Blank form leaks into "only you" | A blank-form SKU published as uncontested instead of held. Rival gate partly guards; confirm it fires. | TRACKED |
| M6 | Form detector substring-matches (no word boundary) | `form=can` matched inside "Cotton **Can**dy" / "Pe**can**". Harmless while form is off; would mis-gate if on. Needs `\bcan\b`. | TRACKED |
| M7 | Form vocab missing `jar` + `carton/tetra` | Wide-mouth jars and tetra cartons had no matching form (surfaced on the ketchup over-scoped types). | TRACKED |
| M8 | Type mislabel from a scraped name | "Frozen Dessert" dropped from a name → relabeled `ice_cream` → matched to dairy. Needs a brand×line registry, not name inference. | TRACKED |

### 5B. Scrape / data asks — owner: the **scrape / data-capture** function

| # | Ask | Symptom | Status |
| --- | --- | --- | --- |
| D1 | Capture per-unit size + pack count consistently | Empty pack structure → per-unit price undecidable → mid-size / price-hidden packs become false "only you". Held rows currently fail **safe** (shown, never claimed "only you"), but coverage is lost. | TRACKED |
| D2 | Shelf-membership hygiene | Off-shelf items filed under the wrong shelf (dairy whitener in *milk*, vanaspati in *ghee*, namkeen inflating *chips*). | TRACKED |
| D3 | Fix `pack_count` extraction | Single-unit hero shots tagged pack-of-2/3 (systematic on one oil shelf: all 28 were singles). Rival vision corrects many; it is a scrape defect. | TRACKED |
| D4 | Clean display names / brand typos | Client-facing names carry regional aliases + repeated tokens; brand typos ("Nestl munch"). | TRACKED |
| D5 | Platform taxonomy over-scope | A subcategory folder pulls off-type products (a ketchup folder pulled 46 ketchup + 31 non-ketchup). The rival **type gate separates them**, but the shelf isn't pure — root is per-platform subcategory granularity. | TRACKED (type gate holds) |

### 5C. Business / segmentation decisions — owner: the **business / product** owner

These are **judgment calls about substitutability**, not bugs. They are catalogued, never guessed (blank beats
wrong). The engine already surfaces the data and, where built, gates behind config that awaits sign-off.

| # | Decision | The question | Status |
| --- | --- | --- | --- |
| C1 / C6 | `form_matters` policy per shelf | Keep form strict, or demote it to a soft facet on commodity shelves (ghee/oil/milk)? A detector + AI/web pass proposes; the business owner sets final policy. | DECISION (method built) |
| C2 | Format vocab (tea and similar) | Add a loose-vs-bags-vs-dust FORMAT axis so loose tea doesn't rival tea-bags / instant premix. | DECISION |
| C3 / C7 | Price-tier width per shelf | Is premium-vs-mass within a shelf a real rivalry? The default 3.5× tier lets some premium↔mass pairs match. Tune the cutoff per shelf. | DECISION |
| C4 / C9 / C10 | Segment facets + their cutoffs | Sugar/diet, functional/protein tier, olive grade, cocoa% — the **name-facet framework is BUILT and wired** for these (provisional bands/keywords). Confirm the cutoffs and whether each is a genuine separate segment. | DECISION (facets built, provisional) |
| C5 | Same-company portfolio pairs | Are portfolio-mates (Tiger↔Good Day) rivals? The engine already tags `same_company` → filterable either way. | DECISION |

> Ownership convention (from the working notes): **M# = mapping engine · D# = scrape/data · C# = business.**
> Items are auto-noted to `garuda/MAPPING_ENGINE_BACKLOG.md` as the rival phase surfaces them — the backlog is a
> *tracker*, not a to-fix-now list.

---

## 6. Sequencing — the path forward

The order is deliberate and load-bearing: **use the rival engine as the QA lens across the whole catalog first,
because that is what surfaces the real correctness bugs; only then fix the protected mapping engine once, safely.**

```
   ┌─────────────────────────────────────────────────────────────────────────────┐
   │ PHASE 1  ·  FINISH RIVAL ONBOARDING  (rival = the QA lens)          ◀ NOW    │
   │   Onboard remaining FMCG packaged food/bev subcategories to rival shelves.   │
   │   Each new shelf surfaces upstream mapping/scrape/segmentation issues →      │
   │   auto-noted to the backlog (§5). Do NOT patch the mapping engine piecemeal. │
   └─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
   ┌─────────────────────────────────────────────────────────────────────────────┐
   │ PHASE 2  ·  ONE DEDICATED MAPPING-ENGINE FIX PASS                            │
   │   Resolve M1–M8 in a single pass, EACH change gold-set-validated (never      │
   │   over-merge or mislabel). Hand D1–D5 to the scrape/data function; take the  │
   │   C1–C10 segmentation calls with the business owner. Batch-fix, gold-set     │
   │   validated — not piecemeal.                                                 │
   └─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
   ┌─────────────────────────────────────────────────────────────────────────────┐
   │ PHASE 3  ·  SCALE COVERAGE IN SIZE-BATCHES                                   │
   │   SMALL (done, 10) → MEDIUM (~35%) → LARGE (~50%), small-first, verify +     │
   │   sign-off between batches. One error × many categories = disaster, so prove │
   │   small before scaling. Scope = FMCG packaged food/bev; personal/home care   │
   │   deferred; fresh produce / non-FMCG out.                                    │
   └─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
   ┌─────────────────────────────────────────────────────────────────────────────┐
   │ PHASE 4  ·  THE CLIENT DASHBOARD PRODUCT                                     │
   │   A brand logs in and sees ITS view + alerts (price benchmark, presence,     │
   │   availability, whitespace, rival landscape), every number drilling to the   │
   │   exact SKU × platform × city. Built ON the now-verified mapping + rival     │
   │   outputs. (The deeper spine rewrite — time-series history, live automatic   │
   │   adjudication, a real DB at millions of SKUs — is the A-/A journey in        │
   │   REVIEW_AND_ROADMAP.md, sequenced additive-alongside → compare → switch.)   │
   └─────────────────────────────────────────────────────────────────────────────┘
```

**Why this order.** The mapping engine's own gate can only prove *consistency* (its arithmetic reconciles), never
*correctness*. Correctness is only discovered when a consumer depends on the data — which is exactly what the
rival engine is. So we finish consuming (Phase 1) to surface the true defect list, then fix the foundation once
and safely (Phase 2), then scale (Phase 3), then build the client surface on top (Phase 4).

---

## 7. New-category onboarding recipe (high level)

The full step-by-step lives in `garuda/BATCH_ROLLOUT_PLAN.md` and `garuda/NEW_CATEGORY_READINESS.md`. The shape:

```
   1. REGISTER   Add the subcategory to garuda/src/subcategories.py (Blinkit/Instamart/Zepto folder mapping).
                 REQUIRED — without it the extractor yields 0 products SILENTLY.
   2. MAP 1–2    Run the per-platform extractors (stage 1) → normalizer (stage 2 = normalized.json).
                 Stage 2 is already updated (canonical_brand, company, config-driven quantity model) — inherited free.
                 VERIFY each output non-empty.
   3. RIVAL 1–6  extract → enrich (type/flavour; AI labels the type vocab; expect heavy over-scope) →
                 group → band-setter → pack-resolver (MUST run AFTER group, BEFORE map) →
                 [form cascade only if the shelf's form matters] → map → gate → review → QA audit.
   4. VERIFY     Trust COUNTS, not the gate: require rival matches > 0 (or a genuine all-uncontested reason).
                 A gate can be GREEN on an EMPTY shelf — this is the #1 guard.
   5. PUBLISH    build_index.py (hub) + dashboard. Shelf live immediately, no batching.
                 Auto-note any surfaced edge case to the backlog; update BATCH_PROGRESS.md; commit; next subcat.
```

**The rival engine reads only mapping stages 1–2 (`normalized.json`), never the full mapper** — it does its own
grouping. This is what keeps the read-only boundary clean (rival never triggers a mapper re-run on import).

---

## 8. Honest risks & gotchas (read before onboarding anything)

- **The silent-empty trap (the #1 gotcha).** A stage can exit 0 / the gate can return GREEN while the shelf is
  **empty**. Concretely: if `pack_resolver.py` is missing *or* mis-ordered (run before `stage3_group` → stale
  IDs), every product is unresolved → all land in `missing-data` → **0 rivals, yet GREEN**. Also hits a fresh
  category whose registry/config entry is missing → **0 products, silently**. **Guard:** trust COUNTS, never
  exit-0 or GREEN alone. Verify `matched > 0` and every stage non-empty.
- **Platform taxonomy divergence (D5).** The three apps file the same product under different subcategory folders
  at different granularity, so a shelf folder pulls off-type products (a ketchup folder pulled ~40% non-ketchup).
  The rival **type gate separates them downstream**, so label the type honestly and expect over-scope — but the
  shelf's raw membership isn't pure, and the root fix is per-platform subcategory scoping at extract.
- **Over-scope is handled by the type gate — rely on it, label honestly.** Because platforms lump categories,
  every new shelf arrives with unrelated types mixed in (jam-spreads was only 52/171 actually jam). Do **not**
  try to pre-clean by hand; label the type vocab honestly and let the type gate do the separation. The failure
  mode is the opposite — a too-broad `type=other` bucket that then "matches" across unrelated products (M4).
- **GREEN ≠ CLEAN.** The gate proves numeric consistency, not real-world correctness. Audit the *field* before
  building on it; the rival engine and the stage-6 QA pass exist precisely to ask "does this make sense?" — one
  wrong upstream field silently collapses several downstream layers.
- **AI flags are hypotheses, not verdicts.** The QA pass can false-alarm (two recent "bugs" were false alarms a
  blind fix would have broken). Verify before you fix; then encode the fix as rule + guard + test.
- **The counting rule (recurring).** Never quote a number summed from per-shelf files — per-shelf sums
  double-count. Headline numbers come only from `products_global.json` or `publish_gate.py` (§2).
- **Foundation-level caveats to carry forward (from `REVIEW_AND_ROADMAP.md`).** Accuracy is measured on a
  phase-1 slice, not yet against a fully independent yardstick at scale; there is no time-series history yet
  (outputs currently overwrite); the double-verify judge step is not yet a live automatic adjudicator at
  millions of SKUs. These are the known items on the A-/A journey — additive-alongside, compare, then switch;
  never remove a working path until its replacement beats it on the gold set.

---

*Companion docs:* [`README.md`](README.md) (idea + two-engine model) · `garuda/MAPPING_ENGINE_BACKLOG.md`
(the live tracker behind §5) · `garuda/BATCH_ROLLOUT_PLAN.md` + `garuda/NEW_CATEGORY_READINESS.md` (the full
onboarding recipe) · `garuda/ENGINE_OWNERSHIP.md` (file-by-file ownership) · `REVIEW_AND_ROADMAP.md` (the
grade, the kill-list, and the climb to A+).
