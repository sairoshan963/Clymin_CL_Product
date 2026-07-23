# Garuda · Rival Engine — IMPROVEMENTS BACKLOG (for scale / new location)

**Decision (2026-07-23, Roshan):** for the POC we run **our current strict rules ONLY** — we do NOT
loosen a rule, add a segment facet, or change bucketing mid-POC. Every idea below is REAL and worth
doing, but each is DEFERRED to the scale / new-location phase so the POC output stays simple and the
rules stay frozen while we prove the pipeline on Bangalore-560001 data.

**How the POC stays honest without these fixes:** the **Review Agent (stage 6)** already SURFACES the
cases these fixes would repair (e.g. it flags a questionable "only you"). So nothing is silently
over-claimed — it is flagged, documented here, and scheduled. GREEN ≠ CLEAN; the flags are the caveat.

**Owner legend:** 🟢 Roshan (rival rule/config) · 🟠 Yash (segmentation / business judgment) ·
🔴 Engine (mapping-engine branch — PROTECTED, rival must not edit) · 💡 quick win.

---

## The "only you" claim — over-strict rules produce false singles

### IMP-1 · Enforce "single must be earned" for the PACK near-miss  🟢
- **Problem (measured, cookies):** `Britannia Good Day Cashew Cookies 83g ×2 (₹36)` is labelled
  **"only you"**, yet `Sunfeast Mom's Magic Cashew & Almond 88g ×1 (₹30)` sits on the same shelf —
  same type/flavour/form, size 83≈88 in band, DIFFERENT brand. It is blocked from being a rival ONLY
  because pack is `2` vs `1`. Calling it "only you" is a false claim.
- **Root:** `_slot_size` requires `pack_count` EXACT; a would-be-uncontested product with a
  same-slot-except-pack different-brand peer is still bucketed `uncontested`.
- **Fix (zero rule change — just stop over-claiming):** if a would-be `uncontested` product has a
  same-slot-except-pack (diff brand, same type/flavour/sugar/form, size in band) peer → bucket = HELD,
  never `uncontested`. Mirrors the existing `cross-tier-only` pattern (a peer blocked by ONE gate ⇒
  not "only you").
- **Why deferred, not now:** adds a new bucket → ripples to gate G7, dashboard `held`, review page,
  stage 6. Do it once, cleanly, before scale. Review agent flags these in the meantime.

### IMP-2 · Multipack pairing — per-unit compare, retail vs bulk tiers  🟢
- **Idea:** loosen strict pack-exact so a small value-pack rivals a single of the same per-unit size:
  treat **×1–×3 = one "retail" tier** (rival each other on per-unit size), **×6+ = "bulk"** (separate).
- **Why:** a 2-pack of Good Day IS a rival to a single Mom's Magic; a 12-pack party box is not.
- **Care:** this is the "loosen a strict rule" move — safe ONLY here because strict pack is *hiding*
  real rivals (opposite of the form-gate trap, where strict was correct). Validate per shelf.
- Supersedes IMP-1 if adopted (IMP-1 is the conservative interim; IMP-2 is the fuller fix).

### IMP-3 · Size-band width review  🟢🟠
- **Problem (cookies):** `Haldiram's Heaven Kaju 150g` is "only you"; real peer `Baked Creations
  Nutty Cashew 180g` is **1.20×** — just outside the ±15% band. Band is data-derived (stage 3.5),
  clamped [0.10, 0.20].
- **Options:** widen the clamp toward ±20%, or hold near-band peers (1.15–1.30×) instead of claiming
  "only you". Decide per shelf; a wider band means looser rivals, so measure.

---

## Missing SEGMENT facets — different needs shown as rivals (Yash-gated)

### IMP-4 · Functional / health segment facet  🟠
- **Problem (cookies):** `Protein Chef High-Protein Oats ₹99` shown rivalling `Parle Hide & Seek
  Milano ₹29` — a fitness product vs a mass indulgence cookie (3.4× price). Also gluten-free,
  sugar-free, keto, "no maida".
- **Fix:** add a `functional` facet (protein / gluten-free / sugar-free / millet-health) so functional
  cookies form their own competitive pool, not matched to mainstream indulgence.
- Segmentation = business judgment → **Yash** defines the boundary.

### IMP-5 · Occasion facet (gift / hamper / festive assortment)  🟠
- **Problem (cookies):** cross-tier match `Right Shift Ragi 0%-Maida cookie` vs `Baker's Dozen
  Sweet Celebration Hamper Gift Pack` (4.15×) — everyday health cookie vs a festive gift assortment.
- **Fix:** an `occasion` facet (everyday vs gift/festive) to exclude hampers from the everyday pool.

### IMP-6 · Price TIER as an attribute (not just a ratio)  🟠
- **Problem:** `price_ratio = 3.5×` as the same-tier ceiling lets a ₹29 mass cookie and a ₹99 premium
  cookie count as same-tier rivals. A >~2× gap almost always = a different segment (mass vs premium).
- **Fix:** tighten same-tier ratio (~2×), OR — better — implement TIER as a proper stage-2 ATTRIBUTE
  (mass / premium / super-premium) rather than a raw ratio. This is the tier-attribute plan; it is
  **Yash-gated** and belongs in stage 2. See the tiering discussion / `tiers_*.json` draft.

---

## Form vocabulary & CLIP reliability (rival harness)

### IMP-7 · Add a `jar` form (cookies)  💡🟢
- **Problem:** ~10 cookie SKUs come in rigid clear-plastic **jars / tubs / dip-cups** (Cookie Man
  jars, Lotus Biscoff & Go, Nova cookie-coins). They fit none of pouch/box/tin, so vision correctly
  returned `unsure` → they sit in HELD. Multiple vision agents flagged this INDEPENDENTLY.
- **Fix:** add `jar` to `forms_cookies.json` (+ photo phrases), re-run vision for the ~10 held.
- Low risk (vocab add, not a rule change) — a quick win, can be done anytime Roshan says.

### IMP-8 · Brand-normalization inconsistency  🔴 ENGINE
- **Problem (measured):** the SAME product line gets DIFFERENT `norm_brand` across listings —
  `Good Day` → `britannia` / `britannia good day` / `britannia good day chunkies`; `Dark Fantasy` →
  `sunfeast` / `sunfeast dark fantasy`. Effects: (a) a product shown as its OWN rival, (b) stage-3
  grouping splits one product into two, (c) a real competitor hidden under a different brand slot.
- **Root:** `norm_brand` is INHERITED from the engine's `normalized.json` (rival reads it in stage 1,
  never computes it). **Rival must NOT patch this** (mapping-engine files are protected).
- **Action:** log for the mapping-engine branch; the rival engine SURFACED an engine bug (the system
  working — a consumer finds what the producer cannot see). Fix at the brand-normalizer, upstream.

### IMP-9 · Auto-distrust CLIP when control-agreement is low  🟢
- **Signal already exists:** stage 2 prints `photo agreed with text : X%` for shelves that have
  text-form controls. On the Phase-1 batch: **noodles 56%**, chocolates 88%, milk 87%. Cookies had
  **0** text controls, so its CLIP failure (~71% by eye) was invisible to that number.
- **Fix:** wire a guard — if control-agreement < ~90%, auto-set `trust_clip_form=false` (or flag RED)
  so a weak-CLIP shelf is caught by the number, not by eyeballing each shelf.

### IMP-10 · Seeded controls for no-text-form shelves  🟢
- **Problem:** cookies has 0 text-stated forms, so `stage2_vision.py ingest` ran UNGATED (control
  accuracy 0/0). We validated by hand instead (8/8 by eye + 8/8 batch spot-check).
- **Fix:** let `prep()` load an optional `garuda-rival-veda/form_controls_<sub>.json` (hand-verified
  {platform_sourceid: form}) so the accuracy gate has an answer key even when the text doesn't.

---

## Surfaced by the Phase-1 5-shelf AI reviews (2026-07-23) — verified

### IMP-8 (UPDATE) · brand-norm self-rivals are PERVASIVE and #1  🔴 ENGINE
The Phase-1 AI reviews confirm this is the single biggest, most Yash-visible defect, on EVERY shelf:
chips **Bingo** split across 4 slots (`bingo` / `bingo!` / `bingo mad angles` / `bingo tedhe medhe`) →
~22 self-rival pairs; noodles **Maggi** rivals Maggi; milk **Nestle a+** (brand `nestle` vs `nestle a+`);
tea **Red Label / Taj Mahal**; cookies **Good Day / Dark Fantasy**. A product shown rivalling itself is the
worst look in front of a client. G3 misses it because the brand STRINGS differ. **Prioritise this engine fix.**
(Rival must not patch — a fuzzy brand-core guard in the consumer would violate fix-root-not-symptom.)

### IMP-11 · Size stored inconsistently: per-UNIT vs pack-TOTAL  🔴 ENGINE/DATA
noodles: the SAME Maggi 2-pack appears both as `140g ×1` (pack-total → falsely "only you") and `70g ×2`
(per-unit → matched). The size field (`qty_ml_or_g`, inherited from the engine's normalized.json) is not a
consistent basis, so the size band can't align true competitors. Fix upstream: normalise `qty` to per-UNIT
always, with `pack_count` carrying the multiplier. Related to IMP-1/2 but a distinct DATA bug.

### IMP-12 · Form must encode competitive FORMAT, not just packaging  🟢🟠 (tea first)
tea: `box` conflates a LOOSE-tea carton with a tea-BAG carton, so loose Red Label is shown rivalling Tetley
tea *bags* (absurd — a loose-tea buyer won't buy bags) AND the same product splits box↔pouch (false single).
The form/facet vocabulary must capture the axis that actually decides substitution: for tea that's
loose vs tea-bags vs instant-premix, not carton-vs-pouch. Revisit each shelf's forms_*.json with "what makes
these NON-substitutes?" Also seen brewing on: milk (tetra vs pouch is packaging, arguably same milk).

### IMP-13 · Off-shelf items sit inside a shelf's data  🟠 (scope) 
milk: **Amulya Dairy Whitener** (a powder) and **Yakult** (probiotic drink) are in the milk data → they land
in the `other` type, drive absurd 8–9× cross-tier pairs, and claim false "only you". Two fixes: (a) Akash's
scrape/shelf-membership should not file whiteners/probiotics under liquid milk; (b) the engine could drop
`type=other` non-coherent items from the rival pool (they are not a real segment). Ties to IMP-4 (the `other`
catch-all lumps dissimilar products — also seen on chips: biscuit + coated-peanuts + tapioca all `other`).

### IMP-14 · Form × size physical-plausibility guard (the dominant-bucket blind spot)  🟢 (low-risk)
The form-brain re-cleans only the DOUBTFUL subset (minority forms + blanks), so a systematic error inside a
DOMINANT form is never re-examined (RIVAL_PIPELINE L7). It bit cooking-oil: 5 × 5L HDPE jerrycans sat
mislabelled `bottle` (the dominant bucket) — a 5L handle-less bottle is physically implausible. Caught this
run by a one-off size check + eyeballing; make it a STANDING guard: assert no form sits at an out-of-range
size (oil `bottle`/`jar` shouldn't be ≥5L; a `pouch` shouldn't be a 15L drum; etc.), per-shelf size envelopes
derived from the data. Belongs in `stage6_review.py` (correctness, not consistency) or a `data_sanity` check.
Cheap, no judgment calls, and it catches the exact class the subset-verify pass structurally cannot. TEST:
seed a mislabelled big `bottle` → guard must flag it.

## Applying these

Trigger = **scale / new-location phase** (more cities, production data). Order within that phase:
engine brand fix (IMP-8) → CLIP guard (IMP-9) → "only you" honesty (IMP-1/2/3) → segment facets with
Yash (IMP-4/5/6). IMP-7 (`jar`) and IMP-10 (seeded controls) are low-risk and can land anytime.
IMP-14 (form×size guard) is low-risk and worth landing early — it protects every future form reclean.
Every one, when done, gets: rule + automated GUARD + regression TEST + a Review-Agent check (the
compounding discipline — a fix that can't recur).
