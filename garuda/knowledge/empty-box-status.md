# Empty-Box Handling — Why a Missing Cell Is Never Blank

> **Decision D-023.** Engine: `garuda/src/pstatus.py`. Applied in `verified.csv`,
> `needs_review.csv`, and `verify.html` for all subcategories.

---

## 1. The problem

Garuda matches the same product across **Blinkit, Instamart, Zepto**. But not
every product is on every platform. When a platform has no price for a product,
the cell used to be **blank** — and a blank tells a buyer *nothing*.

A blank box could secretly mean **five different things**:

```
1. NOT LISTED       → the platform genuinely doesn't sell it     (real white-space)
2. OUT OF STOCK     → listed, but unavailable right now           (temporary)
3. NOT AT LOCATION  → not available at this pincode               (regional)
4. SCRAPE MISSED IT → our data collection didn't reach it         (data gap)
5. MATCH MISSED IT  → it's in the data, but we failed to match    (recall gap)
```

A brand manager cannot act on "blank." So Garuda **never shows a blank** — every
gap gets a **labeled status**, the way real competitive-intelligence tools do.

---

## 2. The five things a cell can say

| Cell shows | Meaning | It's a… |
|---|---|---|
| `₹38` (a number) | matched, in stock, this is the price | data point |
| `OOS (₹38)` | matched, but **out of stock** (last price kept) | restock / lost-sales signal |
| `not carried` | that platform stocks **0 products** in this whole subcategory | platform coverage fact |
| `not found · brand absent` | the **whole brand** is missing on that platform | **distribution white-space** 💰 |
| `not found · SKU gap` | the brand **is** sold there, but not this size/variant | **assortment gap** |

---

## 3. Real examples (straight from our `verified.csv`)

Here are actual rows Garuda produced. Notice how every cell is either a **price**
or a **reason** — never blank:

| Golden product | Blinkit | Instamart | Zepto | What the gap tells us |
|---|---|---|---|---|
| Coca-Cola Zero Sugar · 750 ml | ₹38 | ₹37 | ₹38 | on all 3 → clean price comparison |
| Pepsi Zero Sugar · 300 ml | ₹40 | ₹39 | ₹40 | on all 3 → clean price comparison |
| Coca-Cola Cola · 2.25 L | ₹87 | **not found · SKU gap** | ₹86 | Instamart sells Coke, just not the 2.25 L pack → assortment gap |
| Thums Up Cola · 2.25 L (Pack of 2) | ₹190 | ₹186 | **not found · SKU gap** | Zepto missing this multipack → assortment gap |
| Bindu Fizz Jeera Masala Soda · 1 L | ₹60 | ₹60 | **not found · brand absent** | Bindu has zero presence on Zepto → distribution white-space 💰 |
| Cothas Cold Coffee · 250 ml | ₹60 | ₹60 | **not carried** | Zepto runs no cold-coffee section here at all |
| Schweppes Zero Sparkling Water (Cranberry) · 600 ml | **OOS (₹60)** | ₹47 | **not found · brand absent** | out of stock on Blinkit; brand missing on Zepto |

**How to read it:**
- A **number** = matched, in stock — a real price you can compare.
- **`OOS (₹60)`** = it's listed but out of stock (we keep the last price).
- **`not found · SKU gap`** = the brand is on that platform, just not this size/variant.
- **`not found · brand absent`** = the whole brand is missing there (white-space).
- **`not carried`** = that platform doesn't stock this subcategory at all.

---

## 4. How each label is decided (`pstatus.py`)

For a product × platform where there is **no match**:

```
                    ┌─ platform has 0 products in this subcategory?
   MISSING CELL ───►│        YES → "not carried"
                    │        NO  ↓
                    ├─ does this brand appear ANYWHERE on that platform?
                    │        NO  → "not found · brand absent"   (whole-brand gap)
                    │        YES → "not found · SKU gap"         (this pack/variant gap)
                    └─ (if matched but in_stock = false) → "OOS (₹price)"
```

- **Brand presence** is checked against the platform's *normalized* brand list, so
  `Coke`/`Coca-Cola` count as the same brand.
- **Precision-first:** we never fabricate a price. If we didn't find it, we say so.

---

## 5. Honest limitation (and the fix)

We can confidently label `brand absent`, `SKU gap`, `OOS`, and `not carried`.
What we **cannot** yet split from our side alone:

```
"not found"  =  genuinely NOT LISTED   ← real white-space (sellable)
             OR our SCRAPE didn't reach it  ← data gap (false white-space)
```

**Fix (needs the data team / Akash): a scrape "coverage manifest"** — a record of
which categories/pages each platform's scrape fully covered. With it, a `not found`
on a fully-covered platform becomes a confident **NOT LISTED**. Until then, treat
`not found` as "very likely not listed, pending coverage confirmation."

Related asks that sharpen this further:
- **Keep out-of-stock items** in the scrape (so OOS ≠ disappeared).
- **Barcode / GTIN** capture → turns matching from "very confident" into "certain."

---

## 6. One-line summary

> **Never show "empty." Show *why* it's empty** — price / OOS / not-carried /
> brand-absent / SKU-gap. A reasoned gap is an insight a brand manager pays for;
> a blank is a bug.
