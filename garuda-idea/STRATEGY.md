# 📈 Garuda — Strategy, Gaps & Roadmap

> Honest view: where Garuda stands vs the best competitive-intelligence companies
> (DataWeave, Intelligence Node, GobbleCube, Bright Data), what we must protect, and
> where to invest next. Written for Yash / leadership.

---

## 1. What we do RIGHT — the disciplines to PROTECT (our edge)

Many competitors don't have these. They're the moat:

- **Precision-first** — we never show a match we're unsure of (measured **100% precision**).
- **The compounding loop** — every mistake → a veda rule → an automated test → never repeats.
- **Cumulative brain** — learn a brand/flavour once, never forget; knowledge only grows.
- **No silent drops** — every gap is labeled (not-listed / OOS / white-space), every value shown (₹ *and* %).
- **Self-checking** — 17 regression tests must pass before anything ships (ahead of most tools).
- **Everything in the project** — portable, GitHub-ready, methodology fully transparent.

> **Rule:** the regression suite stays green before any output ships. Every new mistake → a new check.

---

## 2. Scorecard vs best-in-class

| Dimension | Best maintain… | Garuda |
|---|---|---|
| Match accuracy | measured precision/recall | ✅ **100% / 92.8%, measured** |
| Matching tech | barcode + image + embeddings | ⚠️ attributes + fuzzy + AI (no barcode/vision yet) |
| Data freshness | daily/hourly refresh | ❌ one snapshot |
| Multi-location | many cities / dark-stores | ❌ one pincode |
| History / trends | time-series | ❌ no time dimension |
| Coverage | all categories | ⚠️ 5 categories complete (45 subcats), 3 platforms |
| Data-quality guards | anomaly detection | ✅ price-fence, reconciler, completeness |
| Delivery | dashboards + alerts + API | ⚠️ CSVs + HTML (dashboard pending) |
| Self-review | regression / monitoring | ✅ lessons suite (ahead) |

**Read:** our *intelligence* is strong and disciplined. Our gaps are **data-breadth** (freshness, location, history → data team) and **packaging** (dashboard, alerts → us). We're not behind on brains; we're early on data reach.

---

## 3. Prioritized roadmap

**P0 — now (cheap, high-trust):**
1. Grow the human gold set → firm up the measured recall number.
2. Insights **dashboard** → results seen, not just CSV'd (the demo).

**P1 — needs the data team:**
3. Daily/repeated snapshots → price-tracking, new-launch, promo trends.
4. Multi-pincode pulls → location / availability use-cases.
5. Scrape **coverage manifest** → "not found" becomes a confident "NOT LISTED".

**P2 — scale & maturity:**
6. **Vision-AI** on hard cases → recover recall (the one justified matching upgrade — see §4).
7. Alerts engine (price drop, OOS, competitor launch).
8. Freshness/SLA monitoring · confidence scores per row · more categories.

---

## 4. Matching tech — what we use, and the honest image finding

**Signals** (what we match on): barcode ▸ attributes ▸ fuzzy name ▸ image.
```
Barcode (GTIN)  🚫 NOT available — q-commerce platforms don't publish it (checked). Off the table.
Attributes      ✅ our anchor (brand + size + pack + flavour/type)
Fuzzy name      ✅ Ratcliff–Obershelp (confidence tie-breaker)
LLM verify      ✅ semantic judgment on every match
Image pHash     🚫 TESTED & REJECTED — catalog shots are all "bottle on white",
                   so cheap hashing gives false positives (Fanta ≈ Sprite). See decision D-030.
Vision-AI/CLIP  🔜 the RIGHT image approach — semantic, on hard cases only
```

**The measured number tells us where to invest:**
```
Precision = 100%  → SOLVED. Do not spend on fancier matching for correctness.
Recall    = 92.8%   → the lever. Concentrated in price-gap holds (mostly held price-gap pairs).
                    → THIS is where vision-AI earns its place: confirm "same bottle"
                      on held pairs and recover them, without breaking precision.
```

> **The real moat isn't the algorithm** (CLIP, Claude, Ditto are available to everyone) —
> it's our **proprietary labeled decision history** (veda + every certify/reject) and the
> **compounding knowledge**. Time is on our side.

---

## 5. Who unlocks what
```
Roshan + engine → accuracy measurement, dashboard, more categories, vision-AI layer
Data team       → daily cadence, multi-location, coverage manifest
Yash / leadership → priority calls: first buyer? precision-vs-coverage? alerts?
```

## The one-line strategic read
> **Near-perfect precision, disciplined and self-checking — arguably ahead of legacy tools on rigor. The gaps are data-reach (freshness, location, history) and packaging (dashboard). The only justified matching spend is vision-AI to lift recall.**
