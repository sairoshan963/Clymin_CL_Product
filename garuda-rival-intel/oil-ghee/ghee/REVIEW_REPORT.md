# RIVAL REVIEW REPORT · ghee

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 102 cross-tier pairs, but 46 (45%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 6 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. aashirvaad svasti pure cow ghe; akshayakalpa organic cow ghee; godrej jersey cow ghee (hasuvi_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±13% · price_tier<=2.50x (size rungs [10, 100, 195, 200, 250, 300, 350, 450, 490, 500, 700, 750, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['carton', 'jar', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 185 products = matched 150 + uncontested 34 + held 0 | cross-tier pairs kept VISIBLE: 102
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 34 products claimed uncontested (18% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 232, 'medium': 2} · 2 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/185 products whose norm_brand's first word isn't in the name
- ✅ **grouping vs engine (POC-grade check)** — ours 185 · engine 188 (diff 3)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review (thinks like skeptical Yash)

- 🟠 **Two buffalo ghees BOTH marked 'only you' (uncontested)** — GRB Buffalo Ghee (Tuppa) and Sids Farm Buffalo Ghee (Tuppa) both sit in sample_uncontested. They are the SAME type-slot (buffalo ghee) in the same dataset, yet each is told it has no competitor. Buffalo-vs-buffalo is exactly a peer relationship, so prima facie these two should map to each other. Either one genuinely differs on size/form/price band (legitimate), or both 'only you' labels are wrong. A wrong 'only you' is a high-cost claim to a client (we tell a brand nobody competes with them).
    → _Verify GRB vs Sids Farm on size (±13% band), form and price ratio (<2.5). If they land in the same size/form/tier they MUST be mapped as rivals of each other and both 'only you' labels removed -- treat as HIGH if confirmed comparable. If forms are blank, they should be HELD, not published as uncontested._
- 🟠 **'Amul Pure Ghee' appears as BOTH contested and 'only you'** — Amul Pure Ghee Pouch is given a rival (Nandini Pure Ghee | Pouch) in rival_pairs, while Amul Pure Ghee (Tuppa) is listed as uncontested. '(Tuppa)' is a Kannada scraper alias for 'ghee' and does NOT encode a form, so this SKU's form is likely blank -- under form_matters=true + trust_clip_form=false a blank/mismatched form isolates it. That is a defensible reason to HOLD, but it has instead been PUBLISHED as 'only you', which reads to a client as 'Amul Pure Ghee has no competitor' -- for the #1 ghee brand that is embarrassing and will make them distrust the sheet.
    → _Confirm the two Amul Pure Ghee rows are distinct SKUs. If same SKU -> direct contradiction, escalate to HIGH. If form is merely blank, route to HELD (never publish 'only you' on a blank-form top-brand SKU). If genuinely a different form (tin/jar), surface the form label on the row so it does not read as 'Amul is uncontested'._
- 🟠 **A2 cow ghee marked 'only you' while the shelf is full of A2 cow ghees** — Barosi Desi Cow A2 Ghee is in sample_uncontested, but rival_pairs shows four A2 cow ghees actively competing (Haribol Gir A2, Garh Ganga A2, Hichkie A2, Praakritik A2 Gir). An A2 cow ghee being 'only you' on a crowded A2 shelf is suspicious. It may be genuinely isolated by size band, blank form, or a >2.5x price gap to every A2 (all correct-by-design), or an A2 peer (e.g. Praakritik / Hichkie) was missed.
    → _Check Barosi's size/form/per-unit price against the A2 set. If isolation (size band / blank form / cross-tier) is real, keep uncontested. If a comparable A2 exists within band and same form, map it and drop the 'only you'._
- 🟠 **Vanaspati crowned 'only you' on the ghee shelf** — Dalda Vanaspati appears in sample_uncontested (and twice in the 8-item sample). Vanaspati is hydrogenated vegetable oil -- a ghee SUBSTITUTE, not ghee. Presenting it as a proud uncontested GHEE is misleading to a client filtering the ghee shelf. (The double appearance is likely two location rows, not necessarily a dedup bug, so verify before treating as duplication.)
    → _Decide whether vanaspati belongs on the ghee competitive shelf at all; if kept, label it as a substitute category rather than an uncontested ghee. Confirm the double listing is multi-location and not un-deduped SKUs._
- 🟠 **Client-facing display names carry regional scraper aliases and repeated tokens** — Several shown names include Kannada scraper artifacts: '(Hasuvina Tuppa)' (= cow ghee) on Gowardhan Premium, Nandini Pure Cow Ghee, Aashirvaad Svasti, Amul High Aroma, Pride of Cows; and '(Tuppa)' (= ghee) on GRB Buffalo Ghee and Amul Pure Ghee. 'Suruchi Ghee Brown Ghee' also repeats 'Ghee'. These are cosmetic to matching but read as unprofessional to a brand-manager audience and dent trust in data hygiene.
    → _Strip regional aliases and de-duplicate repeated tokens in the DISPLAY name only (retain aliases as hidden metadata used for matching). Cosmetic, but material to client-facing polish._