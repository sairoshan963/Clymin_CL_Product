# Garuda — Deep Review & Roadmap
> Elite dual review (world-class CI Product Manager + Principal Engineer) + honest status + the climb to A+.
> Date: 2026-07-13 · Owner: Roshan · Status: prototype/demo phase.
> This is a **review & plan** document (no code was changed to produce it). Commit it so it travels (laptop-proof).

---

## 1. The verdict (two independent expert reviews agreed)

| Reviewer | Grade | One-line |
|---|---|---|
| Elite CI **Product Manager** | **C+** (product) / A– (founder discipline) / **D (proof-of-value)** | "I'd back the founder, not this product as-is." |
| **Principal Engineer** | **C−** (architecture) / B+ (thinking) | "Keep the domain logic + discipline. **Rewrite the spine.** You can mature this *design*, not this *codebase*." |

Both, run independently, reached the same conclusion: a genuinely thoughtful **prototype documented as if it were a product.** That gap is the core risk.

---

## 2. The core truth (the one thing to internalise)

**You believe matching accuracy is SOLVED and scale is the to-do. It is the opposite — accuracy is your biggest UNMEASURED risk.**

- The "100% precision" is **self-graded**: the gold set is sampled from the engine's OWN certified output; "different" test pairs are same-platform (structurally can't be a false positive); empty sets default to 100%; and the decision log even edited the answer key to agree (D-039b). Examinee writes, grades, and corrects its own exam.
- **A real false positive is live in the shown output:** `UC2_PRICE_PARITY.csv` row `CLY0000008` — 7UP Zero 330ml, Blinkit ₹199 vs Zepto ₹143 — marked **"clean."** A single can is never ₹199.
- The **"AI judge" is not code** — it's a human/Claude typing SAME/DIFFERENT into a text file (`judge_prep.py` → `judge_apply.py`). No live LLM in the matching path. The component that produced "100%" is the one that **cannot scale.**

> **Lock:** Your "AI accuracy" is a manual process wearing an automation's name, and your "100%" is a mirror, not a yardstick.

---

## 3. What's genuinely GOOD (protect these — both reviewers flagged them)

1. **The discipline** — Constitution, append-only decision log, lesson-as-test, worker→checker→verify, "hold don't guess." Rare for a solo founder. *This culture is the real moat.*
2. **The ID-card normalization** (`normalizer.py`) — brand/size/pack/flavour with provenance + confidence. Real entity-resolution craftsmanship; reusable in the real architecture.
3. **Stable `CLY` IDs** — the correct join key for time-series CI. ("You built the key and threw away the table.")

---

## 4. The kill-list (ranked — fix or die)

1. **Self-graded accuracy** → first client analyst stress-test detonates the trust you sell.
2. **No time-series / outputs overwrite** → can't answer any "since / trend / days / changed" question — half of what a CI buyer wants. The product's value is the *delta*.
3. **Human-in-a-textfile judge** → O(humans); doesn't survive thousands of SKUs.
4. **Exact-match blocking `(qty, pack)`** → loses recall (750≠749) AND explodes to billions of comparisons at scale.
5. **`master_catalog.json` clobber** (no lock, "parallel" model) → duplicate/lost CLY ids = permanent identity corruption poisoning every time-series join.
6. **Low insight density** → UC5 found zero fake-discounts; UC10 whitespace = clichés; half of UC1 = "hold/uncontested."
7. **Data feed you don't control** → scrape depth corrupts share-of-shelf; can't separate true OOS from "not scraped."

---

## 5. Current bug status (re-verified 2026-07-13)

### ✅ Fixed this cycle (good work — 8 items)
- Deleted dead files: `usecase_pricebench.py`, `usecases.py`, `ai_recover.py`, `verify_gate.py` (killed 3 P0s).
- Subprocess returncode now checked (`normalize_part2.py:26`, `flavour_apply.py:74`) — no more crash-as-success.
- `CITY` now resolves from a pincode→city map (default "Unknown"), not hardcoded "Bangalore".
- Verdict thresholds moved to config `_T[...]` (uc2/uc5).
- Broken `recall_recover_apply` moved to `_deprecated/`.
- `recall_recover_prep` NameError (gsize/csize) gone.
- Brand-alias enforcement made consistent (all warn).
- Two UC1s clarified (uc1_segmented = "all-data" path).

### 🔴 Still open (the ones that matter)
- **Instamart 4× duplication** — `subcategories.py:72-75` still points all 4 chip subcats at `"chips-and-namkeens"`; data still shows 62 IDs × 4. (`_classify_chips_wafers.py` is unwired + uses a stale scratchpad path + hand-typed verdicts → does NOT fix it.)
- **`veda.py:34` silent collapse** — still `except: return default`; a broken config silently reverts vocab and prints success.
- **Missing stock → OOS** — `instamart_extractor.py:74`, `zepto_extractor.py:89` still coerce missing→False.
- **3-way price rounding** — extractors round/truncate/drop-nanos differently.
- **`twin_detector.py`** — still only prints; never writes `_flagged_twins.json` → twins shown as clean.
- **Self-graded metric** — `gen_goldcheck` improved (blind + shows weight) but still samples engine's own output; no independent yardstick.

---

## 6. The independent truth-check (no barcode, no Akash needed)

**Verified:** barcode/EAN/GTIN = 0 files, FSSAI = 0 files in the raw scrape. They are NOT on the platform. Akash task dropped.

**You don't need them.** Principle: *verify a match with any clue the matcher did NOT use.* The matcher uses **name + size + brand.** The independent clues you ALREADY have in the data:
- 📸 **Product image** (`image_url`) — the matcher is blind to it.
- ⚖️ **`net_weight_g`** — extracted but the matcher ignores it.
- 🏭 **manufacturer** — corroborating.
- 👁️ **your own eyeball** on a small sample.

These form a REAL, dependency-free yardstick you can build today. (FSSAI via detail-page = nice-to-have later, not a blocker.)

---

## 7. Immediate actions (solo, this week — nothing depends on anyone)

1. **Build the honest check** — pull ~30 "matched" pairs, judge same/different yourself using picture + net-weight, get a REAL accuracy number (a yardstick, not a mirror).
2. **Fix the 7UP ₹199 false positive** — stop bad prices slipping through as "clean."
3. **Freeze scope** — no new categories/use-cases; go deep on ONE.
4. **Save each day's data (append-only)** — before pulling a second date; never overwrite. This is the foundation retrofit that's cheapest to do NOW.
5. **Kill "100%" in the Yash demo** — say the honest version; show the held-back pile as integrity proof.
6. Then: `veda` fail-loud on broken config; stop marking missing-stock as OOS.

**First thing today:** the 30-pair honest check. One afternoon → your real accuracy number.

---

## 8. Before → After (if you do the immediate list)

| Dimension | Now 🔴 | After 🟢 |
|---|---|---|
| Honesty of claims | 3 | 8 |
| Real (measured) accuracy | 1 | 6 |
| Demo-readiness (Yash) | 5 | 8 |
| Insight value | 4 | 5 |
| Product-ready (sellable) | 2 | 3–4 |
| Scale-ready (millions) | 2 | 3 |
| **Overall grade** | **C− / C** | **B− / B** |

The immediate list is the highest-ROI work: biggest trust-gain for least effort, right before the Yash moment. But **B = great demo, not shipped product.**

---

## 9. The climb to A+ (the honest journey)

### The 6 big rocks that separate B from A+
1. **Provable accuracy that's AUTOMATIC** — a real LLM adjudicator in the live path, measured against independent truth (image/weight now), high & honest (~97%+), stays high as data grows. *#1 rock.*
2. **Memory over time** — append-only history; answer "since / trend / days / changed."
3. **Built for millions** — embedding/LSH blocking (not exact-match), a learned scorer, a real DB, DAG orchestration with locking.
4. **A real dashboard** — brand logs in, sees THEIR view + alerts. Not CSVs.
5. **Every row worth money** — decisions, not "hold/uncontested."
6. **A moat + a paying customer** — a pilot brand that renews; accumulated corrections + trust brand + coverage flywheel.

### The ladder
| Grade | What it is | Roughly |
|---|---|---|
| C (now) | Impressive demo, can't be trusted | today |
| B | Honest, trustworthy demo | ~1 week (immediate list) |
| A− | Real product: 1 category, 1 city, daily, provably accurate, in a dashboard | ~3–5 months |
| A | Many cities, a paying pilot brand | ~6–9 months |
| A+ | Millions of SKUs, automatic accuracy, a moat, brands paying & renewing | ~9–15 months |

**The gate:** rocks #1–#3 are one thing — make accuracy REAL + AUTOMATIC, stored over TIME, at SCALE. That's the spine rewrite. Then #4–#6 follow.

### Target architecture (for the rewrite, when the time comes)
- Ingestion → raw, immutable, **dated** landing (never coerce missing→a value).
- Normalize → typed ID-card (keep the current one; it's good) + provenance.
- Blocking → coarse size-band + brand + name-**embedding ANN/LSH** (kill exact-match).
- Matching → one **learned/weighted scorer** (features → calibrated score + threshold), union-find above threshold.
- Adjudication → **live multimodal LLM** on the ambiguous band only, structured verdict, logged.
- Storage → **append-only `price_facts` (cly_id × platform × pincode × timestamp)** + SCD master_catalog.
- Eval → independent gold set (image/weight/barcode-later) + blind adversarial pairs + held-out set + confidence intervals; block pipeline on precision regression.
- Orchestration → real DAG with file locking on shared state.

---

## 10. Naming (parked exploration)

- Considering renaming **Garuda**. Key rule: **internal engine codename ≠ public customer brand.**
  - *Internal codename* (only you/repo see it): can be anything cool/mythological — **Garuda / Sanjaya / Sarathi** all fine; trademark/crowding irrelevant.
  - *Public brand* (invoice/deck/domain): must be ownable & unique — check before committing.
- Web-checked: **Netra, Roshni, Antara, Mirador, Truora, Garuda, Delta** = crowded/taken (avoid for the *public* brand). **Verdikt, Kasauti, Sampati, Yathartha, Nirnay** = rarer/ownable.
- Decide public brand later; use any codename you like now.

---

## 11. Will the PM changes BREAK the working system? + safe sequence

Honest headline: **the PM changes are the LOWEST-risk of all three reviews** — because most of them **aren't code at all** (decisions, framing, targeting). You can't break a codebase by choosing a buyer or freezing scope.

### PM changes by blast radius
| PM recommendation | Touches code? | Breaks system? | Why |
|---|---|---|---|
| Freeze scope (1 category deep) | ❌ decision | 🟢 None | Stop *adding*; existing code untouched. |
| Pick the ONE buyer (challenger FMCG brand) | ❌ strategy | 🟢 None | Targeting decision. |
| Kill "100%" in the demo | ❌ how you talk | 🟢 None | Change words to Yash, not the engine. |
| Data-dependency caveat (scrape depth ⇒ share-of-shelf/OOS) | ❌ a caveat | 🟢 None | Label the limit; caution, not code. |
| Honest accuracy number (independent gold set) | 🟡 new eval | 🟢 None functional | Eval only; engine unchanged; only the *number* changes. |
| Brand-filtered dashboard + alerts | ✅ new surface | 🟢 None | Additive view *reading* existing outputs; pipeline untouched. |
| Raise insight density (hide "hold/uncontested" noise) | ✅ presentation filter | 🟢 Low | Filter the *shown* set; additive. |
| Fix the 7UP ₹199 false positive | ✅ targeted fix | 🟡 Careful | Root-cause why it slipped through so you don't hide good rows too. |
| Time-series / append-only history | ✅ storage | 🟡 Biggest one | Every downstream reads `mapped.json`. Safe if additive (dated copies alongside, migrate readers one at a time). |

### Two kinds of "break" (same rule)
- **Real break** = a working thing stops → only the 7UP fix (if sloppy) and the history retrofit (if you rip out `mapped.json` before readers migrate). Both avoidable.
- **Truth break** (intentional wins): the "100%" drops to the real number; the "14 categories" story shrinks to focused depth. Honesty + focus, not damage.

**Key difference from the engineer/agent reviews:** those touched the core matching + eval *spine* (higher risk). The PM changes are mostly *around* the engine — decisions, a dashboard, framing, filtering. Lower blast radius.

### Safe sequence
1. **Decisions first (zero risk, today):** freeze scope · pick the buyer · rewrite the demo line (drop "100%").
2. **Independent gold set** — measure the real number (eval only).
3. **Fix the 7UP FP** — root-cause + add a `lessons_test` assertion so it can't return.
4. **Append-only history — additive** — dated snapshots *alongside* the current overwrite; keep `mapped.json` working; migrate UC readers one by one; remove the overwrite only once all readers point at the dated store.
5. **Insight-density filter** — hide noise in the *shown* view (keep raw).
6. **Dashboard last** — a new surface over the now-honest, now-historical data.

> **Golden rule (all three reviews):** additive alongside → compare → switch. Never remove the working path until the replacement beats it on the gold set.

---

## The bottom line
Talented baby with world-class instincts + rare honesty — who mistook the hardest, most-unfinished problem (provable automated accuracy at scale) for the finished one. Pour the real foundation (honest measurement → history → automation), climb one rung at a time, and the discipline you already have makes this a real company.
