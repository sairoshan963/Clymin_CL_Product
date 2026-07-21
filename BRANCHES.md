# Garuda · Branch Map

**Purpose:** know which branch holds what, and which one to work on, without reading git log.
Update this file whenever a branch is created or closed.

## Rules (Roshan's, standing)

1. **NEVER push to `main` / `master`.** Push named branches only, and confirm first.
2. **One task = one branch**, created off the current tip of its line.
3. **Branch names start with the date:** `YYYY-MM-DD-<task>` — so `git branch` sorts chronologically
   and the name alone tells you when the work happened.
4. **Commit CODE as you go; commit DATA artifacts LAST** (one end-of-branch data snapshot).
   Per-subcat pipeline files (`mapped.json`, `_cascade_*.json`, `_image_*.json`) are gitignored.
5. **Rival work never edits mapping-engine files** — see `garuda/ENGINE_OWNERSHIP.md`.

---

## The mapping-engine line (the trunk)

Each one is branched off the one above it, so the newest contains everything before it.

| Date | Branch | Tip | What it added |
|---|---|---|---|
| 2026-07-17 | `stable-baseline-2026-07-17` | `6d3f957` | ❄️ **FROZEN fallback.** Known-good prototype: 7 categories, 563 matched, oil-ghee + dairy onboarded, all guards green. **Never commit here.** |
| 2026-07-18 | `mapping-engine-dev` | `e856064` | The original working branch. Scale-architecture working notes (exploratory). |
| 2026-07-20 | `2026-07-20-vlm-cascade` | `8300bc3` | Stage 4 (2 AI judges) + stage 5 (3-check cascade) rebuilt · super-verify HTML page · `publish_gate.py` · flavour-in-tail fix + guard + regression test · noodles onboarded as a config-only new category. |
| 2026-07-21 | `2026-07-21-mapping-engine-normalisation-fields` | `25aafd8` | Brand hierarchy (`company` on 90% of listings via `garuda-veda/brand_registry.json`, 999 brands; `sub_brand` parked at 9%). **Stage 3.5 global dedup** (`dedup_products.py` → `products_global.json`) after finding every headline number was a per-shelf SUM: matched 802→769, products 8,901→7,699. Gate check F enforces a fresh dedup. |
| 2026-07-21 | **`2026-07-21-mapping-engine-data-sanity`** | `12f4cbe` | ⭐ **CURRENT ENGINE TIP — work here.** See below. |

### `2026-07-21-mapping-engine-data-sanity` (current)

**Why it exists:** the publish gate was GREEN on data that contained a wrong brand. Checks A–F all
verify the NUMBERS behave (converged · reconcile · feedback applied · dedup fresh); none of them ever
asked whether a FIELD IS CORRECT. **GREEN did not mean CLEAN.**

The bug that exposed it: Zepto's raw brand field says `Coca-cola US` (the COMPANY) where Blinkit says
`Sprite` (the BRAND) for the same bottle. One wrong field broke three layers at once — the mapper
couldn't match the pair (recall miss), the rival engine couldn't collapse the duplicate, and the rival
engine could emit Sprite as a rival **to itself** (a false rival). Matching and rivals both run on
`brand`, so a correct `company` does not rescue a wrong `brand`.

| Commit | What |
|---|---|
| `8e72dbb` | **Check G · data sanity** on the publish gate + brand-slot repair in the normalizer. G1a company-in-brand-slot (FAILS the gate) · G1b same brand two spellings (report) · G2 brand-not-in-name · G3 required fields → `garuda-intel/DATA_SANITY.csv`. Regression test `test_brand_slot.py`. |
| `6134c19` | **Web-verified brand corrections** (`garuda-veda/brand_corrections.json`) — 13 listings carrying a *different product's* brand, each with mandatory evidence + source URL. `brand_core` added as a diagnostic field. Regression test `test_brand_corrections.py`. |
| `12f4cbe` | **brand_core A/B — verdict OFF.** Measured: matched 771→769, held 31→35, zero recovered. The image bridge already covers the case. Switch + numbers kept so it isn't re-derived. |

**Measured effect:** 17 listings of 10,005 had a brand rewritten (0.17%) — matched 769→771,
products 7,699→7,697. Every rewrite carries provenance in the data (`brand_slot_repaired`,
`brand_corrected`, `prov_brand`). Gate GREEN with 3 regression suites.

---

## The rival line (separate on purpose)

| Date | Branch | Tip | What it added |
|---|---|---|---|
| 2026-07-21 | `2026-07-21-rival-mapping-testing` | `1a5ecf9` | **Rival mapping engine v1** — `rival/rival_map.py` (the engine + CSV) and `rival/rival_gate.py` (5 checks). Read-only on the mapping engine; never imports `mapper.py`. Branched off `…normalisation-fields`, so it does **not** yet contain the data-sanity fixes. |

**Locked rival rules (POC, strict first, loosen later):** different BRAND (siblings allowed, tagged
`same_company`) · TYPE / FLAVOUR / SUGAR must match · PACK exact · SIZE within ±10% of total qty ·
PRICE shown but never used to filter · no rivals → show empty, do NOT widen.

**Output:** one row per product-rival pair (never `rival1..rivalN` columns — the count varies by shelf
and wide data can't be sorted); zero-rival rows are KEPT. Soft-drinks: 349 products, 417 rows
(173 pairs + 244 zero-rival), gate GREEN.

**To give it the engine fixes** (when wanted — not automatic):
```bash
git rebase 2026-07-21-mapping-engine-data-sanity 2026-07-21-rival-mapping-testing
```

---

## Older / reference branches

| Branch | Tip | Note |
|---|---|---|
| `master` | `d5847b8` | ⛔ **Never push here.** Older state (oil-ghee + dairy onboarding, listing category-tagging). |
| `image-embedding-poc` | `c68d976` | Frozen CLIP image-embedding POC baseline (leftover recovery 564→878, +314 products). |
| `image-embedded-integrated` | `575ade7` | Image at stage 2/3: +19% matches; `single` must be EARNED. |
| `uc-db-migration` | `fa8a20d` | Master-DB cutover: the DB became the default UC source. |
| `usecase-correctness` | `37ed50f` | Honesty fix on the AI-verify overclaim. |
| `master-database` | `e908a68` | `MASTER_DB_SIMPLE.md` — plain-English table overview. |

---

## Where to start work

```
mapping-engine change  ->  branch off  2026-07-21-mapping-engine-data-sanity
rival change           ->  branch off  2026-07-21-rival-mapping-testing
something broke badly  ->  fall back to stable-baseline-2026-07-17
```

**Before showing anything to a stakeholder:** `python3 garuda/src/publish_gate.py` must exit 0,
and for rival output `GARUDA_SUBCAT=<sub> python3 garuda/src/rival/rival_gate.py` must exit 0.

## Current verified state (2026-07-21, both gates GREEN)

```
8,775 distinct listings  ->  7,697 distinct products
   matched 771 · single 6,895 · held 31
   (per-shelf sums 804 / 8,064 exist in mapped.json — do NOT quote them)
soft-drinks rivals: 349 products · 173 pairs · 244 with no rival
```
