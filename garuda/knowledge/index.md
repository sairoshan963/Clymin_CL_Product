# Garuda Knowledge — Index (the library catalog)

> As the library grows, this is the map. Agents read the index, then open only
> the relevant page(s) — never the whole library (context budget).

## Two axes of learning
- **PLATFORM learning** (`platforms/*.md`) = HOW each platform structures data. Category-INDEPENDENT → learn once, REUSE for every new category. Extractors are platform-specific but category-generic (just change the folder path).
- **CATEGORY learning** (`meta-patterns.md`, later `meta-patterns/mapping/<category>.md`) = variants, brands, pack quirks specific to a category → grows per category.

## Files
- `conventions.md` — the shared data contract (schemas, units, output formats).
- `platforms/blinkit.md · instamart.md · zepto.md` — per-platform extraction patterns (REUSABLE across all categories). ✨
- `decisions.md` — append-only decision log (D-001 … ).
- `meta-patterns.md` — accumulated lessons (OBS = observations, MAP = fixes/anti-patterns).
- `index.md` — this catalog.
- `../tests/regression_test.py` — encodes lessons as CHECKS so fixed bugs never silently return.

## New-category playbook (the payoff of platform learning)
1. Extraction → REUSE the 3 platform extractors as-is; just point at the new category's folders (read `platforms/*.md`). No relearning.
2. Mapping → learn the new category's variants/brands (add to a category page).
3. Run pipeline → guards → add any new lessons → extend regression test.

## Lessons learned so far (soft-drinks, Bangalore 560001)

### Extraction (per platform)
| id | platform | lesson |
|---|---|---|
| OBS-001/002/003 | blinkit | products nested in widgets · dedupe by id · multipacks are separate SKUs |
| OBS-004/007 | instamart | deep Swiggy "Gandalf" nesting · richest fields (real brandName) |
| OBS-005/009 | zepto | HTML Next.js RSC (no BeautifulSoup) · prices in PAISE (÷100) |
| OBS-006 | all | fields not uniform (some miss MRP) → use null |
| OBS-010 | all | counts: blinkit 336 · instamart 29 · zepto 32 |

### Mapping
| id | lesson | status |
|---|---|---|
| OBS-008 | category granularity differs (blinkit broad, others narrow) | note |
| OBS-011 | missing brand on blinkit long-tail is expected | note |
| OBS-012 | 0 three-way matches legit (Diet ≠ Zero naming) | note |
| MAP-001 | hyphen brand-match bug | FIXED |
| MAP-002 | variant vocab missed "no sugar" (merged zero+regular) | FIXED |
| MAP-003 | implausible per-100ml price = pack/size data issue → auto-quarantine | FIXED |
| MAP-004 | brand labels differ ("Coke Zero" vs "Coca-Cola") → missed match | TODO (brand-family alias) |

## When it grows
Split `meta-patterns.md` into `meta-patterns/extraction/<platform>.md` and
`meta-patterns/mapping/<category>.md`; keep this index as the catalog. Measure by
coverage (platforms × categories × patterns), not page-count.
