# Shared: Variant Rules (UNIVERSAL — all categories)

> The universal logic for "same variant vs different". Written ONCE, used everywhere.
> Category-specific variants (shade, SPF...) are defined in each `_category.md`.

## Zero-sugar family (drinks) — these are the SAME variant
- "zero" = "no sugar" = "zero sugar" = "sugar free" = "sugarfree"  → flag: ZEROSUGAR
  [conf:0.97 | src:confirmed across matches | active]

## These are DIFFERENT variants (must NOT merge)
- regular ≠ zerosugar ≠ diet  (three distinct products)   [conf:0.95]
- different FLAVOURS are different (lemon ≠ mango ≠ orange ≠ cola ≠ cherry)  [conf:0.95]
- different EDITIONS are different (Pink Edition ≠ Yellow Edition ≠ regular)  [conf:0.9]
- different sub-lines are different (Monster Ultra ≠ Monster regular; Pipeline Punch ≠ regular) [conf:0.9]

## Default-flavour naming — treat as SAME (product knowledge)
- Sprite: "lime"/"lemon"/plain → same (Sprite is lemon-lime by default)  [conf:0.9]
- Fanta: "orange"/plain → same (orange is Fanta's default)  [conf:0.85]
- (add more defaults as learned — self-learning)

## Rule of thumb for the matcher
Same brand + size + pack, then compare VARIANT: if a distinguishing variant/flavour/
edition word differs → DIFFERENT. If only a default-flavour synonym differs → SAME.
Unsure → hold for review (safe / precision-first).
