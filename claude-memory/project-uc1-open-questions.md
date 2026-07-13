---
name: project-uc1-open-questions
description: "UC1 (price benchmark) is blocked on 5 spec questions for Yash — mainly \"what is a rival\" + multi-pack handling. Don't build/guess until Yash answers."
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**UC1 (Price benchmark) — open questions for YASH (2026-07-11).** Roshan takes these to Yash; I build EXACTLY to his answers (no guessing — see [[feedback-ask-first-dont-overdesign]]).

Yash's UC1 spec says "compare every product on price per litre... see where you're above RIVALS" but doesn't DEFINE the rival set or pack-comparison basis. Questions:

- **Q1 (biggest) — what is a "RIVAL"?** same subcategory? / same subcategory + same SIZE band? / same subcategory + same FLAVOUR? → this defines who each product is benchmarked against.
- **Q2 — MULTI-PACK handling** (a brand has many packs: Coke 2.25L, 750ml, cans): like-for-like (your 750ml vs rival 750ml) / best-value-per-brand / list every pack (his "every product")?
- **Q3 — "across Blinkit/Instamart/Zepto"**: one ₹/litre per product (cheapest across apps) then rank vs rivals, OR show ₹/litre on each app (overlaps UC2)?
- **Q4 — which PRICE for ₹/litre**: cheapest across apps, or per-app?
- **Q5 — OUTPUT format**: ranked value list · "you're X% above rivals" flag per product · a price index?

**Caveat to tell Yash:** "vs rivals" is limited by SCRAPE COVERAGE — a rival not scraped isn't in the comparison → "above rivals" = above the rivals WE HAVE, not the whole market.

**Current state:** UC1 exists as "rank every product by ₹/unit within subcategory" (per-product, matches Yash's "every product" granularity). What's missing = the "above rivals" flag, which needs Q1's answer. UC2 (parity) is done + fine.
