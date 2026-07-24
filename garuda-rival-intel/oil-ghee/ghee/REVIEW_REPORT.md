# RIVAL REVIEW REPORT · ghee

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 100 cross-tier pairs, but 46 (46%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 6 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. aashirvaad svasti pure cow ghe; akshayakalpa organic cow ghee; godrej jersey cow ghee (hasuvi_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±13% · price_tier<=2.50x (size rungs [10, 100, 195, 200, 250, 300, 350, 450, 490, 500, 700, 750, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['carton', 'jar', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 185 products = matched 147 + uncontested 38 + held 0 | cross-tier pairs kept VISIBLE: 100
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 38 products claimed uncontested (21% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 232, 'medium': 2} · 2 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/185 products whose norm_brand's first word isn't in the name
- ✅ **grouping vs engine (POC-grade check)** — ours 185 · engine 188 (diff 3)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review (thinks like skeptical Yash)

- 🔴 **Market leader Amul published as 'only you' (false single)** — 'Amul Pure Ghee (Tuppa)' sits in sample_uncontested, i.e. we are telling a client Amul ghee has NO competitor. Amul is India's #1 ghee brand, and its own sibling 'Amul Pure Ghee Pouch' (plain_ghee, 500, Rs306) is matched to a Nandini rival in this SAME packet. '(Tuppa)' is a Kannada scraper alias for 'ghee' and encodes no form, so under form_matters=true + trust_clip_form=false this SKU's blank/mismatched form likely isolated it. A blank-form SKU should be routed to HELD, not PUBLISHED as uncontested. Published as 'only you' for the category leader is client-embarrassing and will make them distrust the whole sheet.
    → _Never publish 'only you' on a blank-form top-brand SKU -- route blank form to HELD. Confirm the two Amul Pure Ghee rows are distinct SKUs; if same SKU it is a direct contradiction. Trace the root (form gate below) so this SKU joins the plain-ghee cluster (Nandini/Gowardhan/Heritage) it clearly belongs to._
- 🟠 **form_matters=true is likely too strict for ghee** — For ghee the product inside a pouch, jar, tin or carton is identical -- pack format is a packaging/price choice, not a different product. A hard form gate means an SKU with a blank or minority form (e.g. tin) shows 'only you' if rivals sell that size in jars/pouches. This is the most probable root cause of the Amul false-single above. The strict-form gate is right where form changes the product; ghee is not such a category.
    → _For ghee, demote form from a hard gate to a secondary/soft facet: match on need+type+size+tier first, then note pack difference. Re-run with form soft and confirm single-form leaders (Amul, etc.) pick up their obvious rivals._
- 🟠 **A2 cow ghee marked 'only you' while the A2 shelf is crowded** — 'Barosi Desi Cow A2 Ghee' is in sample_uncontested, yet rival_pairs shows an active A2 segment: Haribol Gir A2 (Rs1628) matched to Garh Ganga A2 (Rs1150), and Hichkie A2 (Rs699) matched to Praakritik A2 Gir (Rs1127). A premium A2 ghee being 'only you' on a busy A2 shelf is suspicious -- likely a size-band, blank-form, or >2.5x price isolation (all correct-by-design), OR a missed A2 peer. Same doubt applies to the premium D2C cow ghees also uncontested (Sid's Farm Cow Ghee, Country Delight Desi Danedar).
    → _Check Barosi's per-unit price/size/form against the A2 set (Haribol, Garh Ganga, Hichkie, Praakritik). If a comparable A2 exists within band and same form, map it and drop 'only you'. Run the same check for Sid's Farm and Country Delight against Akshayakalpa/each other._
- 🟠 **Super-premium 'Himalayan Badri' ghee bleeding into the mid-premium tier** — 'Curio Lifestyle Cow Ghee (Himalayan Badri)' at Rs1800/500g (~Rs3600/L) is a luxury single-origin ghee. It is correctly cross-tier-HELD against Amul/Aashirvaad (ratios 4.5-5.0), but in rival_pairs it is asserted as a same-tier RIVAL to 'Organic Tattva Organic Cow Ghee' (Rs821) at ratio 2.19 -- just under the 2.5 band. A brand manager of an Rs800 organic ghee would not call an Rs1800 luxury Badri ghee a genuine competitor; different budget shopper. The 2.5 band is applied consistently elsewhere; this one pair rides the edge.
    → _Treat luxury Badri/Himalayan single-origin ghee as its own price tier so it stops anchoring as a peer to mid-premium (Rs700-900) products, or tighten the price_ratio band at the premium end._
- 🟠 **Vanaspati crowned 'only you' on the ghee shelf** — 'Dalda Vanaspati' appears in sample_uncontested (and twice in the 8-item sample). Vanaspati is hydrogenated vegetable oil -- a ghee SUBSTITUTE, not ghee. Presenting it as a proud uncontested GHEE misleads a client filtering the ghee shelf. The double appearance may be two location rows rather than a dedup bug, so verify before treating as duplication.
    → _Decide whether vanaspati belongs on the ghee competitive shelf; if kept, label it a substitute category, not an uncontested ghee. Confirm the double listing is multi-location and not un-deduped SKUs._
- 🟠 **Client-facing names carry regional scraper aliases and repeated tokens** — Several shown names include Kannada scraper artifacts: '(Hasuvina Tuppa)' (= cow ghee) on Gowardhan Premium, Nandini Pure Cow Ghee, Aashirvaad Svasti, Amul High Aroma, Pride of Cows; and '(Tuppa)' (= ghee) on GRB Buffalo Ghee and Amul Pure Ghee. 'Suruchi Ghee Brown Ghee' repeats 'Ghee'. Harmless to matching but reads as unprofessional to a brand-manager audience and dents trust in data hygiene.
    → _Strip regional aliases and de-duplicate repeated tokens in the DISPLAY name only, retaining aliases as hidden metadata for matching. Cosmetic, but material to client-facing polish._