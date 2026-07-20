# Garuda · Brand Hierarchy Enrichment (Company / Brand / Sub-brand)

**Status: DEFERRED (planned, NOT built).** Do this AFTER the matching architecture is locked.
This file is the source of truth for the decisions we made — anything here is decided, not open.

---

## The problem it fixes

Today the normalizer has ONE flat field `norm_brand` that mixes brand + sub-brand into a single
string (e.g. `"sunfeast dark fantasy"`). `manufacturer` is only ~9% filled. There is NO company
field and NO sub-brand field. That flat string is the root cause behind a lot of the matching pain:
apps tag products at DIFFERENT levels of the hierarchy, so the strings disagree even when it's the
same product.

Real hierarchy example:
```
Company: ITC  →  Brand: Sunfeast  →  Sub-brand: Yippee / Dark Fantasy  →  Variant: Magic Masala
```

## The decision — split into 3 explicit fields

Add three fields, keep `norm_brand` (backward-safe):
```
company    (e.g. ITC, GCMMF, Dabur, Coca-Cola)
brand      (e.g. Sunfeast, Amul, Real, Coca-Cola)
sub_brand  (e.g. Dark Fantasy, Activ ; BLANK when the product has no line)
```

### No sub-brand → leave it BLANK (normal, expected)
Most products are brand-only: `Amul Pure Ghee`, `Coca-Cola`, `Kissan Ketchup`, `Maggi Noodles`.
Blank sub-brand is CORRECT, not missing data. Matching then relies on `brand + variant + size`.

The ONLY care needed: **blank sub-brand on one side vs a filled sub-brand on the other, for a brand
that has MANY lines** → ambiguous → route to HELD / judge. (Same rule as the blank-flavour case:
single-line brand = safe; multi-line brand = ambiguous.)

## How we know company/brand/sub-brand — the Day1 / Day100 model

**AI = one-time LEARNER. The registry = permanent MEMORY. AI cost decays toward zero.**
```
DAY 1:   ~964 distinct brands unknown → AI derives company/brand/sub_brand
         ONE call PER DISTINCT BRAND (not per listing) → save to registry
DAY 100: brand already in registry → free LOOKUP, NO AI
         only a genuinely NEW brand (rare) triggers ONE AI call to add it
```
This is the same compounding-learning principle as the CLY master catalog: learn once, store,
reuse forever. It is also the discipline that keeps token cost low at scale.

## Where it is saved — 3 "tables" (today = JSON files)

```
1. brand_registry.json   [garuda-veda/]  ← the LOOKUP, AI writes ONCE (source of truth)
                            "sunfeast dark fantasy" → {company:ITC, brand:Sunfeast, sub_brand:Dark Fantasy}

2. normalized.json       [per subcat]    ← every LISTING gets the 3 fields copied by lookup

3. master_catalog.json   [garuda-intel/] ← every matched CLY PRODUCT carries them up (client-facing)
```
Registry is written by AI once; the other two just carry the copy down. When we move to SQL later,
same 3 tables: `brand_registry` / `listings` / `products`.

## Benefits

- Cleaner matching → fewer ambiguous pairs → fewer AI judge calls (lower token cost).
- Catches sub-brand traps that the flat field misses (e.g. `Real Activ` ≠ `Real Fruit Power` —
  same brand "Real", different sub-brand → different product).
- Unlocks NEW client insights: company-level and product-line-level CI ("all ITC lines", "Sunfeast
  vs competitor lines"), not just SKU-level.

## Effect on the 800 matched count

Matched count goes **UP or stays flat — never down.** Splitting only adds discriminating signal; it
never loosens an existing gate. Cleaner brand identity resolves some currently-held pairs into
matched, and prevents a few sub-brand false-merges (correctness, not loss).

## Build note

Extend the existing `build_brand_registry.py` (it already enumerates distinct brands). Add the
company + sub_brand derivation (one AI call per new brand), write `brand_registry.json`, then have
the normalizer look each listing's brand up and copy the 3 fields down.

## Unbendable rules carried in (do not re-litigate)

1. AI derives a brand's hierarchy ONCE, then it's a free lookup. New brands only → one call each.
2. Blank sub-brand is normal; only blank-vs-filled on a multi-line brand is ambiguous → HELD/judge.
3. Registry is the single source of truth; listings + master_catalog carry copies.
4. Splitting never loosens a gate → matched count only goes up or flat.
