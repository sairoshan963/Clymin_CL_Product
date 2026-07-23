# Garuda · File Ownership Map — Mapping Engine vs Rival Mapping

**Purpose:** before any agent (or person) edits a file, they can see WHICH ENGINE owns it.
The two engines answer different questions and must not be mixed.

```
MAPPING ENGINE  →  "is this listing the SAME product across apps?"     STATUS: built, working, PROTECTED
RIVAL MAPPING   →  "which OTHER products compete with this one?"       STATUS: in development
```

---

## 🅰️ MAPPING ENGINE — `garuda/src/*.py` (do NOT edit during rival work)

| Stage | Files | Job |
|---|---|---|
| 1 · extract+clean | `blinkit_extractor.py` `instamart_extractor.py` `zepto_extractor.py` | raw app data → `<platform>_clean.json/.csv` |
| 2 · normalize | `normalizer.py` `normalize_part2.py` | clean → `normalized.json/.csv` (brand, size, pack, flavour, sugar, **company**, **sub_brand**) |
| 2 · embed | `embed_listings.py` | CLIP image vectors → `_embeddings.npz` |
| 3 · match | `mapper.py` | candidate-gen + union-find → `mapped.json/.csv` (products per subcategory) |
| 3 · config/knowledge | `subcategories.py` (shelf→raw paths) · `veda.py` (`garuda-veda/`: rules, vocab, **brand_registry.json**) | shared knowledge — ONE copy, shared with rival |
| **3.5 · dedup** | **`dedup_products.py`** | union-find ACROSS subcategories → **`garuda-intel/products_global.json`** — the ONLY legal count source |
| 4 · judges | `judge_prep.py` `judge_apply.py` `judge_*_split.py` `stage4_*.workflow.js` | 2 AI judges (neutral + adversarial), both must agree |
| 5 · held gate | `cascade_prep.py` `cascade_apply.py` `stage5_cascade.workflow.js` | 3 checks (agent + web + vision), 2-of-3 decides |
| gates/guards | **`publish_gate.py`** `completeness_guard.py` `healthcheck.py` `preflight.py` | GREEN/RED before anything is shown |
| reporting | `make_super_verify.py` `make_*.py` `counts_*.py` | review pages + count exports |
| use-cases | `uc*.py` | the decision layer built ON matching (separate concern) |
| tests | `garuda/tests/*.py` (e.g. `test_flavour_tail.py`) | regression suite run by the gate |

**Engine outputs (rival may READ, never write):**
```
garuda-intel/products_global.json               ← deduped catalog (7,699 products) — READ THIS
garuda-intel/<cat>/<sub>/mapped.json            ← per-shelf products (per-shelf sums — do NOT count)
garuda-intel/<cat>/<sub>/normalized.json/.csv   ← listing attributes
garuda-veda/brand_registry.json                 ← brand → company / sub-brands
```

---

## 🅱️ RIVAL MAPPING — `garuda/src/rival/**` (all new work goes here)

| Piece | File | Job |
|---|---|---|
| docs | `rival/README.md` | scope + settled definitions |
| enrich+band | `rival/stage2_enrich.py` · `stage3_5_bandsetter.py` | TYPE/flavour/form + data-derived SIZE-BAND + price tier (per shelf) |
| rivals | `rival/stage4_map.py` | same segment + different brand, pooled across apps (SYMMETRIC size band) |
| gate | `rival/stage5_gate.py` | freshness + sanity + re-derived 'only you' before rival output is shown |
| review | `rival/stage5_review.py` · `stage6_review.py` | white review HTML + independent correctness audit |
| (retired) | `rival/_deprecated/` | old monoliths `rival_map.py`/`rival_gate.py`/`make_rival_review.py` — DO NOT RUN |

**Rival outputs (rival owns these, engine never touches):**
```
garuda-intel/<cat>/<sub>/rivals/*.json
```

---

## 🔒 Rules that keep them apart

1. **Rival never edits engine files.** Not `mapper.py`, `normalizer.py`, `judge_*`, `cascade_*`, `publish_gate.py`.
2. **Rival never imports `mapper.py`** — it executes on import and would rewrite outputs. Read the JSON instead.
3. **Need engine logic?** COPY the small helper into `rival/` with
   `# COPIED FROM <file>:<fn> on <date> — resync if the original changes`.
4. **Shared on purpose:** `garuda-veda/` (brand registry, vocab) — ONE copy, never duplicated.
5. **Counts come only from** `products_global.json` or `publish_gate.py`. Per-shelf sums double-count.
6. **Staleness:** every rival output stamps the `products_global.json` fingerprint it was built from;
   `rival_gate` refuses to publish if the catalog has changed since. (New engine data ⇒ rebuild rivals.)

## ▶️ Order of operations

```
new data → stages 1-5 → stage 3.5 dedup → publish_gate GREEN → THEN rival mapping → rival_gate GREEN
```
Running rivals before the gate is green = rivals built on unverified products.

## 📊 Current verified state (2026-07-21, gate GREEN)

```
10,005 listings scraped  →  7,699 distinct products
   matched 769 · single 6,899 · held 31
   company on 89% of products · sub_brand parked at 9%
   (per-shelf sums 802 / 8,901 exist in mapped.json — do NOT quote them)
```
