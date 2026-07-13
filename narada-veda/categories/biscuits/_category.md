# Category: Biscuits — what defines "same product" HERE

> The ATTRIBUTES that must match for two products to be the SAME in this category.
> (Different categories differ — drinks use ml + flavour; biscuits use GRAMS + type/flavour.)

## Same-product rule (biscuits)
Two biscuit listings are the SAME product when ALL match:
- **brand**            (Britannia, Parle, Sunfeast, Unibic, Karachi Bakery…)
- **size (GRAMS)**     — biscuits are sold by WEIGHT (g), not ml. This is the key difference from drinks.
- **pack count**       (single vs multipack: "pack of 3", "115g x 3")
- **variant** = flavour + formulation together:
    - **flavour** (self-learned from data): chocolate/choco/chocochip · butter · almond(badam) · cashew(kaju) · coconut · pista · jeera · fruit
    - **formulation / grade** (add-in axis): oats · ragi · millet · jaggery · protein · seeds · gluten-free · sugar-free · maida

## Confirmers (bonus, not gates)
- **MRP** (same sticker price → same product, one-way confirm)
- **net weight (g)** — matters MORE here than drinks (weight IS the size for solids)
- **picture** — for the doubtful ones

## Notes
- Scoped to biscuits — this knowledge does NOT leak to other categories.
- Self-learned vocab lives in `../../data/variant-config.json` (shared) — biscuit-specific words
  (butter, jaggery, ragi, millet, chocochip, pista) were added there; ideally scope them here later.
- NO counts here — counts (how many products per platform) are location-data → they live in narada-intel, NOT veda.
