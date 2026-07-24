# Garuda · Rival Mapping Pipeline — LOCKED (2026-07-22)

The rival engine answers ONE question: **which OTHER products compete with this one?**
It is independent of the mapping engine (reads its OUTPUTS, never its code; writes only under
`garuda-rival-intel/` and `garuda-rival-veda/`). Every subcategory is onboarded the SAME way.

## The stages (each a script, run in order)

| Stage | Script | Does | Output |
|---|---|---|---|
| 1 · extract+clean | `stage1_extract.py` | read the engine's stage-2 `normalized.json`, keep the fields rival needs, fix image URLs, one row per LISTING | `rival_clean.csv` |
| 2 · enrich | `stage2_enrich.py` (+ `rival_form.py`, `stage2_vision.py`) | fill the 3 decision fields: **type** (AI label, cached), **flavour** (AI re-verify), **form** (cascade: text → CLIP → Claude vision → blank) | `rival_enriched.csv` |
| 3 · group | `stage3_group.py` | group same-product listings across apps into DISTINCT PRODUCTS, mint stable `CLY-RIV-000000` ids, tag platforms + per-app prices | `rival_products.csv` |
| 3.5 · bands | `stage3_5_bandsetter.py` | DATA-DERIVE this shelf's size band + price tier cutoff from its own distribution | `bands.json` |
| 4 · map | `stage4_map.py` | for each product, find rivals (the locked rules); split output 3 ways | `rivals_matched.csv` + `rivals_uncontested.csv` + `rivals_form_unconfirmed.csv` + `rivals_cross_tier.csv` + `rivals.json` |
| 5 · gate+review | `stage5_gate.py` · `stage5_review.py` | independent re-verify (7 checks — **consistency**) + the white review HTML | gate GREEN/RED · `RIVAL_REVIEW.html` |
| 6 · REVIEW AGENT | `stage6_review.py` | independent **correctness** audit (not consistency): every encoded rule/lesson as a check + a review of the per-shelf DECISIONS (form_matters, bands…) + an AI pass that thinks like skeptical Yash (absurd rivals, wrong decisions, label errors) | `REVIEW_REPORT.md` |

**Gate (5) vs Review Agent (6) — the crucial difference.** The GATE proves the rules were applied
CONSISTENTLY → it is always GREEN (the producer checking its own arithmetic). It CANNOT catch a wrong
DECISION (e.g. `form_matters=false` where bottle≠pouch) or a real-world-absurd rival. The REVIEW AGENT
is an independent CONSUMER that audits CORRECTNESS against everything we've agreed, and hands a feedback
report to Roshan BEFORE he reviews — so his mistakes are caught by an agent, not by Roshan hunting, and
Yash's questions are answered before he asks. Every rule we encode becomes a check here (it only gets
stronger). Proven: it flags the `form_matters=false` mistake as HIGH.

Run: `stage6_review.py` (deterministic + packet) → spawn AI agent over `review_packet.json` →
`review_ai.json` → `stage6_review.py ingest` (merge AI findings into the report).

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

## Onboarding a NEW subcategory = CONFIG + run (the repeatable recipe)

The engine code never changes — a new shelf is CONFIG + run. Size/price bands are now DATA-DERIVED
(stage 3.5), so there are no numbers to hand-tune. The repeatable recipe (as used to onboard cooking-oil):

**1. Extract + read the shelf.**
```bash
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage1_extract.py
```
Scan `rival_clean.csv` for the TYPE signals (what varieties/kinds) and FORM signals (what containers,
and how OFTEN form is even stated) in the names. This decides the two config files + the toggles.

**2. `garuda-rival-veda/forms_<sub>.json`** — EVERY container form on this shelf + photo phrases. List
them ALL (a forgotten form = silent blanks). If form is rarely stated OR pack shape is not a
competitive distinction, you'll turn form off in step 4 (it's captured for display, not gated).

**3. `garuda-rival-veda/rival_config.json`** entry (only the toggles that differ from default):
   - `form_matters: false` — ⚠️ RARE. Default is TRUE and it should almost always STAY true: bottle /
     pouch / tin / jar are different SKUs at different prices (a client selling bottles wants bottle
     rivals, not pouches). Do NOT turn form off just because it is mostly BLANK in the text — that is a
     trap (it re-introduces the exact bottle-vs-pouch mixing the ghee fix killed). When form is blank,
     RESOLVE it (CLIP + vision), do not switch off the gate. Only set false with strong evidence that
     pack shape is genuinely NOT a competitive distinction on this shelf.
   - `trust_clip_form: false` — for FORM-CRITICAL shelves where forms look alike in a photo (ghee
     jar/tin/pouch, ~84% CLIP). Where forms look DISTINCT (oil bottle/pouch/tin, ~96% CLIP) keep it true.
   - (size_delta / price_ratio are auto-derived by stage 3.5 — leave them unless overriding.)

**4. Label the types (AI pass, once).** Run stage 2; it flags the distinct unlabelled names to
`_stage2_unlabelled.txt`. Spawn ONE labelling agent over that list → write
`garuda-rival-veda/product_types_<sub>.json` (`{name: {type, flavour, confidence}}`), with type from a
CONTROLLED vocabulary for the shelf (never invented). Cached forever — day-1 learn / day-100 lookup.
```bash
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage2_enrich.py     # 1st run: flags unlabelled
#   -> spawn the labelling agent -> product_types_<sub>.json
#   (form: if CLIP is weak on this shelf, run stage2_vision prep→agents→ingest for the blanks)
```

**5. Run the rest to GREEN.**
```bash
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage2_enrich.py        # 2nd run: labels applied
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage3_group.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage3_5_bandsetter.py  # derives size + price bands
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage4_map.py
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_gate.py          # must be GREEN
GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage5_review.py
```

**Per-shelf human work = ~2 decisions (form_matters? trust_clip?) + 1 labelling-agent pass.** Everything
else (bands, grouping, pairing, gate) is automatic. That is what makes bulk onboarding tractable.

## What is AI vs rules

- **AI/CLIP/web** touch ONLY the 3 inferred INPUT fields (type · flavour · form), verified against
  controls/answer keys and cached (day-1 learn / day-100 free lookup).
- The **pairing is RULES only** — it is definitional, so the gate re-deriving the rules IS the
  verification. No AI on the pairs.

## Foundation view (separate from rivals) — EVERY shelf gets one

`FILTER_PAGE.html` (from `make_filter_page.py`) = browse the shelf's items by Type / Flavour / Brand /
Form / Platform + search, NO rivals — the SQL-style foundation. GENERIC (no shelf-specific hardcoding:
type titles auto-clean), so it works for any subcategory. Auto-generated in stage 5 (alongside
`RIVAL_REVIEW.html`) — two different files, never mixed — and tracked by the dashboard's `filter_page`
tick. `RIVAL_REVIEW.html` = the rivals.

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

**L2b · But on a CLIP-TRUSTED shelf, adding a RARE form can REGRESS the common ones.** Adding `carton`
to cooking-oil (CLIP-trusted, 3 tetra-paks) re-shuffled CLIP's zero-shot and dropped coverage 97%→93%
— CLIP now had to weigh a 6th phrase and the COMMON forms' margins shrank to blank. A rare form is not
worth destabilising the common forms; leave those 3 HELD (blank beats wrong). This does NOT happen on a
CLIP-OFF shelf (ghee) — that's why ghee could add carton freely. GUARD: stage 6 check J — form coverage
is tracked against a per-shelf high-water mark (`form_hwm.json`) and flags HIGH if it ever drops >2 pts,
so a vocab/config change that hurts coverage can't slip through silently again (proven: a 30-form drop
fires the flag).

**L3 · GREEN ≠ CLEAN.** The gate stayed green through all of this because its arithmetic was
consistent. A numbers-check proves consistency, NOT real-world correctness — a HUMAN eye caught the
tin-vs-pouch card. Expect the consumer (the person reading the output) to surface what the producer
(the gate checking itself) cannot see. When they do, fix the ROOT upstream, never patch the symptom.

**L4 · CLIP reliability is SHELF-SPECIFIC — MEASURE it, don't inherit `trust_clip_form=true`.**
Onboarding cookies with the default `trust_clip_form=true`, CLIP produced a box-heavy distribution.
Measured against real photos: CLIP was ~71% accurate (~56% on "box") — flat laminated cookie pouches
(RiteBite/Mom's Magic/Unibic) look box-like in busy marketing photos, so CLIP over-called box. Same
failure class as ghee's look-alike jars. Fix = the ghee playbook: `trust_clip_form=false`, resolve
form with Claude-vision (read 8/8 then a 8/8 batch spot-check; pouch recovered 40→139, held 125→24).
Two lessons inside this one:
  (a) **The engine already emits the signal — use it.** stage 2 prints "photo agreed with text : X%"
      for shelves that HAVE text-form controls. On the SAME onboarding batch, **noodles = 56%**,
      chocolates = 88%, milk = 87%. So distrust is data-driven: if control-agreement < ~90%, flip
      `trust_clip_form=false` (cookies had 0 text controls, so it needed a by-eye measure instead).
      PROPOSED guard (pending Roshan): make stage 2 flag/auto-flip when agreement < bar.
  (b) **An aggregate count can hide a per-product error.** Vision ALSO landed ~175 box, so the box
      count barely moved — the box-heaviness was REAL (premium cookies ship in cartons). CLIP's error
      wasn't the total, it was WHICH ones (specific pouches → box). Don't validate a form field by its
      histogram; validate by looking at individual photos.

**L5 · A shelf can sell a form your vocab doesn't list — the vision agents will surface it.** Multiple
cookie vision agents INDEPENDENTLY flagged rigid clear-plastic **jars/tubs/dip-cups** (Cookie Man jars,
Biscoff & Go, Nova cookie-coins, ~10 products) that fit none of pouch/box/tin. They correctly returned
`unsure` (blank beats wrong) → those land in HELD, not mislabelled. Signal to add a `jar` form to
`forms_cookies.json`. (Surfaced to Roshan; not added without his call.)

**L6 · A ratio test must be SYMMETRIC or A→B and B→A disagree (the false-single bug).** The size test
was `1-δ <= o/me <= 1+δ` — DIRECTION-DEPENDENT (in ratio space the band isn't symmetric: 1/1.155≠0.845).
So Britannia would list Unibic as a rival while Unibic said "only you" — a one-directional invented rival
AND a false "only you" (the most expensive error). Measured one-directional edges: cookies 29 · chips 38 ·
oil 94 · noodles 31 · ghee 2. → Fix: `max(a,b)/min(a,b) <= 1+δ` at all THREE sites (stage4_map `_slot_size`,
stage5_gate G2, stage5_gate `_core`) — mirrors the price test, which was already symmetric. GUARD: gate G7
now INDEPENDENTLY re-derives the "only you" claim (a real same-form rival ⇒ RED), so the gate genuinely
guards "single must be earned". TEST: `tests/test_symmetric_size.py` (locks symmetry + the honest gate +
reproduces the old bug). After the fix: all one-directional edges → 0 on all 9 shelves, all still GREEN,
pairs dropped by exactly the invented count. Lesson: **when you write a comparison that decides a pair,
check it gives the same answer both ways** — and let the GATE re-derive the claim, not just the pair.

**L7 · A "re-judge only the DOUBTFUL" pass is BLIND to systematic errors in the DOMINANT bucket.**
The form-brain re-cleans the doubtful subset (`minority` mode = forms <25% of the shelf + blanks), which
lets CLIP keep the confident majority for free (the vote+verify). But that means a whole CLASS of error
inside a *dominant* form is never re-examined. On cooking-oil the 5L HDPE **jerrycan** is the ambiguous
star (looks like a bottle by its neck+cap, like a can by its handle); CLIP/vision had scattered them across
`bottle` (dominant, not re-judged) AND `can`/`tin`/`jar` (minority, re-judged). Reconciling only the
doubtful ones to `can` left **5 jerrycans still mislabelled `bottle`** — an identical 5L jerrycan then would
not rival itself (form mismatch). → Fix this run: after reconciling, a **form-vs-size sanity check** flags an
oil `bottle` at an implausible size (≥5L doesn't exist as a handle-less bottle) → confirmed by eye → 5
corrected `bottle`→`can`. Lesson: **whenever you re-verify a SUBSET, ask what error lives in the part you
skipped** — a physical-plausibility guard (form × size) catches the dominant-bucket residue the subset pass
can't. GUARD to build (backlog IMP-14): assert no rigid non-jerrycan form sits at an out-of-range size.
CONVENTION (already in `forms_cookingoil.json`): plastic jerry can = `can`, metal tin = `tin`; the
form-brain now enforces it consistently where CLIP couldn't (jerrycan/jug → `can`, "Jar" in a jug's name is
marketing, not the shape).

**L8 · A metric that reuses the function it's checking is BLIND to that function's bug (self-rivals).**
`same_brand()` (token-prefix) killed the CLEAN norm_brand split (bingo ⊂ bingo mad angles). But the
engine's norm_brand drifts in MESSY ways — 'munch' vs 'nestle munch', 'bournville' vs 'cadbury
bournville', Red Label 4 ways — that a prefix can't see, so products were shown competing with
THEMSELVES (34 pairs on choc/tea/cookies/noodles). The trap: our "0 self-rivals" check ALSO called
`same_brand()`, so it reported 0 while the leaks were real — the producer grading its own homework with
the broken pen. The stage-6 AI review, reading the NAMES not the norm_brand, caught them (the consumer
finds what the producer can't — CLAUDE.md). → Fix: `same_family()` also blocks when SAME company AND the
NAMES are the same sub-brand line (>=3-token leading prefix OR token subset). CONSERVATIVE: a genuine
cross-brand same-company RIVAL keeps a distinctive brand token and SURVIVES. **Jaccard was tried and
REJECTED** — shared descriptors ('Coca-Cola vs Thums Up: Cola Soft Drink 300ml') outweighed the brand
token and killed THE cola rivalry; token-SUBSET fixed it (each keeps a distinct brand word). Wired into
stage4_map + stage5_gate G2/G3/_core; measured self-rivals 34→0 with Coke×Thums (18 pairs) preserved.
GUARD/TEST: `tests/test_same_family.py` locks the kill AND the over-block. META-LESSON: **verify a fix
with an INDEPENDENT signal, never the same predicate you changed** — and let a real CONSUMER (the AI
review, reading names) grade it, not the gate (which re-derives from the same broken field).

**L9 · When the DATA can't be scored, QUARANTINE it — don't guess (the `missing-data` bucket).** The
stage-6 review found multipacks driving false "only you" and inverted price deltas (Pepsi 750ml single
₹94 shown vs Coke 750ml pack-of-4 ₹155 — actually ~59% CHEAPER per bottle). Root: pack structure is
encoded INCONSISTENTLY across the scrape — the same 12-pack appears as `qty=60g × pack12` (units in
pack_count), `qty=840g × pack1` (units baked into the size), and `qty=840g × pack2` (hybrid) — so
per-unit size AND price cannot be derived reliably. Roshan's call: single-vs-single & multi-vs-multi are
the rules, but **collect the data correctly FIRST; if it isn't there, leave it in a `missing-data`
section — don't guess** (accuracy first, blank beats wrong). → Fix: `data_reliable()` gates scoring to
clean SINGLES (pack_count==1, not multipack-flagged, no multipack phrase in the name, has size + positive
price); everything else → a 4th `missing-data` bucket, SHOWN (never silently dropped) but never a rival
and never "only you". Wired into stage4_map (pairing + bucket) + stage5_gate (_core, G2) + a `missing-data`
section in the review HTML. Measured quarantine: 5–46% per shelf (multipack-heavy shelves highest). When
the scrape captures per-unit size + pack count CONSISTENTLY (Akash — a data-collection ask, not a maths
fix), multipacks graduate out and multi-vs-multi scoring turns on. GUARD/TEST: `tests/test_missing_data.py`.
NOTE: with multipacks quarantined, the `uncontested` claim is form/size/tier-scoped and honest again — the
review HTML says "only you at the same type/flavour/FORM/size/price tier" (form stays a strict divide per
Roshan; that's a DECISION, not a bug).

**L10 · Don't QUARANTINE data you can RECONCILE — the platform already states the pack.** L9's blunt
"quarantine every multipack" parked 32% of the catalog (816 products) — Yash-unacceptable. But the data
was never missing, only scattered: `pack_text` states "**2 x 300 g**" (count AND per-unit size, explicit)
for 71% of multipacks, and it agrees with qty 98% (100% self-consistent). → Fix: `pack_resolver.py`
computes a canonical per-unit (size, count, price) by LAYERING signals, platform-truth first:
`pack_text 'N x M'` (100%) > name `'Pack of N'` > AI-vision count (reads the photo) > `pack_count`;
unit_size = pack_text > AI-legible read > `qty`. The AI vision pass earns its keep TWO ways — a few
legible per-unit reads AND (bigger) **correcting wrong `pack_count` scrape flags**: many single-unit hero
shots were tagged pack-of-2/3, so a vision `count=1` turns a false-multipack back into a scorable single.
RESULT: missing-data **32% → 0.04% (1 product)**, ~95% accuracy (pack_text + single carry it), and
multipacks now score **multi-vs-multi on the per-unit basis** (a 12-pack rivals a 6-pack of the same
product). Matching switched from `pack_count` EXACT to per-unit size band + per-unit price tier + OCCASION
class (single↔single, multi↔multi) — wired through stage4 (`_size`/`_price`/`_ismulti` from `pack_units.json`)
+ gate G2/_core + the review display. The last ~5% + the 1 unresolved sit honestly in `missing-data`.
The real remaining ask is DATA quality (Akash: emit `pack_text` / per-unit size consistently). GUARD/TEST:
`tests/test_pack_resolver.py` (locks the priority). Run: `pack_resolver.py` → `prep` → vision agents →
`ingest`/`build`, before stage4.

**L11 · The self-rival ROOT is the engine's brand normalization — fix it at the SOURCE, not the rival
(2026-07-24).** `normalizer.py::norm_brand()` (mapping stage 2) just lowercases + does an exact-alias
lookup, then passes the RAW brand through — so ONE brand becomes many strings: `kitkat` / `kit-kat` /
`nestle kitkat` / `nestle` (all KitKat), Maggi 8 ways, Tata Tea 9, Red Label 3. Measured: 44 companies /
178 brand strings for ~117 real brands; 26 self-rival pairs (a product rivalling itself, because the
"different brand" rule can't fire). This is UPSTREAM of the rival — in the SHARED foundation both engines
stand on — so my rival-side heuristic canonicalizer (L-less, IMP-8c) was a BAND-AID: it got self-rivals
only 10→5 (couldn't handle the degenerate `nestle`-only or variant cases). → Fix at the root: a
`garuda-veda/brand_canonical.json` map built ONCE by an AI clustering pass (per company: collapse spelling/
umbrella/variant strings to one canonical brand, KEEP genuinely different brands apart — 5 Star ≠ Fuse ≠
Dairy Milk, Coke ≠ Thums Up), + NAME-recovery for the degenerate case (the brand is still in the product
NAME: `norm_brand='nestle'` + "Nestle KitKat …" → KitKat). Result: **self-rivals 26→1, 0 over-block**
(Coke×Thums 32 / 3 Roses×Red Label 23 / 5 Star×Fuse 4 all kept), all GREEN. Added ADDITIVELY as a
`canonical_brand` FIELD at mapping stage 2 (`normalizer.py`) — `norm_brand` UNTOUCHED so the matcher's
grouping cannot regress; both engines adopt `canonical_brand`. GUARD/TEST `tests/test_canonical_brand.py`.
LESSON: when a symptom RECURS (self-rivals, 3rd time), stop patching the consumer — fix the ROOT upstream.
FOLLOW-UP (deferred): the MAPPER opting into `canonical_brand` for grouping clears the cross-platform
under-grouping dups too (needs the gold-set + matcher regression, since it changes which products merge).

**Housekeeping (2026-07-23):** the old monolith trio (`rival_map.py` · `rival_gate.py` ·
`make_rival_review.py`) was retired to `_deprecated/` — it wrote the SAME output paths as the staged
pipeline (schema schism / "which gate ran?"). Live pipeline = stages 1–6 only. Nothing imports the trio.
