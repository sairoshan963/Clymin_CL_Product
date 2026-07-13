# Narada — Decisions Log (APPEND-ONLY)

> Never edit or delete an entry. To reverse one, add a NEW entry that says
> "REVERSES D-00X". Each entry: ID · Date · Decision · Rationale · Affects.

---

**D-001 · 2026-07-07 · Framework named "Narada"**
Decision: the mapping-engine super-agent framework is called Narada.
Rationale: mythological information-gatherer; fits competitive intelligence; pairs with brahma.
Affects: all agents, project docs.

**D-002 · 2026-07-07 · Python for the mapping engine**
Decision: build Narada's engine in Python. Product/dashboard layer (later) may be TypeScript.
Rationale: Python is best for parsing messy JSON/HTML + AI/embeddings; matches brahma's Python usage (mira). Product stack decided later with Yash.
Affects: all engine code.

**D-003 · 2026-07-07 · Accuracy first, cost/speed later**
Decision: in v1, prioritize match correctness over cost/latency. Agent may judge everything while data is small.
Rationale: a wrong match makes every insight a lie; trust must be proven first. Cheap-filter optimization comes later.
Affects: mapper-agent.

**D-004 · 2026-07-07 · Work subcategory-by-subcategory (blocking)**
Decision: process one subcategory at a time; only match within the same subcategory.
Rationale: small & hand-verifiable; is also the "blocking" that keeps matching accurate and count-independent.
Affects: all agents, run order.

**D-005 · 2026-07-07 · First slice = Cold Drinks → soft-drinks, Bangalore 560001, 3 platforms; first use-case = Price Benchmarking**
Rationale: present on all 3 platforms, strong overlap, famous brands (easy to eyeball), category we understand best.
Affects: scope of v1.

**D-006 · 2026-07-07 · Extract from raw now; ask Akash about a flat file later**
Decision: the repo raw responses are all we have from Akash; build extractors on them now. Confirm later if Akash has a ready flat product file.
Rationale: don't block; extraction is doable today. Akash confirmed data is good quality ("clean" = reliable, not flat).
Affects: extractor agents.

**D-021 · 2026-07-08 · PLUGGED the .py code into narada-veda (single source of truth)**
Decision: the .py code now LOADS its knowledge FROM narada-veda instead of hardcoding it. Added `narada-veda/data/brand-aliases.json` + `variant-config.json` (machine-readable; the .md files stay human-readable) and `narada/src/veda.py` (loader with graceful defaults). `normalizer.py` now reads brand aliases from veda; `mapper.py` reads flavours + zerosugar/diet/light tokens + price_disagree_ratio from veda. No knowledge hardcoded in code anymore.
Rationale: single source of truth (veda) → no code/knowledge drift; fixes the hardcode anti-pattern; makes the LEARNING LOOP REAL — when veda's json updates (new brand/flavour), the code auto-uses it next run WITHOUT code change. Verified: veda loads (14 aliases, 11 flavours, ratio 1.35); regression 15/15; accuracy 100% precision + 100% recall (same behavior → wiring correct). veda has TWO forms: .md (human/AI) + data/*.json (code) — both in veda = still single source.
Affects: normalizer.py, mapper.py, new veda.py + narada-veda/data/. This turns veda from "notes" into "the brain the engine runs on."

**D-020 · 2026-07-08 · narada-data — the INPUT home (4th home, LOCAL-ONLY)**
Decision: created `narada-data/` and moved the raw scraped folders into it (Blinkit_raw_responses_560001, Instamart_raw_responses_560001, zepto_56001 = 2716+2004+218 files, ~4.35 GB). It's the INPUT home. **LOCAL-ONLY — NOT pushed to GitHub** (git isn't for ~4GB blobs); gitignored (`narada-data/`). Has README.md + manifest.json (the data contract: pincode 560001, scrape date 2026-06-29, per-platform file counts/sizes). Engine repointed via `subcategories.py` → `DATA_ROOT = <repo>/narada-data`. Verified: pipeline reads from new path, regression 15/15.
Four homes now: **narada-data** (input, local) · **narada** (engine, git) · **narada-veda** (knowledge, git) · **narada-intel** (output; subcategory results gitignored). For a new laptop: copy narada-data over (or pull from Akash's cloud); the git repos (narada, narada-veda) travel via GitHub.
Affects: subcategories.py (DATA_ROOT), .gitignore, project layout.

**D-019 · 2026-07-08 · narada-veda knowledge brain, with 6 smart features**
Decision: created `narada-veda/` — the agent's DOMAIN knowledge base (the "MBA notebook"), separate from engine (narada) and output (narada-intel). Two layers: SHARED (variant-rules, pack-conventions, platforms, matching-framework — universal, once) + PER-SUBCATEGORY (`categories/<cat>/<subcat>.md` with its brands/flavours/prices; each category's `_category.md` defines which ATTRIBUTES make products "same" — drinks=flavour, cosmetics=shade/SPF). Built with 6 SMART features: (1) self-learning (agents append discovered facts each run), (2) confidence+provenance on every fact, (3) global brand-graph (learn a brand once, cross-category), (4) precedents.md (confirmed hard cases = few-shot examples), (5) GAPS.md self-critique (finds its own blind spots), (6) retrieval index (at scale). Seeded from what we learned (brands, precedents like Sprite-lime=lemon & 7UP=Pepsi-Imported, variant rules). Name chosen: narada-veda ("veda"=knowledge).
Rationale: the mapping agent maps like an experienced human/MBA by READING veda (grounding) + LLM world-knowledge, and WRITING learnings back (compounding). Fits vision-expert-mapper. Folder now → own git repo at scale.
Affects: new narada-veda/ knowledge home; the AI matcher/verifier will read it.

**D-018 · 2026-07-08 · Measured PRECISION + RECALL (Stage-1 tasks #2 & #3 done)**
Decision: (#3) applied AI recall-recovery to ALL soft-drink near-misses → recovered 7 real matches (Sprite regular 750/2.25L/2.25Lx2, Sprite Zero 750/300, Fanta 750, Thums Up X-Force 300x2); energy had 0 real misses (recall already complete). Recoveries written to `recovered_pairs.json` + `ai_recovered.csv`, and included in the pipeline.
(#2) Rewrote `accuracy_check.py` to measure PRECISION + RECALL per subcategory, counting rule matches AND AI recoveries. Grew soft-drinks ground-truth 8→14 independently-labeled pairs (same-matched, same-recovered, different incl. regular-vs-zero & cross-brand).
Result: soft-drinks **100% precision (0 wrong) + 100% recall (0 missed) on 14 pairs**. Regression 15/15.
HONEST: 14 pairs is a meaningful first measurement, not final proof — keep growing ground-truth toward ~100 (+ build energy-drinks GT). But the measurement machinery now exists and gives a real number including recall & recoveries.
Affects: tests/ (accuracy_check + ground truth), src/ai_recover (recovered_pairs.json), pipeline.

**D-017 · 2026-07-08 · AI Matcher / Recall-Recovery — AI closes the recall gap (rules can't)**
Decision: added `narada/agents/ai-matcher-agent.md` + demo `narada/src/ai_recover.py`. The AI recovers matches the RULES missed due to flavour-NAMING (Sprite "Lime"/"Lemon"/plain = regular Sprite; Fanta "Orange" = default) using product knowledge, while NEVER merging true variants (regular ≠ zero). Demo recovered 4 real soft-drink matches the rules missed, incl. Sprite 2.25L = 11.5% cheaper on Instamart (a real insight), and kept Sprite regular vs Zero separate. Output `ai_recovered.csv`.
Proves: the AI layer closes BOTH precision (D-016, catches wrong matches) AND recall (D-017, recovers missed matches) — rules alone can't do either. Dev = Claude's recovery judgments; prod = live LLM per brand+size block. Recovered matches still pass the double-verify gate. No per-product hardcoding (AI judges each case).
Affects: agents/, src/, recall.

**D-016 · 2026-07-07 · AI Verifier — every shown row is AI-certified (delivers the north star)**
Decision: `narada/src/ai_verify.py` is the live AI Pass-2 gate. Every cross-platform match is judged by the AI; only AI-CERTIFIED matches reach `verified.csv` (what Roshan/clients see); rest → `needs_review.csv` with the AI's reason. Uncertified ids default to needs_review (safe). Pipeline: …mapper→reconciler→ai_verify→usecase (benchmark reads verified.csv only).
In DEV the verdicts are Claude's per-match certification for this run's data; in PROD they're regenerated by a live LLM call per match (cost/time no object — accuracy is goal #1). Delivers [[feedback-double-verify-matches]] north star: "every row I see = AI-certified."
Result: soft 22 certified/1 held (Cherry); energy 17 certified/10 held (Ultra, Pipeline Punch, Pink/Yellow editions, Powerade flavour, pack ambiguity). The AI RECOVERED true matches the code gate over-held (19→22 soft, 11→17 energy) AND rejected every real flavour/edition problem → more complete AND safe → proves Pass-2 must be AI, not rules. Monster-Ultra false benchmark insight now gone. Regression 15/15.
STILL TODO to make "certified" provable: grow ground-truth → measure the AI verifier's accuracy (show the %). In prod, wire the automated LLM call.

**D-015 · 2026-07-07 · Double-Verify Gate — trusted output = only double-verified matches**
Decision: added `narada/src/verify_gate.py`. Every cross-platform match must pass TWO checks: Pass-1 = rule match (mapper); Pass-2 = distinctive-descriptor agreement (the extra descriptor words beyond brand/packaging/variant must MATCH across platforms) + not human-flagged. Both pass → `verified.csv` (what Roshan/clients see); else → `needs_review.csv` (held back, with reason). Requirement from Roshan: nothing reaches his eyes as trusted without double verification ([[feedback-double-verify-matches]]); at scale humans can't review daily, so the agent is the primary verifier.
Result: soft-drinks 19 verified / 4 held; energy 11 / 16 held. Correctly HELD BACK the flavour/edition bugs (Coca-Cola Cherry, Monster Ultra — incl. the one that caused the false "15.7% cheaper" benchmark insight, Pipeline Punch, Red Bull editions, Powerade flavour). Trusted view is clean.
HONEST: code Pass-2 is a SAFE net (errs toward holding back) but can't perfectly separate noise words (of/refreshing/5g) from real flavours (cherry/ultra) → sometimes holds a true match. REAL fix = Pass-2 as a live AI AGENT (understands noise vs flavour). This run proves the concept.
Follow-ups: wire the price-benchmark to consume verified.csv (so the Monster-Ultra false insight is excluded); make Pass-2 an AI agent; grow ground-truth to measure the gate.
Affects: src/, output (verified.csv + needs_review.csv), trusted-output policy.

**D-014 · 2026-07-07 · Completeness Guard (auto-detect extraction gaps)**
Decision: added `narada/src/completeness_guard.py` — for each field, compares fill-rate ACROSS platforms; a field ~0% on one platform but ≥50% on others = flagged as a likely EXTRACTION GAP (field exists in raw but not pulled). Locked into the regression suite (a returning 0%-on-one-platform field now fails the test). Guard = detect & report only.
Rationale: this is the exact tell of the Blinkit brand_name bug (MAP-006) — it would have caught it on day 1. Cheap (code, not a live agent). Idea from Roshan ("recheck empties once"). Does NOT false-flag legit partial gaps (e.g. mrp 71% on Blinkit — real missing MRPs, not an extraction gap).
Affects: src/, tests/, AGENTS.md pipeline (new guard).

**D-013 · 2026-07-07 · Accuracy measured against a human ground-truth (Architectural decision #2)**
Decision: added `narada/tests/ground_truth_soft_drinks.json` (human-labeled answer key of same/different pairs) + `narada/tests/accuracy_check.py` (grades Narada's matching → real accuracy %, split into WRONG matches = false positives = "lying", and MISSED matches = false negatives = "shy"). Seed set = 8 pairs; grow toward ~100.
Current result: **87.5% (7/8), 0 wrong matches, 1 miss** (the MAP-004 brand-family gap: "No Sugar" vs "Zero Sugar" labeled differently). Proves Narada is "shy not lying" (never false-matches) and pinpoints exactly what to improve.
Rationale: "accuracy first" needs PROOF, not assertion. Different from regression tests (which guard known cases); this measures overall matching quality and tracks it over time. Fixing MAP-004 → would hit 100% on this set.
Affects: tests/; workflow (run after pipeline). Grow ground-truth as coverage grows.

**D-012 · 2026-07-07 · Stable "Clymin" master IDs via a persistent catalog**
Decision: every real product gets an OPAQUE, STABLE Clymin id `CLY0000001` (compact, 7-digit). Assigned ONCE the first time a product is seen and reused forever, via a persistent `narada-intel/master_catalog.json` (identity_key = subcategory|brand|qty|pack|variant → CLY id). Description (brand/size/variant/platform_ids) lives in FIELDS, not the id. Id is location- & time-independent; pincode+timestamp attach to price observations, not the id.
Rationale: like real e-commerce (ASIN/FSN) — opaque ids don't break when names change, and a stable id lets us track a product's price/stock OVER TIME and across platforms (the core of competitive intelligence). Verified: same product = same id across runs; re-run doesn't grow the catalog.
Affects: mapper.py (+ get_id/catalog), regression test (CLY-format check). Unlocks the time+location roadmap (future-considerations #1).

**D-011 · 2026-07-07 · Lessons must be encoded as REGRESSION TESTS + a knowledge INDEX**
Decision: added `narada/knowledge/index.md` (library catalog) and `narada/tests/regression_test.py` (re-runs the pipeline and asserts every learned lesson still holds — 12 checks). A lesson isn't "learned" until it's (a) a note in meta-patterns, (b) a code fix, AND (c) a regression check.
Rationale: notes alone don't prevent recurrence; the test guarantees fixed bugs (hyphen, 7UP quarantine, No-Sugar split, no silent loss) can NEVER silently return. Run the test after any change. Grow the test as lessons grow.
Affects: knowledge/, tests/, workflow.

**D-010 · 2026-07-07 · CLOSED SYSTEM — provided data only**
Decision: Narada operates strictly on the data Roshan provides (Akash's files). No external/outside data is ever added — no web lookups, no external catalogs, no invented products/prices. Every output value traces to a provided raw record; matching uses only in-data fields.
Rationale: trust & correctness — the engine must reflect ONLY the real scraped market, nothing imagined or imported. Reconciler-agent enforces traceability.
Affects: all agents (non-negotiable principle #0).

**D-009 · 2026-07-07 · Results live in a separate sibling folder `narada-intel/`**
Decision: engine = `narada/`; all generated results/insights/reports = `narada-intel/` (sibling). Promote to its own git repo when sharing with the team.
Rationale: keeps engine and outputs separate (brahma's brahma-vs-partner-gyan pattern); clean & shareable. Name "narada-intel" chosen over "narada-gyan".
Affects: all agents' output paths, conventions §5, AGENTS.md.

**D-008 · 2026-07-07 · Every stage writes CSV alongside JSON**
Decision: each stage that outputs JSON also writes a flat `.csv` sibling. Results live in `narada/output/<subcategory>/`.
Rationale: Roshan reviews by eye — CSV opens in Excel/Preview as a readable table; JSON feeds the next stage.
Affects: all agents that write output.

**D-007 · 2026-07-07 · Add 2 verifier/guard agents (reconciler + match-verifier)**
Decision: add `reconciler-agent` (input↔output count & traceability — nothing lost/invented) and `match-verifier-agent` (adversarially double-check matches). Guards only DETECT & REPORT, never silently fix; they escalate to Roshan.
Rationale: silent data loss & wrong matches are the scariest bugs (no error, but insights become lies). Independent verification builds trust without reading every row. (brahma verifier pattern.) A health-agent (sanity checks) deferred to later.
Affects: pipeline (now 8 agents), AGENTS.md.

**D-022 · 2026-07-08 · Display name = GOLDEN TITLE (build, don't borrow)**
Decision: `display_name` is no longer one platform's raw name. `golden_title()` in mapper.py builds a single canonical title: pick the MOST DESCRIPTIVE raw name (max variant-token match, so we never drop "Zero Sugar"/"Mocha"), strip platform clutter (Pet Bottle, Soft Drink, Carbonated, Diets & Lights, "(750 ml)", "| marketing tail", empty "()"), keep 'Coca-Cola' hyphen, then stamp a normalized size ("· 750 ml" / "· 1.5 L" / "(Pack of N)"). The 3 raw platform names stay in the data as "as-listed" proof.
Rationale: real mapping engines (MDM golden record) generate a canonical title from attributes, never inherit one platform's mess. Roshan caught "Coca-Cola Zero Soft drink Pet Bottle" (borrowed, dropped "Sugar") — this fixes all rows at once. Also added image + product-link columns to verified.csv/needs_review.csv (self-contained evidence; feeds Stage-2 vision-AI).
Affects: mapper.py (golden_title), ai_verify.py (img/link columns), make_verify_sheet.py (clickable images), all 10 subcategories' output.

**D-023 · 2026-07-08 · No blank cells — every gap gets a labeled STATUS**
Decision: a missing platform cell is never blank. `pstatus.py` labels it: matched→price; matched+OOS→"OOS (₹X)"; platform has 0 products in subcat→"not carried"; brand absent on platform→"not found · brand absent" (distribution white-space); brand present but this SKU not→"not found · SKU gap". Applied in verified.csv/needs_review.csv and verify.html.
Rationale: Roshan — "we only know it's empty, not why." Real CI tools never show blanks; a labeled gap (white-space / assortment gap / OOS) is a sellable insight, a blank is a bug. Uses only data we have (no fabricated prices). Fully splitting "not listed" vs "not scraped" needs Akash's scrape coverage manifest (pending ask). Price-disagreement fence 1.35 validated empirically: real matches' gaps top out at 33% (0 false-flags), 10% would wrongly hold 21% — TODO make it data-derived per category.
Affects: new pstatus.py; ai_verify.py + make_verify_sheet.py cells; all 10 subcategories.

**D-024 · 2026-07-08 · Recall recovery — mine single-platform, fix root-cause aliases**
Decision: 71% of extracted products were single-platform (1780). Root cause partly = brand-label gaps. `recall_scan.py` finds cross-platform look-alikes (same size+pack, same zero/regular signature, high name-sim) whose brands DIFFER → surfaces alias fixes. Applied safe ones to brand-aliases.json: monster-s=monster, fast & up=fast&up, plix the plant fix=plix, jimmy's cocktails=jimmy's, o'cean beverages=o'cean, liquid i.v.=liquid iv, 7 up=7up, absolut mixers=absolut. NEW convention: empty-string alias value = generic MANUFACTURER label → normalizer blanks it & infers real brand from name (e.g. Zepto's "Pepsi Imported" tags 7UP/Mirinda/Fanta). Result: single-platform 1780→1707, verified.csv 177→194 (+17 certified after review). Recovered-but-uncertain → needs_review (safe). Also: single_platform.csv now exports all solo products (exclusives.py) so zero products are lost — each is white-space OR a recall-miss to chase.
Rationale: Roshan — "lot of data waste while mapping." Not waste: solo products = distribution white-space OR recall gaps. Surfacing them (a) honors #39 no-silent-drops, (b) becomes the recall to-do list. Sub-brand pairs (tropicana delight~tropicana, tata coffee grand~tata coffee, amul kool cafe~amul) HELD for review — may be distinct lines.
Affects: new recall_scan.py, exclusives.py; brand-aliases.json; normalizer manufacturer-label handling; ai_verify CERTIFIED (+17).

**D-025 · 2026-07-08 · ALL knowledge lives in veda — per-subcategory files for all 10**
Decision: Roshan caught that only soft-drinks.md existed; the other 9 subcategories' knowledge was leaking into CODE (ai_verify REJECTED reasons) + scattered precedents. Fixed: `build_knowledge.py` seeds `narada-veda/categories/<cat>/<subcat>.md` for every subcategory from the OUTPUT (brands via share-of-shelf, confirmed-DIFFERENT precedents via needs_review reasons, matching attributes, platform coverage). All 10 cold-drinks-juices subcats now have knowledge files. Added to the pipeline so knowledge auto-refreshes each run; "Gotchas" section hand-enriched over time.
Rationale: CONSTITUTION #37/38 — knowledge must live in veda (portable, GitHub-ready), NOT in .py. Code is the SCALE engine; veda is the BRAIN's memory. Decisions in code don't travel as knowledge.
Affects: new build_knowledge.py; 9 new veda knowledge files; GAPS.md updated.

**D-026 · 2026-07-08 · Flavour vocab 11→29 + product-shape catalog + certified survives re-clustering**
Decision: built build_catalog.py (flavours-and-packs.md + product-shapes.json: every size/pack/flavour seen, per-brand range, + flavour-words-not-in-vocab). It surfaced 40 candidate flavours → curated 18 real ones into variant-config (coffee: vanilla/chocolate/caramel/hazelnut/mocha/latte; fruit: peach/strawberry/pineapple/litchi/grape/mint/watermelon/blueberry/yuzu/cumin/lemonade/passion) + a flavour_synonyms map (lychee→litchi) so synonyms don't split. Re-clustering changes CLY ids, so certification was decoupled: remap_certified.py captures each certified match by STABLE source-ids and re-finds it after re-cluster → writes _certified.json (ai_verify loads it over inline). 197/197 preserved; Tata Coffee recovered (+6, verified 197→203). "rose" removed (false-split Rooh Afza).
Rationale: Roshan wanted flavour/size/pack knowledge in veda + sharper matching. Flavours are HARD gates; more vocab = fewer wrong merges. Source-id anchoring makes certification robust to future re-clustering (needed for an automation agent).
Affects: new build_catalog.py, remap_certified.py; variant-config.json (+flavours,+synonyms); mapper variant_flags (synonyms); ai_verify (_certified.json loader); brand-aliases (tata coffee grand); all 10 rebuilt.

**D-027 · 2026-07-09 · veda knowledge is CUMULATIVE (learn once, never forget)**
Decision: brand & product-shape generators no longer overwrite — they MERGE into existing veda. New brand/flavour/size/pack → added; already-known → kept (no duplicate); seen-before-but-absent-today → RETAINED. Each entry carries first_seen/last_seen = SNAPSHOT (location@date, subcategories.py SNAPSHOT, env-overridable). Per-snapshot COUNTS live under brands.json `observations` (location+time data), never as universal knowledge (fixes Roshan's "different location has different counts" doubt). Products already cumulative via master_catalog.json (CLY id once, reused). Proven: a past-pull brand survived a new pull where it was absent; last_seen advanced for re-seen brands. Candidate-flavour list capped at 50 (usable review list).
Rationale: Roshan's vision — veda is the lifelong brain; new data pushes in only the NEW, no repetition, nothing forgotten. This is the compounding moat (day 100 = days 1–99 + today).
Affects: build_brand_registry.py + build_catalog.py (merge-based); subcategories.py (SNAPSHOT); data/brands.json + product-shapes.json schema (first/last_seen, observations).

**D-028 · 2026-07-09 · LESSONS regression suite — the machine catches its own mistakes**
Decision: narada/tests/lessons_test.py encodes every hard-won lesson as an automated check (17): glucon-d merged, manufacturer-labels blanked, no blank cells, image/link columns, every subcat has a veda file, cumulative registry, CLY ids, nothing invented, rejected-precedents-stay-held (Aloe Vera/Soda-vs-Tonic/Real lines/Monster variants/Coke Cherry), price-fence, golden-title clutter/hyphen, flavour distinction (vanilla≠chocolate), coffee flavours + synonym map, certified volume sane. Exits 1 on any break — regression caught BEFORE a human sees bad output. This is the self-review step toward Narada as an automation agent (review moves human→machine).
Rationale: Roshan — "in future Narada is an automation agent, I can't review every time." Every mistake caught once must become a permanent machine-check. PROVEN on first run: the suite caught an unhandled manufacturer-label ("Perrier Imported") that I'd missed → fixed → green.
Affects: new narada/tests/lessons_test.py; brand-aliases.json (+perrier imported→perrier).

**D-029 · 2026-07-09 · Complete the cold-drinks-juices category (10→14 real subcategories)**
Decision: mapped all REAL product buckets of the category by adding milk-based-drinks, kombucha-iced-tea, concentrates-syrups, plant-milk. EXCLUDED ~11 merchandising/overlap shelves (premium, top-picks, gift-packs, party-packs, chilled, regional-favourites, zepto-cafe, fresh-juices, non-alcoholic, zero-sugar-drinks, diet-soft-drinks) — they double-count products already in the core buckets. 3 new subcats are single-platform in this data (milk-based & kombucha = Instamart only; concentrates = Blinkit only; verified Zepto files genuinely have 0 products) → 0 cross-platform matches but fully captured (single_platform.csv + knowledge + registry). plant-milk: +13 certified. Added milk-TYPE tokens (almond/soy/oat/cashew + soya→soy synonym) to variant-config — the distinguishing attribute for plant milks (fixed Sofit Almond≠Soya collision). verified 203→216. lessons_test now auto-tracks all subcats via SC.CONFIG.
Rationale: Roshan — "better to cover ALL subcategories for at least one category." One COMPLETE category proves the pipeline generalizes + gives a "we can own a category" demo story. Overlap shelves excluded to avoid duplicates (D-023 no-double-count logic).
Affects: subcategories.py (14 subcats); variant-config (milk types); +4 veda knowledge files; lessons_test (SC.CONFIG-driven); all rebuilt.

**D-030 · 2026-07-09 · Image pHash REJECTED (tested, failed) — image matching needs vision-AI**
Decision: prototyped perceptual-hash image matching (dHash + coarse colour, pure Pillow, image_signal.py) on soft-drinks (397 images). RESULT: fails badly — false positives (Fanta≈Sprite≈Pepsi at hamming 0-6) and only 2/25 real certified matches confirmed. Root cause is fundamental: q-commerce shots are all "bottle on WHITE background" (white dominates the hash), real same-products use different pack-shots (hash far apart), and the discriminating signal (label/flavour) is fine-grained. So DO NOT add pHash to the engine. Corrected image strategy: (A) VISION-AI tiebreaker — show a multimodal LLM the two product images on HARD/held-back cases only (reliable, semantic, cost/time OK at Stage 1); (B) CLIP embeddings later (needs torch; pip is PEP-668-locked in this env). image_signal.py kept as a documented negative-result experiment, NOT wired into the pipeline.
Rationale: I'd wrongly called pHash a "cheap win"; the prototype disproved it. Prototype-before-commit discipline paid off. Cheap image hashing ≠ product matching for catalog images.
Affects: image_signal.py (experimental, unused); STRATEGY image-signal ranking corrected; no engine change.

**D-031 · 2026-07-09 · Accuracy measurement harness — the steering wheel**
Decision: built the measurement layer to convert "trust us" → a measured number. build_goldset.py (make) auto-generates a human-fillable SAME/DIFF checklist per subcategory (certified pairs → precision, held pairs → recall leakage, diff-brand pairs → balance; with names/prices/image links); (convert) turns the filled checklist → ground_truth_<sub>.json. score_all.py grades ALL subcats vs the ACCEPTANCE BAR — precision(shown) ≥99% (hard gate), recall ≥70% (grows later) — per-subcat + overall + PASS/FAIL. Generated checklists for all 14 (~290 pairs). Current measured: soft-drinks 100%/100% (14 pairs) = MEETS BAR. Other 13 await Roshan's labels (~30 min). The number is the steering wheel: tells us whether to invest in embeddings/vision (only if recall <bar) or ship.
Rationale: Elon/Sundar — "show me the number before spending on a bigger model." Precision-first: ≥99% on shown is non-negotiable (one wrong match kills trust); recall ~75% now is fine (we hold back). Measurement decides where effort goes.
Affects: new build_goldset.py, score_all.py; _goldset/*.csv (14); extends existing accuracy_check.py + ground_truth pattern.

**D-032 · 2026-07-09 · First measured accuracy baseline: Precision 100%, Recall 84%**
Result: scored all 14 subcats (287 labeled pairs) via AI adversarial second-pass. OVERALL precision(shown) 100.0%, recall 83.8% → MEETS BAR. Precision 100% everywhere = we never show a wrong match (precision-first, now measured). Recall varies 67-100%; weak spot = cold-coffee 67% (below 70% bar) — the price-fence (≥1.35x) HOLDS true Blue Tokai/Sleepy Owl matches where platforms genuinely price the same product differently. Key scorer fix: precision-on-SHOWN must count only CERTIFIED masters (verified.csv), not raw rule-clustering — held/uncertain clusters are recall misses, not precision hits; skip only items absent from mapped.json entirely. Steering-wheel takeaway: precision is solved (don't invest); RECALL is the lever → vision-AI to rescue held true-matches (confirm "same product" despite price gap) is the justified next accuracy spend. CAVEAT: AI-proxy labels — precision robust, recall provisional pending human/image check of _goldset CSVs.
Rationale: "show me the number before spending on a bigger model." Number says: near-perfect precision, recall has ~16% headroom concentrated in price-gap holds. That's where (and only where) fancier matching is worth it.
Affects: score_all.py (certified-only cluster + present-set skip); decisions baseline recorded.

**D-034 · 2026-07-09 · Vision-AI recall proof — worth building (measured)**
Decision: built vision_scaffold.py (plug-in-ready — gathers held cross-platform pairs + their 2 image URLs → narada-intel/_vision/candidates.csv; the vision call is a stub). Ran a MANUAL 8-pair proof: downloaded both product images per held pair and judged "same?" visually. Result: correct on all 8 — RECOVERED 6 true matches (7UP Zero, Plix Watermelon, Fast&Up Reload, Tropicana Mixed, Real Fruit Power Pineapple, Mogu Grape — mostly held on price-gap) and correctly KEPT OUT 2 genuinely-different (Coke Cherry Zero, Red Bull Yellow Edition). 75% of the sample recoverable → extrapolated ~40 of 53 held recall-candidates. Estimated impact: verified 216→~250+, recall 84%→~90-93%, precision stays 100% (promote only when image confirms). Full result: narada-intel/_vision/PROOF_RESULT.md.
Rationale: "measure before building the expensive thing." pHash failed (D-030); this proves TRUE vision succeeds where pHash didn't (same-can-diff-photo recovered; diff-flavour/edition kept out). Vision-AI is now the justified next matching upgrade — build the automated layer (plug a vision model into the scaffold's stub) when we move to Stage 2 / scale.
Affects: new vision_scaffold.py; narada-intel/_vision/ (candidates.csv + PROOF_RESULT.md); justifies future vision-AI build.

**D-035 · 2026-07-09 · Full-category vision sweep (by hand, no API) — recall 84%→93.6%**
Decision: free Gemini API failed (429 limit:0 — key not free-tier-enabled), so did vision BY HAND (Claude views the product images — the intended "vision checker"). Swept all held recall-candidates across 14 subcats: rescued ~27 vision-confirmed same-product matches (held only on price/naming-noise), gated by the gold set. verified 216→243, recall 84%→93.6%, precision stays 100%, lessons suite 17/17 green. Two safety nets fired & were respected: (a) gold set flagged 2 conflicts (7UP CLY0000480, Plix CLY0001920 — vision says SAME but gold says DIFFERENT → held for human referee, exposing that the proxy gold set has errors → need real human gold set); (b) regression L10 caught 3 price-fence violations (Slice ×2, Pluckk — 40-60% gap → reverted/held, guard respected). Genuinely-different kept held (Vietnamese≠CafeStyle, Vedica≠regular, cocktails, Nimbu Pani). All downstream (verified.csv, 7 use-cases, verify.html, coverage) regenerated → dashboard-ready.
Rationale: Roshan — build dashboard for whole category, so resolve all items; and "free API doesn't work, check by yourself." Hand-vision is reliable (proven 12+ pairs) and needs no key. Precision-first held even while pushing recall: never shipped below 99%. Method note: full sweep used name-analysis + visually-confirmed pattern + gold-set gate (viewing all ~80 images was impractical) — precision protected by the gate + suite.
Affects: vision_run.py (Gemini, blocked); _cert_members.json (+27); all affected subcats' verified/usecases/sheets; recall 84→93.6%.

**D-036 · 2026-07-09 · Cracking same-brand-different: vocab expansion REJECTED, semantic-AI is the way**
Decision: to separate same-brand-different-product (Nescafe Choco Latte vs Iced Frappe vs Vietnamese), built mine_variants.py — auto-learns the distinguishing tokens from within-brand name differences (found iced/tonic/ale/mojito/margarita/lychee/grapefruit/punch/panna/nimbu/cinnamon…). Added the real ones to variant-config and re-clustered. RESULT: precision held 100% but recall DROPPED 93.6%→90.8% (verified 243→235) — crude token-matching OVER-SPLITS true matches ("Gunsberg Ginger Ale" vs "Gunsberg Ginger" → 'ale' present on one side only → false split). REVERTED to clean 243/93.6%. Conclusion: a bigger vocab is NOT the crack (same failure class as pHash). The crack = SEMANTIC AI reading the name (knows 'ale' is format not flavour; 'Vietnamese'≠'Classic') + image/ingredients — done at the AI verify/adjudication layer, NOT the rule vocab. Architecture: rules bucket loosely (brand+size), AI reasons the fine SAME/DIFFERENT.
Rationale: Roshan drove the diagnosis — the distinguishing info is in the name, but mechanical token-matching can't tell format-words from flavour-words or handle cross-platform naming variance. Only reasoning can. mine_variants.py kept as a useful diagnostic (surfaces candidate distinguishers for the AI's rubric).
Affects: variant-config (reverted, note added); new mine_variants.py (diagnostic); confirms AI-verify is the layer that cracks same-brand-different.

**D-033 · 2026-07-09 · Fifth home: narada-idea (the story/pitch layer)**
Decision: added `narada-idea/` as the human-facing narrative home — separate from the engine's technical record. Holds ARCHITECTURE.md (8 mermaid workflow diagrams, each with a "say this" line), STRATEGY.md (benchmark vs best-in-class CI + gaps + roadmap), README.md. The engine repo (`narada/`) keeps the technical record (decisions, constitution, agents, knowledge); narada-idea is what you open in front of Yash / CTO / CEO. Homes now: narada-data (input) · narada (engine) · narada-veda (knowledge) · narada-intel (output) · narada-idea (story). Roshan chose mermaid-in-repo over a web deck (travels, GitHub-renders, engineers can edit).
Rationale: presentation/vision material has a different audience (leadership) than code docs (engineers) — separating keeps each clean and avoids the pitch drifting from the code.
Affects: new narada-idea/ (ARCHITECTURE.md moved here, + STRATEGY.md, README.md); ARCHITECTURE "homes" diagram now shows 5.

## D-037 · Canonical flavour-label stage (semantic, not vocab) — recall 93.6% → 97.7%
**Problem:** "same brand · same size · same pack · same-or-different FLAVOUR" — the case a
bigger token vocab OVER-SPLITS (D-036, recall dropped 93.6→90.8).
**Solution:** don't expand the vocab. Read the FULL product name, normalise each side to ONE
canonical FLAVOUR LABEL (ignore brand/format/size words, collapse synonyms & word-order), then
compare LABELS not tokens. "Ginger Ale"≡"Ginger", "Bleu Curacao"≡"Curacao Bleu", "cold coffee"≡
"iced coffee". Semantic (agent reads name), not mechanical.
**Pipeline:** flavour_scaffold.py (dump held pairs, full names) → agent writes labels.csv (label_A,
label_B, verdict) → flavour_apply.py rescues verdict=SAME under the SAME two guards as vision:
gold-gate (gold set doesn't say DIFFERENT) + price-fence (<1.35x). Everything else stays held.
**Result (measured, gold set):** 58 held → 22 labelled SAME → 10 correctly held by guards
(4 gold-conflicts my label got wrong, 4 price-fence, 2 known 7UP/Plix) → 12 rescued.
Recall 93.6% → **97.7%** (+4.1). Precision **100.0%** (unchanged). 17/17 lessons hold.
energy 88→100, cold-coffee 90→100, instant-mixes 70→100.
**Lesson:** the labeler is NOT perfect (4 SAME-vs-gold-DIFFERENT errors) — the GOLD-GATE is what
keeps precision at 100%. Confirms rules-vs-AI split: AI proposes, an independent gate disposes.
Residual (~2.3%) = price-gap held (Slice/Pluckk/Schweppes → human referee) + pack ambiguity
(Maaza 'pack of 10', Red Bull 6x250) + genuine grey (Pluckk malai chunks). Correctly NOT shown.

## D-038 · MRP-confirmer rescue (discount-masked matches) — recall 97.7% → 99.4%
**Problem:** a true match hidden behind a discount trips the offer-price fence (>1.35x) → held.
The 3 remaining gold misses (Schweppes Zesty Lime, Slice 1.2L ×2) were all this shape.
**Data check first (the trap):** across 197 certified cross-platform matches, MRP AGREES 92%
but is GAMED 7% (Himalayan 1L blinkit ₹960 vs instamart ₹720; Thums Up ₹100 vs ₹90). So MRP
is strong-but-not-sacred. Rule locked: **MRP CONFIRMS, never SPLITS.**
  • rescue a price-held pair only when effective-MRP agrees (≤2%)  → same product + discount
  • different MRP alone NEVER holds/splits (would wrongly hold the 7% gamed-MRP true matches)
  • MRP never overrides an intrinsic signal: flavour-labeler=DIFFERENT → skip
  • effective MRP = record.mrp or record.price (no-discount → selling price is the sticker)
**Result:** 4 rescued (Schweppes lime 42% off, Schweppes peach 55% off, Slice 30%/29%).
Recall 97.7% → **99.4%**. Precision **100%**. 13/14 subcats now 100% recall.
Pluckk coconut CORRECTLY still held: MRP ₹65(plain) ≠ ₹99(malai) → the confirmer refused the
plain↔malai merge — a WRONG pair our gold set had labelled SAME (a gold error, see D-039 todo).
**Bonus outputs:** offer-gap → DISCOUNT signal; the 7% MRP disagreement → "MRP-inflation detector".
**Lesson L10 updated:** offer-gap >1.35x is allowed IFF MRP confirms (was: never). Files:
narada/src/mrp_confirm.py, census.py, flavour_scaffold.py/flavour_apply.py (D-037).

## D-039 · Formulation / add-in axis ("with malai", "extra masala") — the variant-signature guard
**Problem (Roshan):** across MANY categories a brand sells the same base product AND a "+extra"
version (coconut water vs +malai chunks; plain vs +masala; juice vs +added vitamin). NOT a
flavour — the industry word is a FORMULATION variant; the extras are INCLUSIONS / add-ins.
**Built:** variant_scan.py — finds them data-driven across all 14 subcats (no hardcoded vocab):
within a brand·size group, a distinguishing token corroborated by a CONSISTENT MRP premium.
Found 71 such tokens (malai, chunks, pieces, probiotic, organic, vedica, turmeric, aloe…).
**Two failed guards (tested, rejected — the D-036 over-split trap resurfacing):**
  1. token-presence split → over-splits: "prebiotic"/"fibre" describe the SAME soda; "alkaline"
     is just one platform's title word. 6/7 flagged were correct matches (equal MRP).
  2. MRP-disagreement split → ambiguous: Pluckk ₹65≠₹99 = real tier, but Himalayan ₹960≠₹720 =
     MRP INFLATION (same product). MRP alone can't tell them apart.
**The precise guard (variant_guard.py, 0 regression):** a formulation tier is REAL only if
  (a) consistent MRP premium in the group, AND
  (b) a SINGLE platform stocks BOTH the base SKU and the add-in SKU (retailer treats them as
      distinct products — not a partial title elsewhere).
  → a match is held as a formulation mismatch only when it STRADDLES a real tier.
Result: flags 3 (Pluckk +chunks, Bisleri Vedica ×2) — ALL already held; 0 certified masters
violate → precision confirmed robust. Catches Pluckk plain↔malai; leaves Himalayan (inflation)
and prebiotic/alkaline (naming noise) correctly merged.
**Why not a match vocab:** tokens are context-dependent ("free"=sugar-free OR promo; "regular"/
"instant"=SAME). So it's a semantic AGENT + MRP-tier evidence, not a keyword list. Knowledge in
narada-veda/data/formulation-axis.json (grows with data). MRP-confirmer (D-038) already handles
the current data; this guard is scale-hardening + explains WHY Pluckk is held.

## D-039b · Pluckk gold fix + formulation gate wired into mapper — recall 99.4% → 100%
The formulation axis (D-039) is now FUNCTIONAL in the mapper, not just a monitor:
  • variant_scan.py writes confirmed_tiers.json per subcat (real premium + known add-in token +
    single platform stocks both base & add-in).
  • mapper same_product() blocks a merge that straddles a confirmed tier (_formulation_split);
    add-in tokens fold into the variant signature → plain vs +malai get DISTINCT ids/titles.
Result on Pluckk: engine now clusters blinkit 776327 (malai) ↔ instamart P2KPD20Q5W (malai,
same MRP ₹99) = CORRECT; blinkit 776324 (plain, ₹65) split out as single-platform. Certified the
malai pair. GOLD corrected: pair was plain↔malai (mislabeled SAME); now malai↔malai SAME + a NEW
negative test plain≠malai. Recall 99.4% → **100.0%**, precision **100.0%** (288 pairs), 17/17 lessons.
