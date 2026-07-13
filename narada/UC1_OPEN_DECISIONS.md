# UC1 (Competitive Price Positioning) — OPEN DECISIONS before building the final CSV

## ✅ STATUS 2026-07-13: critical-5 CONFIRMED with Roshan & BUILT into the draft (PRICE_POSITIONING.csv).
## Pending Yash's final sign-off. Locked values: B3=AVERAGE · A7=both-labeled · A5=exclude-siblings · A6=2× · A4=separate.

## ⭐ CRITICAL 5 — take to Yash FIRST (define the rival engine + the number; UC10 inherits these)
| # | Decision | Options | My recommendation |
|---|----------|---------|-------------------|
| B3 | Benchmark: above/below vs WHAT? | cheapest / **average** / key competitor | **AVERAGE of rivals** (price index; cheapest = alarmist outlier) |
| A7 | Rival flavour | exact-only / **both labeled** | include BOTH, label 🟢 exact / 🟡 flavour-differs |
| A5 | Siblings (Coke vs Sprite) rivals? | yes / **no** | NO — exclude same-parent (a company ≠ its own rival) |
| A6 | Price-proximity net | **2×** / other | keep 2× (same 'league'), measure & tune later |
| A4 | Diet vs Regular same pool? | merged / **separate** | SEPARATE (different buyer) — ⚠️ MOST debatable, Yash's call |

**Yash will most likely debate B3 (may want a key named competitor) and A4 (may want to merge diet+regular).**
Once these 5 are locked: set the dials (code-change B3 if 'average'), apply presentation defaults, generate final UC1 CSV, AI-verify, UC10 inherits.

---


Parked 2026-07-13 to move to UC10; come back and lock these WITH Yash.
Engine already exists: `narada/src/uc_price_positioning.py` → `PRICE_POSITIONING.csv` + `PRODUCT_RIVALS.csv`.
Yash's PRD (his words): "For each client product, identify comparable competitor products (segment, format,
size, price proximity), normalize to ₹/L or ₹/100g, and determine above / below / at-par per retailer."

## 🔒 Already decided
- B2  Unit = ₹/litre (drinks) / ₹/100g (food) — per category, from Yash's sheet.
- C1  Layout = **both** wide (analyst) + long (client, matches Yash's PRD table).
- C4  One file per category (drinks / biscuits / chips).
- D1  "Held" rows (own ₹/unit swings >1.5× across apps) kept & flagged.
- D2  Single-app products still positioned (vs rivals on that app).
- D3  Rounding for display only, never for math.

## ❓ OPEN — need Roshan/Yash call (13)
### A · Who counts as a rival?
- A1  Basket granularity — is the AI segment right? (cold-coffee & iced-tea one basket or two?)
- A2  Same size: exact snapped size, or a size-BAND? (can 250ml rival 200ml?)
- A3  Same format: can a single compete with a multipack? (we already use ₹/unit)
- A4  Same sugar: is Diet a rival to regular?
- A5  Different brand: are same-PARENT siblings rivals? (Coke vs Sprite = both Coca-Cola Co.)
- A6  Price-proximity ≤ 2× — is 2× the right width?
- A7  ⭐ Flavour: include "category" (flavour-differs) rivals, or exact-only?

### B · The number (above/below)
- B1  Basis = SELLING price (not MRP) — confirm.
- B3  ⭐ Benchmark: above/below vs CHEAPEST rival / rival AVERAGE (price index) / a chosen key competitor?
- B4  "At par" band = ± what %? (Yash called +5% "above" → narrow)
- B5  Compared PER platform (rival's price on same app), not blended — confirm.

### C · Output
- C2  Include "category" rivals in the client file (labeled), or exact-only?
- C3  ⭐ Include no-rival products (633/880) as "white space", or route to UC10 only?
- C5  Long-format granularity: one row per product×PLATFORM (benchmark rival) OR per product×RIVAL×platform?

### D · Extras
- D4  Add an ACTION column? e.g. "close +8% gap → ~4–7% sales" (Yash's measurable-impact line)

⭐ = the three that change the answer most: A7, B3, C3.
