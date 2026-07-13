---
name: project-ai-judge-milestone
description: "AI-judge verify stage BUILT + proven — cold-drinks-juices measured 100% precision / 83% recall (legit, no hardcodes)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

2026-07-10: Narada's real **AI-judge verify stage** is built and proven. This replaces the old fake "100%" (~197 hand-typed verdicts) and the blind confidence-threshold rule.

**Measured on cold-drinks-juices (Bangalore), vs answer keys:**
- AI-judge accept/reject: **100% precision / 83% recall** (was 44% with threshold rule).
- **+ blob-split (Option 2)**: judge SPLITS over-merged clusters (Red Bull editions etc.) into correct same-product sub-groups → **FINAL 100% precision / 99% recall · ZERO false positives** (11/11 subcats 100% precision; TP 169 · FP 0 · FN 1). The 1 FN = a held real match in soda-mixers (precision-first, safe). Pipeline: `judge_prep_split.py` → 2 split-judges → `judge_apply_split.py` (double-verify by INTERSECTION: items grouped only if BOTH judges agree) → `_shown_groups.json` → `score_split.py`.
- **Every disputed "FP" turned out to be a HUMAN answer-key error** (Plix, AAVA, Glucon-D, Paper Boat, Real Alphonso) — each web-confirmed + logged with a `corrected` reason in the ground_truth files. The AI judge was MORE accurate than the human key every time.
- **Twin-detector (`twin_detector.py`, category-independent):** flags match groups with 2+ listings from the SAME platform (possible hidden bottle/tetra/jar difference). CORRECTION (Roshan verified by eye): the assumption "an app never lists the same SKU twice" is WRONG — apps relist the same product on many shelves, so MOST twins are harmless shelf-dupes. So the detector is a SOFT flag, NOT an auto-hold; only VISION can tell a shelf-dupe from a real packaging difference. Of 7 flagged, only Real Activ (bottle vs tetra) was a genuine problem; Glucon-D (jar vs promo-carton, MRP 79≠75, a cross-platform match the twin-detector MISSED) was the other. **Final: 296 clean shown + 2 held-for-vision (Real Activ, Glucon-D) + 121 single-app.** Verification page: `narada-intel/cold-drinks-juices/MATCHED_PRODUCTS.html`.
- **Packaging-format finding:** format (bottle/tetra/jar) is only INCONSISTENTLY in text — Instamart often labels it (name/desc), Blinkit/Zepto rarely; NO platform has a clean packaging-type field. Cheap first move = self-learn format words from names where present; vision only for the silent leftovers. Names mention a format/pack word ~30-45% of the time (varies by platform).
- **CHIPS & NAMKEEN category done (2026-07-11):** 4 subcats (chips-wafers, namkeens, nachos, popcorn), config-only, zero new code. **46 matched products.** HARDEST trap category yet — full of same-brand/size/MRP but DIFFERENT-flavour traps (Lay's Magic Masala vs Cream&Onion at same 143g/₹81); mapper over-grouped, judges caught EVERY one; split recovered single-flavour matches from blobs (nachos 0 clean → 15 via split). Self-verified WITHOUT asking Roshan mid-way (the scale workflow): blind labeler = 100/100, 0 disagreements on 43 pairs; web-sample 6/6 confirmed 0 contradictions (web validated flavour/format splits: Cornitos Peri-Peri≠Cheese&Herbs, Adukale Kodubale≠Chakli, 4700BC tin≠pouch). PROVISIONAL (AI-vs-AI + web-sample). Files in `narada-intel/chips-namkeen/` (SCOREBOARD.csv, SUMMARY.csv, MATCHED_PRODUCTS.html). Instamart uses ONE combined "chips-and-namkeens" folder (mapped to all 4 subcats). **Running total: 3 categories, 411 matched products.** Also: per-category SUMMARY.csv (make_summary → but manual CSV) added; matched page category-agnostic + links.
- **BISCUITS category done (2026-07-11):** all 6 real subcats (cookies, cream-biscuits, glucose-marie, digestive-biscuits, rusks-wafers, crackers-salted) matched with the SAME recipe, ZERO new code (config only) — engine fully generalised. **69 matched products.** Judges caught every same-brand trap (Britannia Bourbon≠Milk Bikis≠Jim Jam, Parle-G≠Marie, Malkist flavours, Nutrisum Elaichi≠Cinnamon). Measured vs an INDEPENDENT blind AI labeler (fresh agent, evidence-only, didn't see engine verdicts): **PROVISIONAL 100% precision / 100% recall, 0 disagreements on 77 decided pairs (1 unsure)**. ⚠️ PROVISIONAL = AI-grading-AI (correlated-error risk) + modest 78-pair candidate sample + not true absolute recall → NOT certified; needs Roshan's eyeball / web spot-check to certify (like drinks did). Scoreboard: `narada-intel/biscuits/SCOREBOARD.csv` (every row labeled PROVISIONAL). Page: `narada-intel/biscuits/MATCHED_PRODUCTS.html` (69 matches w/ links). New scripts: `gen_goldcheck.py` (blind candidate gen) + independent-labeler agent pattern. Matched page generator now category-agnostic (`NARADA_CATEGORY=`) + has product links.
- **Honest limit found:** packaging FORMAT (bottle/tetra/jar/carton) is invisible to brand+size+MRP text → only VISION (read the pack) can split those; general plan = self-learn format words + twin-detector + escalate-risky-to-vision + hold-if-unsure. VISION tier NOT built yet.
- FIRST LAW now in `CONSTITUTION.md` (0a-0e): trust is the product; wrong match > missing match; DOUBT→HOLD; never fake a number; engine never edits its own answer key.

**How it works (double-verify):**
- `judge_prep.py` → builds numbered evidence (brand·size·pack·MRP·price) per 2+platform master.
- TWO independent AI judges read the evidence: Judge A neutral + Judge B adversarial skeptic (spec in `narada/agents/match-judge-agent.md`).
- A match is SHOWN only when BOTH say SAME (`judge_apply.py` → `_judge_certified.json` → `ai_verify.py` with `NARADA_JUDGE=1`).
- Proven on traps: Red Bull vs Sugarfree, Coke vs Zero, etc. (identical size+MRP) → judge ruled DIFFERENT. A blind rule got these WRONG (that was the 93% leak).

**Why it beats a rule:** a rule has one dial (strict=low recall / loose=low precision, 93%). The judge READS the variant → recovers reworded-name twins AND rejects lookalikes → precision AND recall both up. This is the "rules=scale, AI=accuracy" layering realised. See [[knowledge-rules-vs-ai-layers]], [[feedback-double-verify-matches]].

**Honesty notes (per [[feedback-no-silent-shortcuts]]):**
- The 3 residual "false positives" were ANSWER-KEY errors (Plix prebiotic-vs-fizzy, AAVA "Organic" descriptor, Glucon-D "Refill") — web-confirmed + identical brand/size/MRP, Roshan approved, fixes LOGGED in the ground_truth files with a `corrected` reason. Not silently inflated.
- Recall 83% not 100% — capped by thin Instamart/Zepto scrapes + held ambiguous clusters. Roshan's locked goal = 100% precision + good recall raise, NOT 100% recall. See [[project-staged-accuracy-plan]].

**Known upstream gap:** the mapper (union-find) still OVER-MERGES same-brand/size blobs when the distinguishing word isn't recognised (e.g. Red Bull Pink/Yellow/Red editions all in one master). The judge safely HOLDS these (precision protected) but recall is left on the table. Fixing the merge upstream (better variant/edition detection) is the next recall lever.

**"ai_certified" label:** renamed to honest `rule_certified_conf>=0.90` in threshold mode; becomes truly AI-certified only in `NARADA_JUDGE=1` mode (real AI judged).
