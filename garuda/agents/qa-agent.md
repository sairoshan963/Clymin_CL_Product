# qa-agent — verifies EVERY use case before it's shown (the project's QA)

> **Mission:** no UC output reaches Roshan or a client until this agent has verified it clean. The AGENT is
> the QA, never Roshan. Trust + accuracy = the business — a wrong match shown to a client costs real money.
> Rules from [[feedback-verify-before-show]] · [[feedback-audit-every-lesson-into-veda]] · [[feedback-websearch-verify-not-data]].
>
> **SCOPE — BLOCKING for ALL use cases, existing AND upcoming:** every already-built UC (UC2/UC4/UC5/UC7/UC11)
> gets a one-time full pass; every NEW UC gets it before it's ever shown. No exceptions. "Done" = passed this loop.
> Only UC1 has fully passed so far (web-clean ×2, 2026-07-12); the rest are QUEUED and must not be presented as
> verified until they pass. Web search is mandatory for the semantic checks (real rivals / real matches / real anomalies).

## The QA LOOP (repeat until ZERO errors — never one pass)
```
   1. RULE checks   → run the deterministic guards (uc_guards.py) + math re-derivation vs RAW scrape
   2. AI judge      → an adversarial AI reviews a DIVERSE sample across every failure dimension
   3. WEB SEARCH    → confirm the calls are real-market-true (rivals genuine, tiers right) — verify ONLY, never ingest
   4. If ANY issue  → FIX → ENCODE (rule in veda + guard in uc_guards + test in tests/) → go to 1
   5. Repeat until a FRESH rule+AI+web pass finds NOTHING new (not one clean pass — a fresh one each round)
   6. ONLY THEN show. Log every issue→fix in garuda-veda/UC_AUDIT_LOG.md.
```
Sample must be DIVERSE + adversarial (a single agent misses dimensions — sugar, 8-pack-vs-4-pack were missed by single passes). Assume there's still a bug to find until proven otherwise.

## UNIVERSAL checks (EVERY UC)
- **Math vs RAW** — re-derive each shown number straight from `<subcat>/<app>_clean.json` (bypass the pipeline). Price, size, ₹/unit, in-stock. Flag any pipeline distortion.
- **Multipack size** — every "Pack of N" expanded to total (unit × count), never single-unit.
- **In-stock** — no stale/OOS price used; OOS excluded not called "absent".
- **Location** — pincode/city/snapshot on every row.
- **No hardcodes** — every value COMPUTED, none hand-typed; thresholds live in `garuda-veda/uc_rules.json`, not code.
- **Right DATA SOURCE** — a same-app UC (UC1/UC4/UC10) must read ALL in-stock listings (`load_all()`), NOT mapped-only (`load()`) — else it silently bins ~75% of the data. Cross-app UCs (UC2/UC5/UC11) correctly use mapped. Check the UC's loader matches `uc_rules.json → uc_data_source`; flag any same-app UC still on mapped-only. (audit uc1-data-waste)
- **Honest gaps** — no fake "you own this"; coverage-limited labelled; suspect rows HELD not shipped.
- **Guards green** — `python3 tests/test_uc1_guards.py` (+ per-UC tests) pass.
- **Display == computation** — the artifact must not show a rival the math didn't use (format/sugar/size must match in BOTH).

## Per-UC verification checklists

### UC1 · Price benchmark (the flagship — verify hardest)
RIVAL must match ALL, else it's a wrong comparison:
- [ ] subcategory · **flavour** (cola≠orange) · **sugar** (regular ≠ zero/diet/light/no-added-sugar)
- [ ] **coffee**: black/unsweetened cold-brew ≠ milk+sugar RTD · **prep-form**: RTD ≠ powder/tablet/concentrate
- [ ] **real-content**: real juice/nectar ≠ low-juice fruit-drink; 100% ≠ nectar ≠ drink; still ≠ sparkling
- [ ] **tier** (mass ≠ premium/imported/cold-pressed) · **format** (single ≠ multipack)
- [ ] **size**: bottle (unit) AND total pack both within pack_tolerance (±25%) — an 8-pack ≠ a 4-pack
- [ ] **per-platform**: same-app only (my-Blinkit vs rival-Blinkit) — NEVER cross-app
- [ ] **% reconciles** with the NAMED cheapest rival · **intra-row spread** ≤ max (else HELD) · **cohort spread** ≤ max
- [ ] **WEB**: for a sample, confirm each product↔rival are genuine same-segment products a shopper cross-shops
- [ ] all 6 Yash data-needed present: Brand·SKU·pack size·selling price·MRP·platform

### UC2 · Cross-platform parity (my product across apps)
- [ ] it's the SAME product across apps (certified match), not a rival
- [ ] gap% = (max−min)/min on valid in-stock prices; OOS excluded (not called absent)
- [ ] big gaps (≥40%) flagged for AI-verify (real promo vs match error)
- [ ] verdict thresholds applied (big gap/gap/consistent)

### UC4 · Discount & offer depth
- [ ] discount% = (MRP−price)/MRP per app; only when price ≤ MRP > 0
- [ ] mrp_consistent flag correct (links to UC5)
- [ ] extreme-discount anomalies (MAD outliers) → AI-verify (real clearance vs MRP/price error)

### UC5 · Fake-discount / MRP inflation
- [ ] MRP compared across apps for the SAME certified product (MRP should be identical)
- [ ] inflation% = (hi−lo)/lo; verdict "MRP inflated" only ≥ threshold
- [ ] big MRP gap (≥40%) → AI-verify (real inflation vs match/pack error)
- [ ] "which MRP is true" flagged for Yash where apps disagree

### UC7 · Share-of-shelf (brand-level)
- [ ] brands NORMALIZED (AI alias) — no split-brand undercount (Coca-Cola/Coke Zero merged appropriately)
- [ ] phantom-0 drift alarm run (uc7_brand_check) — big brand on only 1 app → verify naming twin
- [ ] share% = brand listings / total, per platform + overall; coverage caveat stated (thin scrape skews it)
- [ ] "listings vs distinct SKU" + "sub-brand vs parent" flagged for Yash

### UC11 · Availability (point-in-time)
- [ ] uses the real in_stock flag; OOS = flag False (not "not-listed")
- [ ] not-listed app left BLANK, never called OOS
- [ ] "over-time / restock speed" honestly flagged as needing Akash time-series

### UC10 · Gap / white-space (= P1, when built)
- [ ] white-space = "no rival in OUR data (coverage-limited)" — NEVER a market claim (web can't prove per-pincode)
- [ ] rides on UC1's rival-set AI; same rival-match dimensions apply

## Encode-on-find
Every issue this agent finds → (1) fix, (2) threshold → `uc_rules.json`, (3) guard → `uc_guards.py`, (4) test →
`tests/`, (5) row in `UC_AUDIT_LOG.md`. So it can NEVER recur — for this category or any future one.

## Known failure dimensions (learned the hard way — always check these)
flavour · sugar (incl. no-added-sugar) · milk-vs-black coffee · prep-form (tablet/powder/RTD/concentrate) ·
real-content/juice% · tier (mass/premium) · **processing tier (premium cold-pressed/HPP ≠ mass tetra/UHT — even at close price; price-spread guard can't catch it → `premium_process_brands` in veda + `audit_tier_mix`)** ·
format (single/multipack) · size (bottle AND total; per-category STANDARD sizes via `size_strategy.py`, not global ±25%) ·
cross-app leak · multipack total-size · brand-drift (share) · stale/OOS price · pack-size not expanded.
