# GARUDA — Q-Commerce Competitive Intelligence Mapping Engine

> **Start here.** Garuda watches Blinkit, Zepto & Instamart, matches the same
> product across them, and turns the mess into competitive-intelligence insights
> (pricing, availability, etc.) for FMCG brands. Named after the sage who roams
> all worlds gathering information. (Sibling of the `brahma` framework.)

---

## What it is (in one line)
A **HYBRID engine**: rule-based Python = the fast/cheap SCALE layer (does the mass),
+ an AI layer = the ACCURACY layer (verifies matches, recovers missed ones, so
only AI-certified matches are shown). Rules give scale; AI gives accuracy.

## Read these first (the self-contained record)
1. **`CONSTITUTION.md`** — the 38 governing principles (accuracy-first, closed-system,
   no-hardcodes, hybrid, double-verify, staged plan, project-is-source-of-truth…).
2. **`knowledge/decisions.md`** — append-only decision log with rationale (D-001 … ).
3. **`knowledge/meta-patterns.md`** — accumulated lessons (OBS = observations, MAP = fixes).
4. **`AGENTS.md`** — the pipeline + how the agents fit together.
5. **`knowledge/conventions.md`** — the data contract (schemas, output formats).
6. **`knowledge/platforms/*.md`** — per-platform extraction patterns (reused across categories).

## Repo map
```
  garuda/
   ├─ README.md            ← this file (entry point)
   ├─ CONSTITUTION.md      ← governing principles
   ├─ AGENTS.md            ← pipeline + agents overview
   ├─ knowledge/           ← decisions, meta-patterns, conventions, index, platforms/
   ├─ agents/              ← one definition per pipeline stage (+ ai-matcher, verifiers)
   ├─ src/                 ← the Python code (the pipeline)
   └─ tests/               ← regression_test.py, accuracy_check.py, ground_truth_*.json
  ../garuda-intel/         ← generated results (verified.csv, needs_review.csv, benchmarks)
```

## Pipeline (how to run)
Each stage is one script in `src/`. The target subcategory is set by an env var:
```
  GARUDA_SUBCAT=soft-drinks python3 src/blinkit_extractor.py     # extract (per platform)
  ... instamart_extractor, zepto_extractor, normalizer, mapper   # → clean → normalize → map
  ... reconciler, ai_verify, ai_recover                          # guards + AI certify + recover
  ... usecase_pricebench                                          # insight (reads verified.csv)
  python3 tests/regression_test.py                                # 15 checks (must pass)
  GARUDA_SUBCAT=soft-drinks python3 tests/accuracy_check.py       # precision + recall
```
Subcategory → platform folders are configured in `src/subcategories.py` (add new subcategories there).

## Current status
- **Stage 1** (small data · prove accuracy · time no object). Bangalore, pincode 560001.
- **2 subcategories done:** soft-drinks, energy-drinks (all 3 platforms).
- **Measured:** 100% precision + 100% recall on 14 labeled soft-drink pairs; regression 15/15.
- Data collection is a separate team's job (Akash); Garuda builds ON TOP of the data.

## People
- **Roshan** — owner/builder. **Yash** — reports to (gives inputs, verifies outputs).
- **Akash** — data team (provides the scraped platform data).

## The 4 homes
- **`../garuda-data/`** — INPUT: raw scraped data (LOCAL-ONLY, ~4GB, gitignored; from Akash)
- **`garuda/`** (this) — ENGINE: code + agents (git)
- **`../garuda-veda/`** — KNOWLEDGE: the brain — brands, flavours, precedents (git)
- **`../garuda-intel/`** — OUTPUT: verified matches + benchmarks (results gitignored)

## Notes
- `../garuda-data/` (raw, ~4GB) and `../garuda-intel/` results are large/generated →
  **git-ignored** (don't commit). For a new laptop: copy garuda-data over / pull from Akash's cloud.
- The PROJECT is the source of truth (GitHub-ready, laptop-proof). Everything important
  lives here in-repo, not in any machine-local memory.
