# Brand Graph (GLOBAL) — company → brands → sub-brands / aliases  [smart feature #3]

> Shared across ALL categories. Learn a brand ONCE, use it everywhere.
> Format: canonical brand ← aliases/labels seen  [conf | src | confirmed | since | status]
> Aliases are how DIFFERENT platforms label the same brand.

## Beverages
- **coca-cola** (company: The Coca-Cola Company)
  ← "Coca-Cola", "Coca Cola", "Coke", "Coca-Cola Cola"   [conf:0.99 | src:all 3 | confirmed:100+× | since:2026-07-07 | active]
  sub-brands / variants (SEPARATE products, same family):
    · coca-cola (regular)  · coca-cola zero ← "Coke Zero","No Sugar","Zero Sugar"  [conf:0.97]
    · diet coke ← "Diet Coke" (≠ zero)  [conf:0.9]  · coca-cola cherry  · coca-cola vanilla
- **thums up** ← "Thums Up","Thumsup","Thums-Up","Thums Up Cola"  [conf:0.98 | src:all 3 | active]
    · sub: "Thums Up X Force" (zero-sugar line)
- **sprite** ← "Sprite","Sprite Lime","Sprite Lemon"  [conf:0.95 | src:all 3 | active]
    NOTE: for Sprite, "Lime"/"Lemon"/plain = the SAME regular lemon-lime product; "Sprite Zero" is separate.
- **fanta** ← "Fanta","Fanta Orange" (default = orange)  [conf:0.9 | active]
- **pepsi** ← "Pepsi","Pepsi Black"  [conf:0.95]   · 7up ← "7UP","7 Up", ⚠"Pepsi Imported"(manufacturer label!) [conf:0.85 | src:zepto brand quirk]
- **red bull** ← "Red Bull"  [conf:0.98]  · **monster** ← "Monster" (variants: Ultra, Pipeline Punch — SEPARATE) [conf:0.95]
- **gatorade** · **sting** · **predator** · **hell energy** · **schweppes** · **bindu** · **b natural** · **paper boat** · **adrenaline rush**  [seeded, low conf until confirmed]

## Cosmetics (example — grows when that category is added)
- **l'oréal** (also appears in HAIR-CARE → cross-category!) · **lakmé** · **maybelline** · **sugar** · **nykaa**  [conf:0.5 | src:world-knowledge | status:unconfirmed]

_(Agents append new companies/brands/aliases here as discovered — self-learning #1.)_

---
**Full brand list:** this file holds *curated company→brand relationships & confirmed aliases*.
The COMPLETE auto-built list of every brand seen (216 so far, with per-platform labels) lives in
`brand-registry.md` + `data/brands.json` (regenerated each run by build_brand_registry.py).
`data/brand-aliases.json` holds only the EXCEPTIONS (labels that differ across platforms).
