---
name: feedback-no-hardcodes-at-scale
description: Narada must avoid per-case hardcodes — build data-driven/config/adaptive for million-scale
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's directive: Narada ([[project-mapping-core]]) will scale to MILLIONS of records across categories/locations, so **avoid small manual hardcodes** — build generic, data-driven logic.

**Why:** per-case hardcodes don't survive scale or new categories/cities; they rot and break. Generic + config + data-derived logic is what makes it scale (ties to [[project-narada-evolution-vision]]: products flow free, only patterns need rules).

**How to apply — 3 tiers:**
- ❌ NEVER: per-case hardcodes (`if name == "7UP Zero": skip`, per-item/per-brand special-casing, hardcoded data values). Dies at scale.
- 🟡 OK but EXTERNALIZE: general rule tables (unit conversions, variant vocab, brand aliases) — keep them, but in CONFIG files, not buried in code, and prefer deriving from data.
- ✅ BEST: data-derived / adaptive. We already derive brands from in-data vocab. Replace magic numbers with adaptive logic — e.g. the current `₹25/100ml` price-sanity threshold is soft-drinks-specific and MUST become category-relative statistical outlier detection at scale (wrong for juice/coffee/premium).

**Concrete de-hardcode TODOs in current Narada code (Phase-1 prototype):** pincode "560001" + folder paths → config; per-100ml threshold 25 → category-aware/statistical; brand alias map + variant vocab → config/data-learned; category→folder mapping → config.

**Pragmatic rule:** small hardcodes are fine in a fast prototype ONLY if tagged "TODO: de-hardcode before scale" — never hardcode a specific data value. Prefer: derive-from-data > config file > hardcoded constant.
