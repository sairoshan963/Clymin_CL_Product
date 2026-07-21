# Garuda · Agent Rules (READ BEFORE EDITING ANYTHING)

This repo contains **TWO SEPARATE ENGINES**. Before you touch a file, decide which one it belongs to.
Full file-by-file map: **`garuda/ENGINE_OWNERSHIP.md`** — read it if you are unsure.

```
1. MAPPING ENGINE   → is this listing the SAME product across apps?   (built, working, PROTECTED)
2. RIVAL MAPPING    → which OTHER products compete with this one?     (in development)
```

## 🛑 Hard rule

**While doing RIVAL work, do NOT edit mapping-engine files.**
Rival code lives ONLY in `garuda/src/rival/`; rival output ONLY in `garuda-intel/<cat>/<sub>/rivals/`.

- Rival **reads** engine outputs (read-only). It never writes them.
- **Never `import mapper`** — it executes on import and would rewrite outputs.
- If you need engine logic, COPY the small helper into `rival/` with a header:
  `# COPIED FROM <file>:<fn> on <date> — resync if the original changes`

## 🔢 The counting rule (this bug has recurred — do not repeat it)

**Never quote a number computed by summing per-subcategory files.**
The apps list the same product on 2+ shelves, so per-shelf sums double-count
(measured: 802 → **769** matched, 8,901 → **7,699** products).

The ONLY legal sources of a headline number:
- `garuda-intel/products_global.json` (written by stage 3.5 `dedup_products.py`)
- `python3 garuda/src/publish_gate.py`

## 🚦 Nothing goes to a stakeholder (Yash / CEO) unless the gate is GREEN

```bash
python3 garuda/src/publish_gate.py     # exit 0 = safe to show, exit 1 = do NOT show
```
It checks: converged · no stale held · feedback applied · counts reconcile · dedup fresh · regression tests.

## ▶️ Pipeline order (never run rivals before this completes)

```
stage 1 extract → 2 normalize+embed → 3 mapper → 3.5 dedup → 4 judges → 5 cascade
→ publish_gate GREEN → THEN rival mapping
```

## ✅ Working principles (learned the hard way, all cost real time)

- **Measure, never assume.** No number you have not computed. Verify before claiming "done".
- **Blank beats wrong.** An unknown value stays empty; never guess to fill a field.
- **Fix the root, not the symptom.** If a problem returns every run, the cause is upstream.
- **Small first.** One subcategory → verify with Roshan → then scale. Never all 47 blind.
- **Surface + suggest.** New edge case → tell Roshan with a recommendation; don't silently patch.
- **Encode every fix** as rule + automated guard + regression test, so it cannot recur.
- **Platform data for anything the app shows** (name/price/size/pack/stock); web only for
  company/sub-brand, which the platform cannot supply.
- **A CONSUMER finds what the producer cannot see.** The mapping engine can only check *itself*
  ("do my counts reconcile? did I converge?") and the answer is always yes. The rival engine asks
  the question the matcher cannot ask itself: *does this answer make sense in the real world?*
  Sprite competing with Sprite is obviously absurd to a human and completely invisible to a gate
  checking arithmetic. **You only discover whether data is CORRECT when something DEPENDS on it** —
  a field nobody uses is never wrong, only unverified. Building rivals surfaced the brand-slot bug,
  13 scraper brand errors, and a stage-3 recall-miss detector. Expect every new use case to do the
  same: that is the system working, not breaking. So when a consumer trips, fix the ROOT upstream
  (engine branch) and never patch around it in the consumer.
- **GREEN ≠ CLEAN.** A gate that checks numbers proves consistency, not correctness. Audit the
  FIELD before building on it (`data_sanity.py`, check G).
