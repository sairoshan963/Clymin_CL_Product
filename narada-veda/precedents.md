# Precedents (confirmed HARD cases → few-shot examples)  [smart feature #4]

> Real matching decisions we confirmed. The AI matcher reads these as EXAMPLES
> before judging new cases (learns from precedent, like case law). Append-only.

## SAME product (match — despite different naming)
- "Sprite Lime" (Blinkit) = "Sprite" (Instamart) = "Sprite Lemon" (Zepto) → SAME regular Sprite
  (lemon-lime is Sprite's default; the flavour-word differs by platform)  [confirmed | src:audit | 2026-07-08]
- "Fanta Orange" = "Fanta" → SAME (Fanta's default is orange)  [confirmed]
- "Coca-Cola No Sugar" = "Coca-Cola Zero Sugar" → SAME (No Sugar = Zero)  [confirmed | MAP-004]
- "7UP" (Blinkit) = "Pepsi Imported" (Zepto) → SAME 7UP (Zepto put the MANUFACTURER in
  the brand field, not the product brand)  [confirmed | src:OBS-014]

## DIFFERENT products (do NOT match — even though similar)
- "Coca-Cola" (regular) ≠ "Coca-Cola Zero" → different variant (regular vs zero)  [confirmed]
- "Coca-Cola Zero" ≠ "Coca-Cola CHERRY Zero" → different flavour  [confirmed | MAP-007]
- "Monster Energy" (regular) ≠ "Monster ULTRA" → different variant  [confirmed | MAP-007/428]
- "Monster Pipeline Punch" ≠ "Monster Energy" → Pipeline Punch is a distinct flavour  [confirmed]
- "Powerade Fruit Punch" ≠ "Powerade Mountain Blast" → different flavour  [confirmed | MAP-007]
- "Red Bull" (regular) ≠ "Red Bull Pink/Yellow Edition" → different edition  [confirmed]
- "Adrenaline Rush Ultimate FOCUS" ≠ "Ultimate PERFORMANCE" → different variant  [confirmed | MAP-008, caught by independent audit]

## Learned from fruit-juices (2026-07-08)
- Real "Fruit Power" ≠ Real "Activ" → DIFFERENT Dabur juice LINES (Fruit Power = nectar/drink;
  Activ = 100% juice). Do NOT match across them, even same flavour.  [confirmed]
- "Pack of 10" / TPK ≠ a single large bottle of the same volume → pack mismatch.  [confirmed]
- Raw Pressery "Refreshers" flavours (Sugarcane ≠ Pineapple) are distinct — flavour must match.
- New fruit-juice brands seen: Paper Boat, Minute Maid, Maaza, B Natural, Real (Fruit Power/Activ),
  Raw Pressery, Mogu Mogu → added to brand-graph.

## Learned from 7 drink subcategories (2026-07-08)
- Cold coffee: "Iced Latte" ≠ "Cold Coffee", "Mocha" ≠ "Classic", "Hazelnut" ≠ "Classic",
  Cavin's "Chilled Latte" ≠ "Cold Coffee" → sub-style/flavour word must match.  [confirmed]
- Soda: SODA water ≠ TONIC water ≠ GINGER ALE (Schweppes) — carbonation type is a variant.  [confirmed]
- Mixers/cocktails: Jimmy's "Mint Mojito" ≠ "Sex on the Beach"/"Cosmopolitan"; Monin "Mojito Mint"
  ≠ "Strawberry"; Bombay Banta "Nimbu" ≠ "Kala Khatta" → cocktail/syrup flavour must match.  [confirmed]
- Hydration: Powerade "Fruit Punch" ≠ "Mountain Berry Blast"; Fast&Up "Dryp" ≠ "Reload"
  (different product lines, same brand); Prolyte "Nimbu Paani" ≠ "Mixed Fruit" ORS.  [confirmed]
- Water: Bisleri "VEDICA" (Himalayan premium) ≠ regular Bisleri "Packaged" — same brand, diff LINE
  + big price gap. Evian "Sports Cap" = regular Evian (cap is packaging, not product).  [confirmed]
- Coconut: Raw Pressery "Aloe Vera Coconut" ≠ plain "Coconut Water" → added-ingredient = variant.  [confirmed]
- Pack ambiguity persists: Maaza "TPK / Pack of" text on a 1.5L still risks pack-count mis-parse
  (like CLY791) → hold for review when name says "Pack of" but size grouped as single.  [confirmed]
- Price-disagreement rule (≥1.35×) caught Schweppes Zero (₹60 vs ₹27/₹35), Storia (₹60 vs ₹248),
  Pluckk, Slice, Aava — big same-size gaps = likely different pack/SKU → hold.  [confirmed]
- New brands seen (→ brand-graph): Cothas, Blue Tokai, Sleepy Owl, Bru, Nescafe, Cavin's (coffee);
  Kinley, Bisleri, Schweppes, Paper Boat, Jameson, Bindu, Jimmy's, Gunsberg, Monin, Bombay Banta,
  Dobra (soda); Gatorade, O'cean, Powerade, Fast&Up, Prolyte (hydration); Aquafina, Himalayan,
  Evian, Backbay Aqua, Aava (water); Storia, Real Activ, Yu, B Natural, Only Earth, Pluckk (coconut);
  Hamdard, Hershey's, Tang (instant mixes).

## Lesson pattern
Same brand + same size + same pack, BUT a distinguishing flavour/edition/formulation
word that differs → DIFFERENT product. Default-flavour naming (Sprite lime/lemon,
Fanta orange) → SAME. When unsure → hold for review (safe).
