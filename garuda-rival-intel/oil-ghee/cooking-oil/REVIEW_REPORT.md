# RIVAL REVIEW REPORT · cooking-oil

Independent correctness audit (stage 6) — read this BEFORE reviewing. 1 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🔴 **under-grouping (same name+size+pack split into >1 product)** — 2 exact duplicates (same name+size+pack) exist as >1 product; 1 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. max care cold pressed virgin c; sundrop refined sunflower oil_
- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.30x dropped 394 cross-tier pairs, but 168 (43%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **grouping vs engine (POC-grade check)** — ours 363 · engine 382 (diff 19)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±20% · price_tier<=2.30x (size rungs [100, 200, 250, 500, 730, 750, 800, 810, 820, 825, 840, 850, 870, 900, 910, 930, 1000, 1740, 2000, 2730, 3000, 4125, 4250, 4350, 4550, 5000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'can', 'jar', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 363 products = matched 296 + uncontested 52 + held 11 | cross-tier pairs kept VISIBLE: 394
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 52 products claimed uncontested (14% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 463, 'medium': 17, 'low': 2} · 19 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 3/363 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 99% resolved · high-water 99%

## AI review (thinks like skeptical Yash)

- 🔴 **Non-believable "only you" in the most crowded oil shelves** — sample_uncontested marks 'Fortune Sunlight Refined Sunflower Oil' and 'KLF Nirmal 100% Pure Coconut Oil' as having NO rival, yet near-identical same-segment products DID get rivals in this very packet: 'Fortune Refined Sunflower Oil' rivals Gold Winner and Sooprlife (pairs 8 & 10), and 'KLF Coconad 100% Pure Coconut Oil' rivals Karikku (pair 12). Mass refined sunflower and pure coconut are the most cross-shopped oil segments in India; a brand manager shown 'Fortune Sunlight / KLF Nirmal has no competitor' will distrust the whole output. (KLF Nirmal cannot rival KLF Coconad — same brand — but other pure coconut oils like Karikku exist, so isolation is still suspect. 'Natureland Organics Organic Coconut Oil' is a weaker case — 'organic' may be a genuine one-off tier — but confirm.)
    → _Verify WHY each is uncontested before publishing. Most likely an over-strict form/size gate is isolating them from an obvious same-type competitor. If a substitutable same-type product exists at comparable size/tier, this is a false 'only you' (the most expensive error) — fix at the gate; do not ship these as uncontested._
- 🟠 **Tier inferred from price ratio alone merges cold/wood-pressed with mass refined** — Extraction method (cold-pressed / wood-pressed / virgin / filtered) is a real tier and occasion signal, but tier is only inferred from the 2.3x price cutoff. So pair 11 shows 'Jivika Cold Pressed Sunflower' (~Rs.339/L) as a DIRECT rival to 'Sunpure' refined sunflower (~Rs.173/L, ratio 1.96, under cutoff), while the near-identical relationship '24 Mantra Cold Pressed Sunflower vs Sunpure' (ratio 2.4) is correctly HELD as cross-tier. Same real-world pairing, opposite verdict, decided only by whether price happened to cross 2.3. Pair 1 ('Gulab Filtered Groundnut' bulk vs 'Indic Wisdom Wood Cold Pressed Groundnut') has the same smell. A shopper choosing cold/wood-pressed for health would not substitute a mass refined pouch.
    → _Add an extraction/tier facet (cold-pressed | wood-pressed | virgin | organic vs refined | filtered) so tier isn't guessed from price alone; premium should surface refined as cross-tier, not as a direct rival. Also confirm the price/size compare is per-unit (Rs/ml) with the size band enforced. The cross_tier HOLDS are all correctly conservative — the gap is only on the accept side._
- 🟠 **form gate: can/tin duplication and possible over-segmentation of commodity oils** — form_matters=true is broadly reasonable for oil (pouch = budget, bottle/tin = premium/bulk signals). Two concerns: (a) forms_present lists BOTH 'can' and 'tin', which for edible oil are the same rigid metal pack — with a hard form split an identical oil labelled 'can' would be blocked from rivalling one labelled 'tin'; (b) for mass/commodity oils (refined sunflower/blended/mustard) pouch vs bottle of the same type/size/tier is packaging, not a substitution barrier, and a hard split can manufacture false 'only you' in exactly the biggest segments — the likely ROOT of the HIGH finding.
    → _Normalize can<->tin to one form before the gate. Check whether relaxing the pouch/bottle split for commodity oils (keeping form as a signal only where it marks tier, e.g. small premium glass/tins) recovers rivals for the uncontested commodity products, rather than hand-patching them._
- 🟠 **Olive-oil grade not treated as a facet** — All olive is one type with no grade distinction. Pair 2 shows 'Oleev Olivana NATURAL Olive Oil' as a rival to 'Figaro EXTRA VIRGIN Olive Oil' — different grades for different uses (extra virgin for finishing vs pure/light for cooking) and often different tiers. Pair 3 correctly kept two 'Extra Light' grades together, so the inconsistency is visible.
    → _Add an olive grade sub-facet (extra virgin | pomace | pure/classic | extra light) so grades rival like-for-like. Low priority for the POC but an olive-oil-literate client will notice._
- 🟠 **Packet does not expose r_size, so size_band cannot be audited** — Each pair gives p_size but no r_size, so the size_band=0.2 rule can't be checked by a reviewer where sizes are odd (Gulab 'can' 4350ml, Oleev Olivana 100ml, Borges 2000ml). Not a wrong result on its face, only unverifiable from the packet.
    → _Add r_size and per-unit Rs/L to the review packet so size-band and tier are auditable in review._