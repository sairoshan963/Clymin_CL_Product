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

## The recipe (per subcat, ONE-BY-ONE) — CORRECTED from the ketchup pilot 2026-07-24
Use `PY=$([ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)`. All stages take `GARUDA_SUBCAT=<sub>`.
1. **SETUP** — add the subcat to `garuda/src/subcategories.py` CONFIG (a category path-helper `_xx` + a CONFIG row
   mapping the Blinkit dir / Instamart dir / Zepto file). REQUIRED, or the extractor yields **0 products silently**.
2. **MAP-1** — `blinkit_extractor.py`, `instamart_extractor.py`, `zepto_extractor.py` → `*_clean.csv`. VERIFY non-empty.
3. **MAP-2** — `normalizer.py` → `normalized.json`. VERIFY non-empty. (Stage 2 is updated — canonical/company/qty all apply.)
4. **RIVAL** (exact sub-sequence):
   a. `stage1_extract.py` → rival_clean.csv
   b. `stage2_enrich.py` (pass 1) → writes UNLABELLED names to `_stage2_unlabelled.txt`
   c. **AGENT labels** type+flavour: point it at `_stage2_unlabelled.txt` (it reads the file directly) → writes
      cache `garuda-rival-veda/product_types_<sub>.json`. ⚠️ **filename STRIPS hyphens** (tomato-ketchup →
      `product_types_tomatoketchup.json`, else "0 from cache"). Give a controlled type vocab; **expect heavy
      over-scope** — platforms lump categories (jam-spreads was only 52/171 jam; 45 were mayonnaise) — the
      type-gate separates them, so label honestly.
   d. `stage2_enrich.py` (pass 2) → applies labels; must print "ready for Stage 3" (type ≥95%)
   e. `stage3_group.py` (assigns cly_riv_id) → `stage3_5_bandsetter.py` (derives bands)
   f. ⚠️ **`pack_resolver.py`** → `pack_units.json` — run **AFTER `stage3_group`** (it keys by cly_riv_id) and
      **BEFORE `stage4_map`**. If MISSING *or* MIS-ORDERED (run before stage3_group → stale IDs), EVERY product is
      `_resolved=False` → all `missing-data` → **0 rivals, yet the gate is still GREEN** (the silent-empty trap —
      the #1 gotcha; hit BOTH ways in the pilot).
   g. **FORM**: if form gates this shelf, resolve it first (`forms_<sub>.json` vocab + embeddings + `rival_form.py`
      CLIP + `form_brain.py` vision — HEAVY). If form is NOT a competitive tier (sauces/staples), set
      `form_matters:false` in `rival_config.json` (provisional → confirm w/ Yash) and skip it.
   h. `stage4_map.py` → `stage5_gate.py` (GREEN) → `stage5_review.py` → `make_filter_page.py` (the two HTMLs)
5. **VERIFY — trust COUNTS, not GREEN**: require **`matched > 0`** (or a genuine reason for all-uncontested). An
   all-`missing-data` shelf PASSES the gate but is EMPTY — this is the #1 guard the pilot proved necessary.
6. **▶ PUBLISH IMMEDIATELY** — `build_index.py` (hub) + dashboard. Shelf live NOW, no batching.
7. **AUTO-NOTE** edge cases/decisions → `MAPPING_ENGINE_BACKLOG.md` · update `BATCH_PROGRESS.md` · **commit** · → next subcat.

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
