# Garuda · Rival Mapping Pipeline — LOCKED (2026-07-22)

The rival engine answers ONE question: **which OTHER products compete with this one?**
It is independent of the mapping engine (reads its OUTPUTS, never its code; writes only under
`garuda-rival-intel/` and `garuda-rival-veda/`). Every subcategory is onboarded the SAME way.

## The 5 stages (each a script, run in order)

| Stage | Script | Does | Output |
|---|---|---|---|
| 1 · extract+clean | `stage1_extract.py` | read the engine's stage-2 `normalized.json`, keep the fields rival needs, fix image URLs, one row per LISTING | `rival_clean.csv` |
| 2 · enrich | `stage2_enrich.py` (+ `rival_form.py`, `stage2_vision.py`) | fill the 3 decision fields: **type** (AI label, cached), **flavour** (AI re-verify), **form** (cascade: text → CLIP → Claude vision → blank) | `rival_enriched.csv` |
| 3 · group | `stage3_group.py` | group same-product listings across apps into DISTINCT PRODUCTS, mint stable `CLY-RIV-000000` ids, tag platforms + per-app prices | `rival_products.csv` |
| 4 · map | `stage4_map.py` | for each product, find rivals (the locked rules); split output | `rivals_matched.csv` + `rivals_uncontested.csv` + `rivals.json` |
| 5 · gate+review | `stage5_gate.py` · `stage5_review.py` | independent re-verify (6 checks) + the white review HTML | gate GREEN/RED · `RIVAL_REVIEW.html` |

## The LOCKED rules (a rival must be…)

- **DIFFERENT brand** — same-company siblings ALLOWED for POC, tagged `same_company`
- **SAME type** and **SAME flavour** (the segment)
- **SAME sugar TIER** — `zero/diet/light` = one "no_sugar" tier, `regular` separate
  (settled by 6 web checks · `garuda-rival-veda/segment_rules.json`)
- **SIZE within ±delta** of the PER-UNIT size — per-shelf delta (`rival_config.json`, default 15%)
- **PACK exact** — single↔single, 2↔2, 6↔6 (a single never rivals a multipack)
- **FORM STRICT gate** — pair ONLY when BOTH forms are KNOWN and EQUAL. A blank form is
  UNCONFIRMED → never mixed. (Changed from a soft gate 2026-07-22 — see Lessons below.)
- **PRICE** carried as a fact, NEVER used to filter
- **no rivals → KEPT**, split THREE ways so a claim is never over-stated:
  - `matched` — has ≥1 confirmed same-form rival
  - `uncontested` — form KNOWN and no counterpart at all (a true "only you")
  - `form-unconfirmed` — form blank, or a same-slot counterpart's form unread → HELD, shown
    separately (`rivals_form_unconfirmed.csv` + HTML "held" filter). Never mixed, never "only you".

## Two-level identity

- **listing** key = `platform|source_id` (natural, from the data — nothing invented)
- **product** id = `CLY-RIV-000000`, minted at Stage 3 from a persistent registry
  (`garuda-rival-intel/rival_catalog.json` — assign-once, reuse-forever, globally unique)
- The engine's `cly_id` is NOT used (its label collides); rival uses its OWN grouping.

## Onboarding a NEW subcategory = CONFIG + run

Only TWO config files per shelf; then the 5 stages run unchanged:

1. `garuda-rival-veda/product_types_<sub>.json` — type + flavour labels (AI-built once, cached)
2. `garuda-rival-veda/forms_<sub>.json` — **EVERY** container form that exists on THIS shelf + photo
   phrases. List them ALL — a form you forget (e.g. carton on ghee) leaves those products BLANK, and
   a blank form is held out of rivals. When unsure, scan the names/photos for container words first.
3. (optional) a `rival_config.json` entry: non-default size delta, and `trust_clip_form: false` for
   FORM-CRITICAL shelves (forms look alike in a photo — ghee jar/tin/pouch/carton) → text→vision→blank.

Then:
```bash
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage1_extract.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage2_enrich.py     # form: run stage2_vision prep→agents→ingest for the CLIP-blanks
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage3_group.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage4_map.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_gate.py       # must be GREEN
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_review.py
```

## What is AI vs rules

- **AI/CLIP/web** touch ONLY the 3 inferred INPUT fields (type · flavour · form), verified against
  controls/answer keys and cached (day-1 learn / day-100 free lookup).
- The **pairing is RULES only** — it is definitional, so the gate re-deriving the rules IS the
  verification. No AI on the pairs.

## Foundation view (separate from rivals)

`FILTER_PAGE.html` (from `make_filter_page.py`) = browse products by brand/type/flavour, NO rivals —
the SQL-style foundation. `RIVAL_REVIEW.html` = the rivals. Two different files, never mixed.

## Verified state · soft-drinks (2026-07-22)

```
397 listings → 347 distinct products (50 duplicate listings collapsed)
166 rival pairs · 246 uncontested · gate 6/6 GREEN
form 100% (text 29 · CLIP 273 · Claude-vision 95, vision controls 15/15)
```

## Verified state · ghee (2026-07-22, form-critical)

```
234 listings → 185 distinct products
1952 rival pairs · 39 uncontested · 0 held · gate 7/7 GREEN
form 100% (text 26 · Claude-vision 159, no CLIP; controls 15/15, blind re-verify 21/21)
all 1952 pairs same-form: jar↔jar 1800 · pouch↔pouch 130 · carton↔carton 20 · tin↔tin 2 (0 mismatch)
```

## LESSONS (do not repeat)

**L1 · A rule that is safe on one shelf can be WRONG on another — validate per shelf.**
The FORM gate began SOFT ("block only when both forms known and differ") and that was fine on
soft-drinks: can/bottle are obvious in a photo (few blanks) and SIZE already separates products.
On **ghee it broke**: jar/tin/pouch/carton look alike (many blanks) and every form shares the same
1L size, so FORM is THE separator. A TIN got shown competing with a BLANK that was really a
pouch/carton. Root = a soft-drinks assumption carried onto a form-critical shelf unchecked.
→ Fix: FORM gate is now **STRICT** (blank = "don't know" = never mixed); a blank lands in the
`form-unconfirmed` HELD bucket. Guard **G7** in `stage5_gate.py` fails RED if any blank/mismatched
pair appears; `tests/test_form_gate.py` locks the Amul-tin case forever.

**L2 · List EVERY form a shelf sells.** Ghee's `forms_*.json` was missing **carton** (Amul/
Baidyanath/Patanjali cardboard packs), so those products stayed blank. A forgotten form silently
becomes a pile of blanks. Scan names + photos for container words before locking the vocab.

**L3 · GREEN ≠ CLEAN.** The gate stayed green through all of this because its arithmetic was
consistent. A numbers-check proves consistency, NOT real-world correctness — a HUMAN eye caught the
tin-vs-pouch card. Expect the consumer (the person reading the output) to surface what the producer
(the gate checking itself) cannot see. When they do, fix the ROOT upstream, never patch the symptom.
