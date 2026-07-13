# Category: Chips & Namkeen — what defines "same product" HERE

> The ATTRIBUTES that must match for two products to be the SAME in this category.
> (Different categories differ — drinks use ml + flavour; snacks use GRAMS + snack-type/flavour.)

## Same-product rule (chips & namkeen)
Two snack listings are the SAME product when ALL match:
- **brand**            (Lay's, Kurkure, Bingo, Haldiram's, Balaji, Bikaji, Too Yumm…)
- **size (GRAMS)**     — snacks are sold by WEIGHT (g), not ml. Key difference from drinks.
- **pack count**       (single vs multipack: "pack of 6", "52g x 4")
- **variant** = snack-type + flavour together:
    - **snack-type** (self-learned): potato-chips · nachos/tortilla · popcorn · corn-puffs · banana-chips · makhana
      · namkeen-mixture · bhujia-sev · murukku/chakli · peanuts/chana · khakhra · papad/fryum · namak-para/mathri
    - **flavour** (on top of type): salted · masala · cream&onion · tomato · peri-peri · chaat · magic-masala · etc.

## Confirmers (bonus, not gates)
- **MRP** (same sticker price → same product, one-way confirm)
- **net weight (g)** — weight IS the size for solids
- **picture** — for the doubtful ones

## Notes
- ⚠️ The namkeen taxonomy is easy to mislabel (peanuts ≠ murukku ≠ chakli) — see UC_AUDIT_LOG segmentation lesson.
- Impulse ₹5/₹10/₹20 price points matter here (price-point integrity use case).
- Big brands pick their own gram points (Lay's 52g, Balaji 45g…) — a "missing size" is often not a real gap.

## Subcategories (knowledge files)
- auto-seeded by build_category_knowledge.py — see the individual `<subcat>.md` files.
