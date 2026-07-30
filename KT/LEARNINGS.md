# Key Learnings — Why the Platform Is Built This Way

**Audience:** the incoming technical owner (CTO). **Purpose:** the reasoning behind the design. Every
principle below is load-bearing, and every one was paid for with a concrete failure. Read this before you
change anything — most of the architecture only makes sense once you know the mistake it was built to prevent.

**This document names work and decisions, not people.**

The through-line: **this is a trust product.** Clients bet real money on our data, and trust compounds over a
thousand right calls but breaks on **one wrong one**. A wrong match costs far more than a missing one — the cost
is *asymmetric*. Almost every principle here is a different face of that single fact.

---

## 1. Accuracy > coverage. Blank beats wrong. A claim must be EARNED or HELD.

**The principle.** Show less and be right rather than more and be wrong. An unknown value stays empty — never
guessed to fill a field. And a claim the client will read as a fact ("you're the *only* one selling this") is
never shown unless it is *earned*; if anything is unresolved, it is HELD.

**What taught it.**
- A single **"only you" claim is a promise to the client.** The rival engine measured **60 false "only you"
  claims across a 10-shelf batch** — products marked uncontested only because a genuine same-segment rival had
  narrowly missed grouping (an under-grouped near-duplicate twin). Each one, shown to a brand manager, is a lie
  that detonates trust.
- On the cookies shelf, `Good Day Cashew 83g ×2` was labelled "only you" while `Mom's Magic Cashew 88g ×1` sat
  on the same shelf — same type, flavour, form, size-in-band, different brand. It was blocked from being called
  a rival by *one* attribute (pack count), yet still published as uncontested. A peer blocked by a single gate
  means the product is **not** "only you."
- A ₹18-vs-₹20 water pair once displayed as "**0%**" difference because the number was rounded for the eye. In
  CI the *small* differences ARE the product — a ₹1 gap, a 2%-deeper discount, one OOS day. A rounded-to-zero
  cell that hides a real signal is a lie.

**How it's enforced.**
- Output is split so a claim is never over-stated. Nothing is silently dropped — the held pile is *shown*,
  labelled, never mixed with confident results:
  ```
  matched            — has ≥1 confirmed same-segment rival
  uncontested        — a TRUE "only you": segment fully known, no counterpart exists
  form-unconfirmed   — form blank / a counterpart's form unread → HELD (never "only you")
  missing-data       — pack/size unscorable → shown, never a rival, never "only you"
  ```
- A near-miss peer (blocked by exactly one gate — pack, tier, or a duplicate twin) forces the product into a
  HELD bucket, not "uncontested" (the "single must be earned" rule; the twin case is the stage-4 **R1 guard**,
  which took the 60 false singles to **0**).
- Store full precision, round only for display. Every real difference is shown in the unit that makes it clear
  (₹ for cheap items, % at scale, both when unsure). No silent drops — if a value is hidden or rounded, the
  reason is labelled.

---

## 2. Measure, never assume. Verify before claiming "done".

**The principle.** No number you have not computed. "Done" is a measurement, not a feeling.

**What taught it.**
- An early review caught the project's most dangerous belief: *"matching accuracy is SOLVED and scale is the
  to-do"* — when the opposite was true, **accuracy was the biggest UNMEASURED risk.** The celebrated "100%
  precision" was **self-graded**: the gold set was sampled from the engine's *own* certified output, the
  "different" test pairs were structurally incapable of being false positives, and empty sets defaulted to 100%.
  *The examinee wrote, graded, and corrected its own exam.* A real false positive (a single can priced at ₹199)
  was sitting in the "clean" output the whole time. **A self-graded 100% is a mirror, not a yardstick.**
- Two "crises" flagged by an AI reviewer — a multipack per-unit-price bug and an "asymmetric only-you" gate bug
  — **evaporated when measured.** Both were false alarms (see §7). Had we "fixed" them on faith we'd have broken
  working code.
- When multipacks looked like a disaster, a probe *measured* the actual damage: across nine shelves only **10
  products** landed in missing-data, and **zero** were parse failures — the pipeline was failing *safe*, not
  broken. The measurement changed the entire response.

**How it's enforced.**
- Precision and recall are measured against a **human ground-truth** that is deliberately *independent* of the
  matcher — verified with clues the matcher never used (product image, net weight, a by-eye sample). You verify
  a match with any signal the matcher did NOT use.
- Nothing reaches a stakeholder unless an automated gate is green — and even a green gate is only a *consistency*
  proof, not a correctness one (see §3).
- Headline numbers come only from a single sanctioned source (see §8). A number summed by hand is not trusted.

---

## 3. GREEN ≠ CLEAN. A gate proves consistency, not correctness — a CONSUMER finds what the producer can't.

**This is the deepest lesson in the codebase.** It is *why* the rival engine and the stage-6 audit exist.

**The principle.** A gate that checks arithmetic can only prove the numbers are *consistent with each other*. It
can never prove they are *correct in the real world*. A producer can only ask itself "do my counts reconcile? did
I converge?" — and the answer is always yes. **You only discover whether data is CORRECT when something DEPENDS
on it.** A field nobody uses is never wrong, only unverified.

**What taught it.**
- The mapping engine's publish gate is *always* green — it is the producer checking its own homework. It cannot
  see that "Sprite competes with Sprite" is absurd, because arithmetic has no concept of absurd. The **rival
  engine, being the first real consumer of mapped data,** immediately surfaced bugs the gate never could: a
  brand-slot bug, ~13 scraper brand errors, a whole class of stage-3 recall misses.
- On the ghee shelf, the gate stayed green while a **tin was shown competing with a pouch** — the numbers were
  perfectly consistent; only a human eye caught that jar/tin/pouch/carton all look alike and share the same 1L
  size, so form is *the* separator there. A soft-drinks assumption (form is obvious in a photo) had been carried
  onto a form-critical shelf unchecked.
- The self-rival check reported **"0 self-rivals"** while products were visibly rivalling themselves, because the
  check reused the *same* broken `same_brand()` predicate the pairing used — **the producer grading its own
  homework with the broken pen.** The stage-6 AI review, reading the raw *names* instead of the normalized brand
  field, caught all of them.
- A new-category pilot returned a **GREEN gate with zero rivals** — a config file was missing, so every product
  was unscorable. GREEN is not the same as non-empty.

**How it's enforced — two independent layers, on purpose.**
- **The gate (stage 5)** re-derives every rule and checks the arithmetic is *consistent*. It is designed to be
  boringly green. It is necessary but never sufficient.
- **The Review Agent (stage 6)** is an independent **correctness** audit: every encoded lesson becomes a check,
  every per-shelf DECISION (form relevance, bands) is reviewed, and an AI pass reads the output *thinking like a
  skeptical stakeholder* — hunting absurd rivals, wrong decisions, label errors. It hands its findings to the
  builder *before* human review, so mistakes are caught by an agent, not by a person hunting. It has proven
  itself: it flags a wrong `form_matters=false` decision as HIGH.
- Mapping bugs that only a consumer could find are logged to a **dedicated backlog** rather than hot-patched, and
  resolved later in one gold-set-validated pass (see §4, §10).
- New-category recipes now assert **`matched > 0`** — never trust the gate alone to prove work happened.

> Lock: *the gate proves you followed your own rules; the consumer proves the rules were right.*

---

## 4. Fix the ROOT, not the symptom. Encode every fix as rule + guard + test.

**The principle.** If a problem returns every run, the cause is upstream — patch it there. And a lesson is not
"learned" until it exists in three forms: a **rule**, an **automated guard**, and a **regression test**. Anything
less and it recurs.

**What taught it.**
- **Self-rivals recurred three times.** A rival-side heuristic canonicalizer was a band-aid — it only got the
  count from 10→5, unable to handle the degenerate cases. The *root* was the mapping engine's brand
  normalization: `norm_brand()` lowercases and does an exact-alias lookup, then passes the raw brand through — so
  one brand becomes many strings (`kitkat` / `kit-kat` / `nestle kitkat` / `nestle`; one measurement found **44
  companies / 178 strings for ~117 real brands**). Fixing it at the source (an AI-clustered `canonical_brand`
  field added *additively* at the mapping stage) took self-rivals **26 → 1** with zero legitimate rivalries lost.
  The lesson written down: *when a symptom recurs, stop patching the consumer — fix the root upstream.*
- Because the root fix lived in the *protected* mapping engine, it was **tracked, not rushed.** Consumer-surfaced
  bugs go to `MAPPING_ENGINE_BACKLOG.md` (tagged `M#` engine · `D#` data/scrape · `C#` business-decision) and get
  resolved in **one dedicated pass, each item validated against the gold set** — because a rushed change to the
  matcher regresses matching, and a precision fix without a recall check just trades one error for another.

**How it's enforced.**
- Every encoded lesson (L1–L11 in the rival pipeline; MAP-/OBS- entries in the mapping engine) ships with its
  guard and test. Examples that now *cannot* recur: the symmetric-size test (`test_symmetric_size.py`), the strict
  form gate (`test_form_gate.py`), the canonical-brand map (`test_canonical_brand.py`), the false-"only-you"
  guard (`test_no_false_only_you.py`).
- Guards **detect and report, never silently fix** — they escalate. Fix loops are bounded (~3 tries) then a human
  decides. An engine change is additive-alongside first, compared on the gold set, and only then switched — never
  rip out the working path before the replacement beats it.

---

## 5. Rules for SCALE (~90%), AI for ACCURACY (the residual). Never trust rules alone.

**The principle.** A hybrid engine. Deterministic `.py` rules are the **scale** layer — fast, cheap, and they
carry ~90% of the load; the ~10% residual error is *expected and fine at that layer*. **AI is the accuracy layer
on top** — judges, vision, and labelling catch the errors rules structurally cannot. Rules give scale; AI gives
accuracy; you never rely on rules alone for the final number.

**What taught it.**
- Flavour, edition, and brand-label nuance need *product knowledge* a rule can't encode without turning into a
  pile of per-product hardcodes. AI closes **both** precision (catch a wrong match) and recall (recover a missed
  one) — rules can do neither alone.
- **One AI pass is not enough.** A single "confirm" pass missed a real bug that an independent "refute" pass
  caught. So a trusted match must survive **two independent AI passes (neutral + adversarial) that both agree**;
  judges disagree → hold; judge unsure → hold. That double-verify is what produced a *measured* 100% precision /
  ~99% recall on the phase-1 category (recall capped only by data gaps), with no hardcodes.

**How it's enforced.**
- Clear division of labour. In the rival engine, **AI/CLIP/web touch ONLY the three inferred input fields**
  (type · flavour · form), each verified against controls/answer-keys and cached (day-1 learn → day-100 free
  lookup). The **pairing itself is rules-only** — it is *definitional*, so the gate re-deriving the rules IS the
  verification. No AI is let near the pairs.
- Every shown match is AI-certified into `verified.csv`; the uncertain go to `needs_review.csv`, held back.
  "AI-certified" is a *measured* claim, not a literal infallibility claim.

---

## 6. Config, not hardcodes. A new category is config + a run. The system COMPOUNDS.

**The principle.** No per-case hardcodes at scale: rule-tables become config, magic numbers become
data-derived/adaptive. A new subcategory is a **config entry plus a run**, never new engine code. And because the
knowledge is cumulative, the system gets *sharper over time* — day-1 rough, day-100 sharp — as the veda knowledge
layers grow.

**What taught it.**
- A hardcoded outlier threshold (`₹25/100ml`) is wrong the moment the next category has a different price scale —
  it had to become a *category-relative* outlier. A magic number that isn't data-derived is a future bug.
- Size and price bands were once hand-tuned per shelf — brittle and slow. They are now **data-derived** by the
  band-setter stage from each shelf's *own* distribution, so onboarding a shelf has no numbers to guess.
- When a wrong rival (`99% cacao ⇄ 70% cocoa`) surfaced, the fix was *not* a cocoa special-case. It became a
  **general name-facet framework** — declare a facet in config (`cocoa_band` on the chocolate shelf), and the
  gate enforces it with **zero engine `if`s**. That same framework then absorbed sugar/diet, protein-tier, and
  grain-type facets with **one config line each**, and byte-for-byte left the other shelves unchanged. A detector
  now auto-flags the *next* such attribute (SPF/ABV/fat%) so it surfaces itself.

**How it's enforced.**
- Per-shelf tunables live in `rival_config.json` / the veda layers, never in code. The engine carries **no
  category names**. Onboarding a shelf is ~**two decisions** (does form matter? trust CLIP?) + **one labelling
  pass**; everything else (bands, grouping, pairing, gate) is automatic — that is what makes bulk onboarding
  tractable (19 shelves live on this recipe).
- The type/flavour/form labels, brand registry, and form vocabularies are **cached and cumulative** — the
  knowledge learned on shelf 1 is a free lookup on shelf 100. Two axes of learning: **platform** structure is a
  predictable pipe (learn once, reuse everywhere) and **category** content is the new water (grows per shelf).

---

## 7. Verify before you FIX. An AI-flagged issue is a hypothesis, not a bug.

**The principle.** An AI review, a guard, or an alarm produces *evidence*, not a verdict. A blind fix on a false
alarm breaks working code. Confirm the issue is real — and confirm it with a *different* signal than the one that
raised it — before you touch anything.

**What taught it.**
- A stage-6 AI audit reported an "8–10× inflated multipack ratio, per-unit not normalized" bug. On verification
  it was **wrong**: the flagged rows were correctly-resolved combos and cross-tier-by-design pairs; zero true
  multipacks were missed. Another AI finding called an "only-you" bug "asymmetric" — verification showed the
  relation was perfectly symmetric across 4,288 edges; the real (smaller) issue was under-grouped duplicates.
  *Verify-before-fix earned its keep both times.*
- A fix must be checked with an **independent** signal. The self-rival check that reused the broken predicate
  (§3) proves the trap. And a proposed brand-similarity fix (Jaccard token overlap) was **tried and rejected**:
  shared descriptors (`Cola Soft Drink 300ml`) outweighed the brand token and killed the real Coke-vs-Thums-Up
  rivalry — a token-subset rule fixed it instead, but only *because it was measured* against the rivalry it was
  meant to preserve.

**How it's enforced.**
- The stage-6 findings are explicitly triaged into *real bug (verify → fix)*, *false alarm (verified, no fix)*,
  and *decision (escalate)* — never applied on sight.
- The meta-lesson is written into the pipeline: **verify a fix with an independent signal, never the same
  predicate you changed** — and let a real consumer (the AI reading names) grade it, not the gate (which
  re-derives from the same field).

---

## 8. The double-counting trap: never sum per-subcategory files for a headline number.

**The principle.** The apps list the same product on 2+ shelves, so per-shelf files **double-count**. A total
built by summing them is wrong — always.

**What taught it.** This bug **recurred** — enough that it earned its own hard rule. Measured directly:

```
per-shelf sums:   8,901 "products"  ·  802 "matched"
deduped truth:    7,699 products    ·  769 matched
```

The gap is pure double-counting from products sitting on multiple shelves. Quoting the summed number to a
stakeholder overstates the catalog by ~15%.

**How it's enforced.** There are exactly **two legal sources** of any headline number, and nothing else is
trusted:
- `garuda-intel/products_global.json` — the deduped global catalog (written by the stage-3.5 dedup pass), or
- `python3 garuda/src/publish_gate.py`.

Every rival output also stamps the `products_global.json` fingerprint it was built from, and the rival gate
**refuses to publish** if the catalog has changed since — so a stale count cannot slip out either.

---

## 9. Surface → suggest → decide → encode. New edge cases are expected, not failures.

**The principle.** As categories grow, new edge cases *will* appear — that is the system working, not breaking.
The discipline is: **surface** it with evidence, **suggest** a fix, let the right owner **decide**, then **encode**
the outcome as a rule. Crucially, **segmentation and business calls are escalated, not guessed** — an engineer
does not unilaterally decide whether premium and mass cookies are "the same market."

**What taught it.**
- Vision agents independently flagged a container form (rigid clear-plastic **jars/tubs**) the vocabulary didn't
  list. They correctly returned `unsure` (blank beats wrong) so nothing was mislabelled — and the new form was
  *surfaced for a decision*, not silently added.
- Whether diet vs full-sugar, protein-tier, cocoa%, or premium-vs-mass are **separate competitive segments** is a
  *market* judgment, not an engineering one. These are catalogued as open decisions (the `C#` items) with the
  framework already *built and wired but marked provisional* — ready to switch on the moment the business
  confirms the cutoffs. The engine proposes from the data; the business owner verifies through a real client's
  eyes (would a brand manager call these genuine competitors?).

**How it's enforced.**
- Guards report and escalate; they never silently patch. Improvement ideas live in `RIVAL_IMPROVEMENTS.md` with
  an **owner tag** (rival-rule / business-decision / engine / quick-win) so nothing is decided by the wrong role.
- During the POC the rules stay *frozen* — every good idea is deferred to the scale/new-location phase so the
  output stays simple and honest, with the stage-6 agent flagging (not fixing) the cases those improvements would
  repair. GREEN ≠ CLEAN; **the flags are the caveat.**

---

## 10. The two-engine separation is a discipline, not a folder layout.

**The principle.** Two engines answer two different questions and must never be mixed:

```
MAPPING ENGINE  →  "is this listing the SAME product across apps?"   built · working · PROTECTED
RIVAL MAPPING   →  "which OTHER products compete with this one?"      the consumer / QA layer
```

**What taught it.** Conflating them caused real bugs, and the separation is *what makes the QA relationship in §3
possible* — the rival engine can only be an honest independent consumer of mapping output if it never becomes part
of the producer. A retired monolith trio once wrote the *same output paths* as the staged pipeline, creating a
"which gate actually ran?" schema schism; it was quarantined to `_deprecated/`.

**How it's enforced (the hard rules).**
- **The rival engine READS mapping output; it never writes it.** Rival code lives only in `garuda/src/rival/`;
  rival output only in the rival-intel folders.
- **Never `import mapper`** — it executes on import and would *rewrite the engine's outputs*. Read the JSON
  instead.
- Need engine logic? **Copy the small helper** into `rival/` with a resync header
  (`# COPIED FROM <file>:<fn> on <date> — resync if the original changes`) — never reach across.
- Some things are shared *on purpose* (the veda knowledge / brand registry) — one copy, never duplicated.
- **Order of operations is fixed:** raw data → mapping stages 1–5 → dedup → publish gate GREEN → *then* rival
  mapping → rival gate GREEN. Running rivals before the gate is green means building competition on unverified
  products.

---

## The one-paragraph version

Trust is the product, and a wrong answer costs more than a missing one — so the whole system is biased toward
**holding back**: blank over guess, held over an unearned claim, less-but-right over more-but-wrong. Because a
producer can only ever check its own arithmetic (**GREEN ≠ CLEAN**), correctness is proven by an *independent
consumer* — which is why the rival engine doubles as the mapping engine's QA and why a skeptic audit sits on top
of the gate. Everything is **measured, not assumed**; fixes go to the **root** and are locked with a **rule +
guard + test** so they can't recur; **rules carry scale and AI carries accuracy**; **config carries the
per-category knowledge** so the system compounds instead of rotting; and an **AI flag is a hypothesis** you verify
before you touch code. Hold those and the platform stays trustworthy as it grows — which, for a CI product, is the
only thing that matters.
