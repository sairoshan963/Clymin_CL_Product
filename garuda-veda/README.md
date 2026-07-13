# garuda-veda — Garuda's Knowledge Brain (the "MBA notebook")

> The accumulated DOMAIN knowledge Garuda's mapping agents READ to map like an
> experienced human, and WRITE back to as they learn. Separate from the engine
> (`garuda/`) and the output (`garuda-intel/`). "veda" = knowledge.
> (Lives here as a folder now; becomes its own git repo `garuda-veda` at scale.)

---

## What's inside
```
  garuda-veda/
   ├─ README.md            ← this (design + the 6 smart features + fact format)
   ├─ brand-graph.md       ← GLOBAL brand graph (company→brands→sub-brands) [smart #3]
   ├─ precedents.md        ← confirmed HARD cases = few-shot examples [smart #4]
   ├─ GAPS.md              ← self-critique output: "what don't we know yet" [smart #5]
   ├─ shared/              ← UNIVERSAL knowledge (once, all categories)
   │    ├─ variant-rules.md   (zero=no-sugar=sugar-free; zero≠diet≠regular …)
   │    ├─ pack-conventions.md (x4 = pack of 4; 2.25L=2250ml; single≠multipack)
   │    ├─ platforms.md        (Blinkit/Zepto/Instamart personalities)
   │    └─ matching-framework.md (the general "same-product" logic)
   └─ categories/          ← PER-SUBCATEGORY specifics
        <category>/
          ├─ _category.md   (which ATTRIBUTES define "same" in THIS category)
          └─ <subcategory>.md (its brands, flavours/shades, price norms, gotchas)
```
Two layers: **SHARED** (universal, once) + **PER-SUBCATEGORY** (specific brands/attributes).
Each CATEGORY differs on what makes products "the same" (drinks→flavour; cosmetics→shade/SPF) — defined in its `_category.md`.

## The 6 smart features (what makes veda a BRAIN, not a doc folder)
1. **SELF-LEARNING** — every mapping run, the agent PROPOSES new facts it discovered
   (new brand, new alias, new flavour rule) → appended here after confirm → veda grows itself.
2. **CONFIDENCE + PROVENANCE** — every fact carries how sure + where-from + how-often-confirmed
   + since-when. Agent trusts high-confidence facts, re-checks shaky ones. (see Fact Format)
3. **GLOBAL BRAND GRAPH** (`brand-graph.md`) — company→brands→sub-brands, shared across ALL
   categories → learn a brand once, use everywhere (L'Oréal = cosmetics + hair).
4. **PRECEDENT MEMORY** (`precedents.md`) — confirmed hard cases stored as few-shot EXAMPLES
   the AI matcher reads before judging new ones (learns from precedent, like case law).
5. **SELF-CRITIQUE** (`GAPS.md`) — a periodic agent finds veda's blind spots ("thin knowledge
   here", "unconfirmed brand", "untested rule") → generates the next learning tasks.
6. **RETRIEVAL INDEX** (at scale) — a search/embeddings index so the agent pulls only the
   RELEVANT knowledge for the product at hand, not the whole library.

## Fact Format (every knowledge line)
```
  <fact>   [conf: 0.00-1.00 | src: <where learned> | confirmed: N× | since: <date> | status: active|disputed]
  e.g.  "Coke Zero" → coca-cola (zero variant)   [conf: 0.98 | src: instamart+zepto brand | confirmed: 47× | since: 2026-07-07 | status: active]
```
- Facts start LOW confidence, rise as confirmed. Contradictions → status: disputed → self-critique/human resolves.

## How the agent uses veda (READ → map → WRITE)
```
  READ  : shared/ rules + brand-graph + <category>/_category.md + <subcat>.md + relevant precedents
  MAP   : judge matches grounded in that knowledge
  WRITE : propose new facts/precedents (with confidence) → veda grows → next run is smarter
```

## Rules
- Append-only for facts/precedents/decisions (never silently delete; disputes get status flags).
- No per-product hardcoding in the ENGINE — domain knowledge lives HERE, agents read it.
- Everything here is derived from provided data + LLM world-knowledge + human rulings (tagged by src).

---
## 📖 THE WHOLE Q-COMMERCE CI WORKFLOW (read this to understand what Garuda does)
> Garuda watches FMCG brands on the 3 quick-commerce apps (Blinkit, Instamart, Zepto) and turns messy listings
> into trustworthy competitive DECISIONS for a brand. Here is the end-to-end pipeline a newcomer needs:

**The data flows through 5 PARTS:**
1. **CLEAN** (Part 1) — raw scraped listings per app → tidy rows (`{app}_clean.json`). Fields: name, brand, price, MRP, in-stock.
2. **NORMALIZE** (Part 2) — build each product's "ID card" from its messy name: brand · type · flavour · sugar · size · pack
   (`normalized.json`). Uses the veda's brand-graph + flavour/size vocab.
3. **MATCH / SEGMENT** (Part 3) — group products two ways: (a) the SAME product across apps (certified matches, for
   cross-app use cases), and (b) each product's SEGMENT (its competitive basket, `_segments_*.json`) using the veda.
4. **VERIFY** (Part 4) — the honesty gate: rules do the math, then TWO independent AI judges must agree before any
   finding is shown; anything shaky is quarantined with a reason. (This is the trust layer — see UC_AUDIT_LOG.md.)
5. **SHIP** (Part 5) — one clean CSV per use case, per category, location-tagged.

**The 9 USE CASES (the decisions clients pay for), each guarded by the verify gate:**
- UC1 Price benchmark (are you priced above/below rivals, per app) · UC2 Cross-platform parity · UC4 Discount depth ·
  UC5 Fake-MRP detection · UC7 Share-of-shelf · UC10 White-space gaps · UC11 Availability ·
  Pack-size & Format · Platform-coverage.  (Blocked on more data: UC3/6/9 time-series · UC8 rank · UC12 reviews.)

**How the veda powers all of it:** every Part READS the veda (brands, flavours, sizes, variants, families, rivals,
rules) to work like a veteran, and the **veda-agent** (`../garuda/agents/veda-agent.md`) WRITES back what each run
learned — keeping only durable KNOWLEDGE (not per-snapshot numbers). That is the compounding brain.

**KNOWLEDGE (here, veda) vs DATA (in `../garuda-intel/`):** knowledge = what's true across snapshots (a brand's
identity, who competes with whom, the rules). Data = what changes each scrape (prices, stock, counts). Never mix them.

**Onboarding a NEW category:** run `../garuda/src/preflight.py` → it tells you exactly what's ready/missing. Full
recipe in `../garuda/NEW_CATEGORY_READINESS.md`.

## Machine-readable knowledge added 2026-07-13
- `parent_company.json` (139 brands → parent, for sibling detection) · `segment_families.json` (334 segment-types →
  48 families, for rival grouping) · `data/competitor-sets.json` (201 rival segments — who competes with whom).
- Curated + grown by the **veda-agent**. See `../garuda/agents/veda-agent.md`.
