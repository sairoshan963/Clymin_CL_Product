# Glossary — plain-language definitions (read this if any term is unfamiliar)

Every domain term used across the KT, explained simply. Grouped by area.

## Core architecture
| Term | Plain meaning |
| --- | --- |
| **Mapping engine** | The "identity" engine. Answers *"is this listing the same real-world product as that one, across platforms?"* Turns messy per-platform listings into clean **master products**. |
| **Rival engine** | The "competition" engine. Answers *"which OTHER products would a shopper buy instead of this one?"* (substitutability). Also acts as the **QA layer** of the mapping engine. |
| **Two-engine separation** | The rule that these are kept strictly apart: the rival engine only *reads* mapping output, never writes it, never imports mapping code. Conflating them caused real bugs. |
| **Stage** | One step in an engine's pipeline (e.g. extract, normalize, map). Each stage has a clear input and output. |
| **veda** | The **knowledge layer** — cumulative, config-driven files (brand registries, label caches, form vocabularies, size/price bands, per-shelf tunables). This is what makes the engines *compound*: day-1 rough → day-100 sharp. `garuda-veda` (mapping) and `garuda-rival-veda` (rival). |

## Data
| Term | Plain meaning |
| --- | --- |
| **Platform** | A quick-commerce app: Blinkit, Zepto, or Swiggy Instamart. Each has its OWN catalog structure. |
| **Listing** | One product as it appears on ONE platform (one platform's SKU). The same real product has a different listing on each platform. |
| **(Master) product** | One record for one real-world product, linked to its listing on each platform. The mapping engine's output. |
| **Subcategory** | The unit of processing (e.g. `soft-drinks`, `tomato-ketchup`). The whole pipeline runs one subcategory at a time, driven by `GARUDA_SUBCAT`. |
| **Category / shelf** | A group of subcategories (e.g. `sauces-spreads`); "shelf" is used loosely for one subcategory's output. |
| **Snapshot** | One point-in-time data pull, stamped with location + date. The current dataset is a **single snapshot** (Bangalore 560001, ~2026-06-29), not a live feed. |
| **Pod** | A single dark store / fulfillment location. Pods aggregate to cities. (A product-layer term; the current data is city-level.) |

## Mapping-engine terms
| Term | Plain meaning |
| --- | --- |
| **Extract (stage 1)** | Per-platform parsers that turn each app's raw response into clean listing rows. |
| **Normalize** | Standardize attributes across platforms: brand, size/units, form, and derived fields like `canonical_brand` and `company`. |
| **norm_brand** | The raw normalized brand string — historically inconsistent (the same brand spelled several ways), which caused "a product rivalling itself". |
| **canonical_brand** | The *corrected* single brand value (collapses the `norm_brand` variants). The fix for the self-rival bug. |
| **Embed / CLIP** | Turn each product IMAGE into a numeric vector (using the CLIP model) so images can act as a witness to whether two listings are the same product. |
| **Map (mapper)** | Group listings that are the same product into one master product. |
| **Dedup** | Remove double-counting: the same product often appears on 2+ shelves, so per-shelf sums double-count. Only the deduped global view gives a legal total. |
| **AI judge / double-verify** | Before a match is trusted, two independent AI passes (one neutral, one adversarial) must agree. Disagreements are held. |
| **Cascade** | The promote/hold logic (e.g. a match needs to pass 2-of-3 to be shown; the rest are quarantined). |
| **Publish gate** | An automated check that must be **GREEN** before anything is shown to a stakeholder — verifies consistency, counts reconcile, tests pass, dedup is fresh. |
| **Gold-set** | A hand-verified answer key used to prove the engine's precision/recall, so a change can't silently regress accuracy. |

## Rival-engine terms
| Term | Plain meaning |
| --- | --- |
| **Substitutability** | The test for a rival: would a shopper buy Y instead of X? Judged across need, type, flavour, size band, price tier, occasion, brand. |
| **same_family** | The check that two products are the *same* brand/line (so they're NOT counted as rivals of each other). Symmetric. |
| **type / flavour / form / sugar-tier** | The segment attributes a rival must MATCH on (a ketchup rivals a ketchup, chocolate rivals chocolate, etc.). |
| **size band** | The per-unit size window a rival must fall within (data-derived per shelf, e.g. ±15%). |
| **price tier** | The per-unit price window a rival must fall within (kills a ₹100-vs-₹300 false rival). |
| **pack occasion** | Single-vs-multipack: a single competes with singles, a multipack with multipacks. |
| **pack-resolver** | Works out the per-UNIT size and price for multipacks (a 12-pack vs a 6-pack compare on the same per-unit basis). |
| **form gate** | When pack *form* is a real competitive distinction on a shelf (e.g. glass bottle vs pouch at very different price/gram), products must share form to be rivals. Controlled by `form_matters` per shelf. |
| **name-facet** | A segment attribute read from the product NAME (e.g. cocoa % for chocolate, "no added sugar" for ice-cream, "high protein" for muesli). Config-declared; gates rivals into segments. |
| **Buckets** (the output states of each product): | |
| &nbsp;&nbsp;• **matched** | Has genuine same-segment rivals. |
| &nbsp;&nbsp;• **uncontested / "only you"** | Found no rival at all — a claim the client sees, so it must be EARNED. |
| &nbsp;&nbsp;• **cross-tier-only** | Has rivals, but only in a different price tier (cheaper/pricier alternatives exist). |
| &nbsp;&nbsp;• **form-unconfirmed** | Held because form couldn't be confirmed (never claimed "only you"). |
| &nbsp;&nbsp;• **missing-data** | Held because per-unit size/price couldn't be resolved (never scored). |
| &nbsp;&nbsp;• **duplicate** | Held because it's a near-duplicate of a contested product (so its "only you" isn't earned). |
| **Gate (rival)** | An independent consistency check that RE-DERIVES the rival rules and confirms the output holds (green = consistent). |
| **Stage-6 QA audit** | A "think-like-a-skeptic" pass that asks *does this rival make sense in the real world?* — catches correctness issues the gate (which only checks arithmetic) cannot. |

## Principles (shorthand you'll see everywhere)
| Term | Plain meaning |
| --- | --- |
| **GREEN ≠ CLEAN** | Passing the gate proves *consistency*, not *correctness*. Real correctness needs a consumer/QA that asks if the answer makes sense. |
| **Blank beats wrong** | An unknown value stays empty; never guess to fill a field. |
| **Single must be earned** | Never claim "only you" (a product is uncontested) unless it's genuinely verified; otherwise hold it. |
| **Measure, don't assume** | No number that hasn't been computed; verify before saying "done". |
| **Fix the root, not the symptom** | Recurring problem = upstream cause; every fix = rule + automated guard + regression test. |
| **Rules for scale, AI for accuracy** | Deterministic rules handle ~90% cheaply; AI (judges, vision, labelling) catches the residual errors. |
| **Config, not hardcodes** | Per-subcategory tunables in config; the engine carries no category names; a new category is config + a run. |
| **Verify before you fix** | An AI-flagged issue is a hypothesis — confirm it's real before changing code (false alarms happen). |
| **The counting rule** | Never sum per-subcategory files for a headline total (the same product sits on 2+ shelves → double-counts). Only the deduped global view is a legal total. |

## Product / dashboard terms
| Term | Plain meaning |
| --- | --- |
| **Listed** | A product has catalog presence in a city (appears on listing surfaces / its page is reachable). |
| **Dark** | Listed but out of stock. |
| **Delisting** | Was listed, now absent across confirmed scans — the alarm state. |
| **Coverage** | Listed cells ÷ expected cells (expected = claimed SKUs × platforms × chosen cities). |
| **Widget primitive** | One of the six allowed dashboard building blocks: KPI card, trend line, heatmap grid, event table, ranked list, matrix. |
| **Drill grammar** | Every number clicks down: KPI ("is anything broken") → breakdown ("where") → record ("exactly which SKU × platform × city"). |
