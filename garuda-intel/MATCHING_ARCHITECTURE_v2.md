# Garuda · Matching Architecture v2 (final, after the image + cascade work)

The end-to-end flow for onboarding ANY new category. Every decision lands a product in one of three
honest states: **matched · single · held**. Nothing is ever *claimed* without being checked.

Core principle: **RULES do the bulk (free, fast). AI is a thin layer, used only on the sliver rules can't
decide.** That is what keeps token cost low. (The one day we ignored it, we burned the budget.)

---

## The pipeline

```
STAGE 1  extract + clean                          (per platform → *_clean.json)

STAGE 2  NORMALIZE  + EMBED                         [normalizer.py → embed_listings.py]
           text features (brand/size/variant/flavour)  +  image vector (CLIP; swappable→SigLIP)
           · add one image vector per listing · LOCAL, no token cost
           · SPEED: image DOWNLOAD is ~90% of stage-2 time → run downloads in parallel
             (GARUDA_DL_WORKERS: 32 laptop / 100 server). Compute (CLIP) is the cheap part.

STAGE 3  CANDIDATE-GEN  (rules ∪ image)             [mapper.py]
           rules blocking (family/size/pack)  +  image nomination
           image nominates a pair ONLY when the brand-string is the sole disagreement, via 3 tickets:
              (a) photos match (sim ≥ 0.80)   (b) one brand ⊇ other   (c) names near-identical
           MANDATORY gates image can NEVER override: size · family · pack · sugar · flavour · distinctive
           → image is ONE witness, never the gatekeeper
           TWO image thresholds (the cost asymmetry — nominate strictly, hold generously):
              sim ≥ 0.80  → NOMINATE to a judge (spend a judge only on strong photo evidence)
              sim ≥ 0.60  → (same/compatible brand + gates pass) HOLD → blocks 'single', re-checked later
              sim < 0.60 OR different brand → two different products (a look-alike is NOT a counterpart)
           → the 0.60–0.80 gray band is HELD, never dropped (wrong-hold = 30s; wrong-single = crores)

STAGE 4  2 AI JUDGES  (both must agree) — routed by ORIGIN   [judge_prep → judges → judge_apply]
           ONE queue = mapped-masters ∪ _image_candidates.json, but judged by HOW the pair was found:
              TEXT-merged masters  → TEXT judge (names matched; image irrelevant)
              IMAGE candidates     → VISION judge: sees BOTH real product photos + names + why-nominated
                                     (cosine is routing metadata ONLY — never shown as evidence)
              → vision touches ONLY the small image pile (cost-matched); Opus never used for same/different
           apply emits THREE buckets:
              both SAME       → MATCHED  → _judge_certified.json
              both DIFFERENT  → resolves a HELD counterpart → releases mapper's 'single' (earned)
              DISAGREE (~7%)  → _review_queue.json → STAGE 5
           NOTE: 'single' is assigned by the MAPPER at product level (already earned-guarded,
                 mapper.py:422-429). Judges do NOT assign single — they RESOLVE held counterparts.

STAGE 5  HARD-CASE CASCADE  (only on stage-4 disagreements)
           3 INDEPENDENT checks:  fresh AI agent  +  web  +  vision (Claude vision now / Qwen-VL on GPU later)
              2-of-3 SAME       → MATCHED
              2-of-3 DIFFERENT  → SINGLE
              still split       → HELD → human
```

## The rules that do not bend

1. **"single" must be EARNED.** A product is `single` only if we checked and found no plausible counterpart.
   A plausible-but-unresolved counterpart → **held**, never single. (single is a client claim: "only you sell this".)
2. **A different-brand look-alike is NOT a counterpart.** "Amul ghee" is single regardless of "Nandini ghee"
   existing elsewhere — different brand = different product. Only a same/contained-brand look-alike blocks single.
3. **Image/VLM never overrides a hard fact** (size, sugar, real flavour conflict). Those gates stay mandatory.
4. **A match needs BOTH judges.** One opinion is never enough.
5. **Held is a feature, not a failure.** Forcing the last ambiguous cases would manufacture false matches.

## Cost discipline (learned the hard way)

```
rules (stages 1-3)        → free, handle ~90%
judges (stage 4)          → Claude, small; use cheap model (Sonnet/Haiku), NOT Opus, for same/different
cascade (stage 5)         → only the ~7% disagreements
big / low-value piles      → NEVER Claude → local VLM (Qwen on GPU) or leave held
ALWAYS count candidates locally BEFORE spending a single call · batch ≤100 · measure → then spend
```

## Where image helps (measured, 7 categories)

- Image fixes IMPERFECT DISPLAY NAMES (brand written differently, flavour omitted). Nothing more.
- Gain tracks name-messiness: chocolates +75%, biscuits +50%, chips +36% … drinks +5% (clean names).
- Overall +19% matches (672→801), all judge-verified, 0 rules loosened.
- More matches beyond this needs more DATA (locations, categories), not more algorithm.

## VLM status

- Qwen2.5-VL-3B: downloaded, tested, READS packs correctly — but ~7 min/image on CPU (unusable at volume).
- Now: Claude vision is the cascade's vision leg (fast, small pile). Qwen swaps in on a GPU. Leg is swappable.

## New-category runbook

```
1. add subcategories to config (map blinkit/instamart/zepto raw paths)
2. run stages 1-4  (extract → normalize+embed → mapper → judges)      → matched/single/held
3. cascade the judge-disagreements only                               → resolve hard 7%
4. reconcile vs expectation; count candidates locally before any judge spend
5. anything unverified → held (never faked to single); truly-stuck → human
```
