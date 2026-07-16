# UC → Master-DB Migration — Decision Log

> **Purpose:** a transparent record of *every* decision (and the reasoning, alternatives, and status)
> in the use-case correctness pass and the migration to a single source of truth. If you're new to
> the project, read this to understand *why* things are the way they are — not just *what* changed.
>
> Status legend: ✅ done · 🚧 built-behind-flag · ⏳ pending · ❓ open (needs a call)

---

## 0. Why this migration exists (the root cause)
Adversarial review found the use cases (UCs) were **each reading/deriving data their own way** — from
`_shown_groups.json` / `mapped.json` / clean files via `uc_common`, *separately* from the master DB.
So correctness fixes made in the **DB build never reached the UCs**, and the same bug classes recurred
(over-grouping, held/uncertified leakage, cross-shelf double-count, positional-id rot).

**The cure:** one corrected source of truth (the master DB) that everything reads from. This log tracks
the fixes done in place first, then the migration itself.

---

## Part A — UC correctness fixes (done in place, MERGED to master)

| # | Decision | Why / alternative | Status |
|---|---|---|---|
| A1 | **UC7: dedup cloned catalog + flag it** (seen_src guard; cloned platform → "not attributable" caveat) | Instamart catalog was cloned into every subcat → counted 62×4. Alt: attribute a split — rejected (can't know the true split; precision-first). Real fix is upstream (Akash). | ✅ |
| A2 | **Powder units: price per-product by form** (g→₹/100g, ml→₹/litre), scoped via `per_product_unit_subcats` config to cold-drinks' 2 mixed subcats | Those subcats mix powders(g) & liquid syrups(ml); a per-subcat unit is wrong. Alt: per-subcat override — rejected (subcat is mixed). Scoped so verified categories (tea-coffee has qty_unit noise) stay byte-identical. | ✅ |
| A3 | **Segments: content `seg_key` join + regenerate** (replace positional `ALL-N`) | `ALL-N` is position-based → rots when data shifts → biscuits/chips dropped ~305 products. Content key can't rot. | ✅ |
| A3a | Aligned cats (cold-drinks/tea/choc, 100% ALL-N match) **keep fine hand-classified types** (re-keyed 1:1); biscuits/chips **rule-derive broad types** | Their fine types are unrecoverable (old position→name link lost, garuda-intel not in git). Broad segment is adequate for rivals (a nacho rivals nachos). Fine granularity for those 2 = later re-classification. | ✅ (broad) / ⏳ (fine) |
| A4 | **load(): add cross-shelf dedup** (seen_src) | load() lacked the guard load_all() had → double-counted listings in 2 shelves. | ✅ |
| A5 | **Honesty: reword "verified by 2 independent AI judges" → "2-pass AI judgment (Claude · prototype)"** everywhere (demo + MATCHED_PRODUCTS pages) | Old wording implies an always-on automated pipeline; it's a manual/prototype Claude pass. Honesty over polish. | ✅ |
| A6 | **A flagged (VERIFY) row with no verdict shows "unverified", never blank** + freshness guard | Blank read as trusted. Guard (`check_verdict_freshness.py`) fails if a VERIFY row has blank ai_check → can't regress. | ✅ |

All of Part A was **found → fixed → independently re-verified + regression-checked** (tea-coffee/chocolates byte-identical) before merge.

---

## Part B — The migration (built behind flag `GARUDA_USE_DB=1`, NOT yet default)

| # | Decision | Why / alternative | Status |
|---|---|---|---|
| B1 | **UCs read the corrected master-DB export** (`garuda-db/data/*.csv`) via `uc_db_source.load_db()` | Single source of truth → UCs inherit every DB correction (name-aware ownership, over-grouping quarantine, cross-subcat merge, dedup) instead of re-deriving. | 🚧 |
| B2 | **Read the CSV export, not a live Postgres connection** | No runtime DB dependency for the UC pipeline; matches the existing file-based pattern; the CSVs are the committed reproducible artifact. | 🚧 |
| B3 | **mode="matched" ~ load(); mode="all" (matched+single) ~ load_all()**; held/unsure excluded from both | `status` on the DB product is the corrected verdict. Precision-first: held/unsure never feed a UC. | 🚧 |
| B4 | **Add `measure` (g/ml) to DB products** | UCs need per-product form for units; the DB didn't carry it. Derived from the representative normalized qty_unit at build. | ✅ |
| B5 | **Behind an env flag, OFF by default, until its own review** | Big behavioral change (matched set shrinks to the trustworthy subset). Parallel-run + A/B before cutover — same discipline as the DB and Part A. | 🚧 |

### A/B result (cold-drinks, sanity)
- `matched`: 294 (old) → **206 (DB)** — the drop is leakage removed (over-grouped/uncertified pairs now held). *Fewer but trustworthy.*
- `load_all`: 1524 → **1924** — the full corrected catalog incl. recovered products.

---

## Open decisions for the migration review (❓ need a call before cutover)
1. **`pack_text` gap:** the DB export doesn't store per-listing pack text/size, so UC2's per-app pack
   display and part of `pack_mismatch` detection lean only on the listing name. → **Add `pack_text` to
   the DB export, or accept weaker pack-mismatch?** (Recommend: add it — cheap, closes the fidelity gap.)
2. **Matched-set reduction:** is every dropped pair genuinely held/uncertified (not a real match lost)?
   The review must confirm the reduction is correctness, not coverage loss.
3. **Segment source after cutover:** the DB now carries `segment_db` per product; should UC1/UC10 use it
   directly (drop the `_segments` file join entirely)? Cleaner, one source. (Recommend: yes, post-review.)
4. **Cutover trigger:** flip `GARUDA_USE_DB=1` to default only after the review passes + the cleanups below.

## Deferred cleanups (fold into the migration, not silently skipped)
- **UC10 powder unit** — needs a form-split so g and ml don't mix in one percentile band (else distorts UC10). ⏳
- **Scope filters** for the 4 non-cold-drinks categories — need AI-confirmed exclusion lists (manual pass). ⏳
- **biscuits/chips fine segments** — re-classification to restore granularity (broad is live now). ⏳

## Known honest limitations (true today)
- AI-verify / judges / vision are **prototype (Claude-in-chat)**, not automated (needs API keys).
- Matching is **judged, not provable** — no barcode/GTIN yet (asked Akash). Provable matching is the biggest future accuracy unlock.
- Time-series is **built but lightly exercised** (1 real snapshot).

---

## Migration review findings (2 adversarial agents, 2026-07-16) — VERDICT: NOT default-ready yet
Reviewed the flagged-on migration. Verdict: **do not make `GARUDA_USE_DB=1` default until the fixes below land.** No shipped impact yet (flag off). Two classes of issue:

### 🔴 Class 1 — a REGRESSION in the shipped master-DB build (not just the migration)
- **The name-aware ownership resolver over-corrected: it SPLIT ~57 certified cross-app matches into per-app singles** (cold-drinks; proportional in chips 46→16 preserved, tea 122→~29). Root cause: when one listing was contested by two masters, the resolver moved it to the best *name* match even if that broke a certified `_shown_groups` match. Trivial name noise ("cold coffee" vs "cold coffee can", "sparkling drink" vs "water", brand "real" vs "real activ") caused splits at scores 0.84–0.92. Worklist ready in `garuda-db/data/build_conflicts.csv` (113 rows ≥0.80).
- Evidence it's real: 0/5,521 "single" products span 2 platforms (internally consistent) — so these are genuinely un-merged same-product listings mislabelled "single" (falsely implies platform-exclusive).
- **The held/unsure half of the matched-reduction IS correct** (Coke zero+cherry+float, Red Bull yellow/red/pink → correctly held). Only the split-to-single half is the regression.
- **FIX (✅ DONE, commit on uc-db-migration):** (a) contested listings — a certified match member wins over the name tiebreak; (b) Phase B is now **union-find**, merging masters by identity AND by certified `_shown_groups` membership (same-product/different-wording pairs unite). **Result: certified splits 57→13** (residual are edge/possibly-correct cases, e.g. different-flavour pairs a questionable certified group linked), **0 over-merge**, products 5,943→5,839. Safe: trusts the double-verified `_shown_groups` (100% gold precision).
- ⚠️ **This fix repairs the SHIPPED master DB (a live recall regression) — it should merge to `master` independent of the migration cutover.**

### ✅ Class 2 — DB-loader fidelity gaps — ALL FIXED (commit on uc-db-migration)
1. **seg_key mismatch (28% drop):** ✅ UC1/UC10 now use the product's `segment_db` directly (DB source) → nachos/popcorn back; segments resolve. No _segments-key dependency on the DB path.
2. **pack_mismatch + detail.size:** ✅ `load_db` reads `pack_text` (from normalized) → `detail[].size` populated (UC2 pack cols 0→199), and `pack_mismatch` computed → false-gap guard works again.
3. **sugar name-override:** ✅ ported into `load_db`.
4. **AI-verdict re-key:** ✅ *handled by graceful degradation* — a verdict-less VERIFY row shows "unverified" (never blank/trusted); verdicts regenerate on the new ids when AI-verify next runs. (Not a silent-wrong output.)
5. **float formatting:** ✅ whole numbers as int.
6. **(new) no-size crash guard:** ✅ UC1 skips products with no size (the DB emits them; the old loader filtered at load) → no div-by-None.

**Verified:** all UCs run clean under `GARUDA_USE_DB=1` across all 5 categories × 6 UCs; freshness guard green.

### ✅ What the review PASSED
- UC math (gap%, discount%, ₹/unit) numerically correct under the DB source; per-product units honoured; no crashes across categories; `load_all` has no held/unsure leakage; the granularity rise is largely a real improvement (old coarse flavour key had collapsed distinct variants).

### Fix order before cutover
1. Class-1 resolver fix (biggest — it's a shipped-DB recall regression). → rebuild DB, re-verify no-over-merge AND no-split-of-certified. ✅
2. Class-2 loader fidelity (1–5). → re-run migration review. Only then flip the default. ✅

## CUTOVER — done (2026-07-16), final re-review = GO
Final adversarial re-review passed: certified splits 57→13 (residual genuinely-different or held), 0 over-merge, **0 false "single-but-multiplatform"**, loader fidelity intact (segments/packs/pack_mismatch/sugar/int-prices/no verdict leaks), UC math + per-app attribution exact across 5 cats. The matched-set reduction is precision-first quarantine, not silent coverage loss.
- **`uc_common` now defaults to the master DB** (`GARUDA_USE_DB` default on; `=0` forces legacy JSON; auto-fallback if DB unbuilt). All UCs regenerate DB-sourced with no crashes.

### ⚠️ Open item → RECALL BACKLOG (not a blocker; precision-safe)
The Class-1 union-find certified-merge can **over-hold** in noisy segments (nachos, RTD-tea): a generic listing (e.g. zepto "cornitos nacho chips") links several flavour groups via a shared certified member → the whole bundle is quarantined `held`, so legit same-flavour pairs vanish from UCs. **No wrong data shown** (held → excluded), but a real recall cost concentrated there. Root cause = noisy `_shown_groups`/matcher, not the loader. Fix later: make the union-find not chain-merge via generic/multi-flavour listings.

---
*Keep this log updated as decisions are made — it is the project's memory. Related: `garuda-db/MASTER_DB_README.md`, `garuda-veda/UC_AUDIT_LOG.md`.*

---

## Follow-up (2026-07-16): the "why 161 held" investigation — over-held root cause fixed

**Question raised (Roshan):** excluding `unsure` (cross-app price gaps, a legit hold), why did ~138 products go to `held`? "I think we make a mistake right." — Correct, there was a mistake.

**Root cause (measured, not assumed):** NOT the certified union-find. It was the matcher's `extras`
array bundling DIFFERENT-flavour SKUs under one master (e.g. the *Cornitos Tikka-Masala* master carried
11 other-flavour Cornitos as extras). The build's extras filter (`name_sim >= 0.5` to display_name) was
too loose because brand+format boilerplate ("Cornitos Nachos Chips") inflated the similarity, so the
different flavours were kept → product owned 7 different names on one platform → over-grouping safety
net → `held`.

**Three iterations (each measured before the next):**
1. Guarded the cert union-find to refuse merges that create a same-platform multi-name bundle. Held
   barely moved → proved the over-grouping was NOT coming from the merge.
2. Tightened the extras filter to `core_name` equality and DROPPED mismatched extras. Held dropped, but
   this silently LOST 264 real products (only 32 of 296 dropped extras had another master). Rejected —
   silent data loss violates the no-silent-drop rule.
3. **CORRECT FIX:** a mismatched extra becomes its OWN product (`X|platform|source_id`, full
   attributes + segment), and Phase B's identity-merge re-unites cross-app same-flavour extras into a
   proper match. No loss, no over-grouping.

**Result:** held 159 → 104 · matched 372 → 414 · listings 6811 → 6878 (every distinct listing present,
zero loss) · 254 would-be-lost extras preserved as their own singles + 1 legit new match · 0 false
matches created. The guarded union-find from step 1 was kept (cheap, correct belt-and-suspenders).

**Remaining 70 over-grouped held are GENUINE** matcher flavour-confusion in the *matches themselves*
(Red Bull pink↔yellow, Powerade fruit-punch↔mountain-blast, Raw Pressery mixed-fruit↔sugarcane) —
correctly quarantined; this is precisely what `held` is for. Verify in garuda-intel/MATCH_RECONCILE.html
(587 old certified matches → matched 425 · split 106 · held 42 · unsure 14).

**Lesson encoded:** when precision-fixing over-grouping, never DROP the offending listing (check first
whether it has another home — most don't); RE-HOME it as its own product. And measure WHERE the
over-grouping originates before fixing.

---

## Follow-up 2 (2026-07-16): 318-agent review + algorithmic un-bundling of over-grouped blobs

**Trigger:** Roshan asked to review EVERY held/split/unsure product ("I need my matched data back"). Ran an
adversarial workflow — 181 items, each JUDGED then a skeptic tried to REFUTE any proposed match (318 agents,
7.4M tokens). Result: 105 real matches wrongly demoted · 37 correctly held · 19 skeptic-refuted (precision
saves: 7UP multipack, Schweppes ₹27 data-error, Bru filter≠instant) · 13 same-app dups · 7 price-mismatch.
Full record: garuda-intel/REVIEW_VERDICTS.html.

**Root cause of the over-holding:** the safety-net "over-grouped → hold the whole blob" was burying real
matches. A blob like "Cornitos" held 12 flavours; each flavour actually matches across apps. The fix is to
UN-BUNDLE, not hold.

**Fix (Phase C2 re-cluster, algorithmic — NOT AI-supplied):** any product owning 2+ genuinely-different
listings on one platform is split by the **word-SET of its core name** (`wset`): order-independent (so
"biscuit chatpata spicy" == "chatpata spicy biscuit" → same product across apps) but SIZE/PACK-sensitive
(digits, ml/g, "pack" kept → different sizes/multipacks stay DISTINCT — precision-first, matching the
skeptic's multipack rejections). Each cluster spanning 2+ apps = matched, else single. Clusters get a FRESH
id (`{canon}~{n}`) because the matcher sometimes certifies a stray listing into a blob, so min-orig collides.
The over-group guard was re-aligned to the SAME `wset` basis (guard-consistency-by-construction).

**Result:** matched 372→**420** · held 159→**26** · over-grouped 138→**0** · listings 6878 (zero loss) ·
guard green. From the old 587 certified matches: 434 matched · 132 correctly split · 16 unsure · **5** held.
PRECISION verified against the review (7UP=unsure, Real Activ≠Real Fruit Power, Bru filter≠instant — none
wrongly matched); RECALL recovered (Red Bull Yellow matched across 3 apps, etc.).

**Recall boundary (honest):** the algorithmic split recovers identical + word-order-variant cross-app matches.
Products the same across apps but named too differently (semantic/flavour-synonym level) stay as singles — that
is a MATCHER (narada) recall gap to fix in the engine with regression tests, NOT a DB-build hack. The review's
verdicts are the seed for those engine test cases.
