# Batch Rollout Plan — complete FMCG raw → rival shelves

**STATUS (2026-07-24): WAITING for Roshan's "start" signal.** He's switching Claude accounts + going on a
break. On "start", execute the SMALL batch (10 subcats) autonomously, one-by-one, publishing each on completion.
This file exists so a FRESH session (new account) can resume exactly here — the plan lived only in chat otherwise.

## Strategy
- **Goal:** onboard the COMPLETE FMCG raw catalog (not just the already-mapped 47 subcats) to the rival engine.
- **Scope:** FMCG **packaged food/bev only**. Fresh produce/meat = OUT (no brands). Personal/home care = DEFER
  (FMCG but a later phase). Non-FMCG (electronics/pharma/stationery) = OUT.
- **3 size-batches:** SMALL 15% / MEDIUM 35% / LARGE 50%, **small-first**, verify + sign-off between batches.
- **Small batch = a REPRESENTATIVE SLICE** (easy+medium+hard mixed) of NEW/unmapped subcats — so we see the full
  difficulty range early. Already-mapped subcats are low-risk filler, mixed into medium/large later.

## Pipeline per subcat (CONFIRMED by code)
The rival engine reads only the mapping engine's `normalized.json` (mapping **stage 1+2**), NOT the full mapper —
`stage1_extract.py` line ~62 + comment "products_global.json deliberately NOT used". Rival does its OWN grouping/map.
- **Mapping stage 2 (`normalizer.py`) is UPDATED + committed** (verified 2026-07-24): `canonical_brand`, brand
  hierarchy (company), config-driven FMCG quantity model + unknown-unit alarm, net_weight fallback. New subcats
  inherit ALL of it automatically.

## The recipe (per subcat, ONE-BY-ONE)
1. **SETUP** — add the subcat to `garuda/src/subcategories.py` CONFIG (raw dirs + output path + category).
   REQUIRED, or the extractor yields **0 products silently** (see NEW_CATEGORY_READINESS #2).
2. **MAP-1** — run `blinkit_/instamart_/zepto_extractor.py` → `*_clean.csv`. **VERIFY non-empty.**
3. **MAP-2** — run `normalizer.py` → `normalized.json`. **VERIFY non-empty.**
4. **RIVAL** — add a `rival_config.json` entry (defaults ok), run rival **stage 1–6**. **VERIFY gate GREEN + non-empty.**
5. **▶ UPDATE IMMEDIATELY** — rebuild `INDEX.html` (`build_index.py`) + DASHBOARD. Each finished shelf goes **live
   NOW** — no batching, no waiting for all 10.
6. **AUTO-NOTE** — new edge cases / dials / blockers → `MAPPING_ENGINE_BACKLOG.md` (no asking).
7. → next subcat.

## Guard rails
- **SILENT-EMPTY trap** (NEW_CATEGORY_READINESS #1): trust **COUNTS, not exit 0**. Every stage verified non-empty.
- New-brand enrichment may be blank (canonical/company) — OK (**blank beats wrong**).
- **Pilot-first:** run KETCHUP end-to-end FIRST to establish the recipe + surface per-category setup. If setup is
  heavy, **STOP and summarize** rather than faking 10.
- Editing `subcategories.py` touches a mapping-engine config (additive, necessary for new categories) — flagged
  to Roshan, proceed unless he objects.

## The 10 (SMALL batch) — easy → hard, all NEW/unmapped
| # | subcat | raw category | difficulty | what it tests |
|---|--------|--------------|-----------|---------------|
| 1 | tomato-ketchup | sauces-spreads | EASY | plumbing + baseline (pilot) |
| 2 | jam-spreads | sauces-spreads | EASY | clean/simple |
| 3 | dates | dry-fruits-cereals | EASY | few brands, weight |
| 4 | atta | atta-rice-dal | EASY | kg, wholemeal/multigrain |
| 5 | peanut-butter | sauces-spreads | MEDIUM | **protein% → name-facet framework** |
| 6 | corn-flakes | dry-fruits-cereals | MEDIUM | brands + flavour |
| 7 | rice | atta-rice-dal | MEDIUM | basmati grade + many brands |
| 8 | muesli-granola | dry-fruits-cereals | MEDIUM | fruit/nut facets |
| 9 | ice-cream tubs | ice-creams-more | HARD | flavour-heavy + ml/L units |
| 10 | ice-cream cones | ice-creams-more | HARD | **count-based multipacks (count vs weight)** |

Order: ketchup pilot first → fill easy → medium → ice-creams last.

## Deliverable on return
A 10-row summary: ✅ GREEN shelf / ⚠ needs-setup (what) / 🔎 surfaced edge-case (what) + any new dials encoded.

## Key files
- `garuda/src/subcategories.py` — registry (ADD entries here) · `garuda/src/run_category_mapping.sh` — mapping runner
- `garuda/NEW_CATEGORY_READINESS.md` — onboarding playbook + the silent-empty traps
- `garuda/src/{blinkit,instamart,zepto}_extractor.py` (stage 1) · `garuda/src/normalizer.py` (stage 2, updated)
- `garuda/src/rival/` (rival 1–6, `build_index.py`, `detect_name_facets.py`) · `garuda-rival-veda/rival_config.json`

## What's already DONE this session (don't redo)
- Name-facet framework (cocoa% on chocolate) — WIRED, gate-aware, tested, committed (`32e82f9`).
- INDEX.html hub (`build_index.py`) fronting all 9 shelves — built, committed.
- `detect_name_facets.py` auto-detector — built, committed.
