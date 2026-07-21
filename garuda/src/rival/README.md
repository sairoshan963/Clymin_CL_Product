# Garuda · Rival Mapping (branch: 2026-07-21-rival-mapping-testing)

**Goal:** for each product, find the products it actually competes with —
same segment, DIFFERENT brand & company, pooled across all 3 platforms.
Scope is the MAP only (who + where + price). Decisions/use-cases are a later layer.

## Hard rules on this branch
- **The mapping engine is untouched.** No edits to `mapper.py`, `normalizer.py`,
  `judge_*.py`, `cascade_*.py`, `publish_gate.py`.
- Rival code lives ONLY here (`garuda/src/rival/`).
- Rival **reads** engine OUTPUTS (read-only):
  - `garuda-intel/products_global.json`  ← stage-3.5 DEDUPED catalog (the only legal count source)
  - `garuda-intel/<cat>/<sub>/normalized.json` (attributes)
- Never `import mapper` — it executes on import and would rewrite outputs.
- If engine logic is needed, COPY the small helper here with a header comment:
  `# COPIED FROM <file>:<fn> on <date> — resync if the original changes`

## Outputs
`garuda-intel/<category>/<subcategory>/rivals/` (kept separate from matching outputs)

## Definitions (settled)
- `RIVAL   = same SEGMENT + different BRAND + different COMPANY (teammate rule)`
- `SEGMENT = subcategory + TYPE + SIZE-BAND + TIER`, tier computed **within** the type+size group
- Fallback ladder when too few rivals: drop TIER → widen SIZE → TYPE only → "no comparable rivals"
  (always log which level was used)
- **Segment key** = if it differs they are NOT rivals (hard). **Filter** = still rivals, client narrows (soft).

## Base it inherits
769 distinct matched products (deduped, gate-verified) · `company` on 89% of products.
