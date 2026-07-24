# Batch Progress — SMALL batch (10 subcats)   ·   resumable across account/session switches

**RESUME RULE (any session, any account):** read this file + `garuda/BATCH_ROLLOUT_PLAN.md`, then continue from
the **first `⬜ pending`** row below. Everything above it is already done (GREEN shelf + published to the hub).

**UPDATE RULE:** the moment a subcat finishes (gate GREEN + published to INDEX), flip its box to `✅ done` and
fill in the shelf path + any edge case. This file is committed after each subcat, so a fresh session on a
different account always sees the true state. A switch MID-subcat costs at most **re-doing that ONE subcat** —
completed shelves are never lost.

**STATUS:** ✅ COMPLETE — 10/10 done, all GREEN, all matched>0, all published to INDEX.html (hub now 19 shelves:
9 Phase-1 + 10 new). Matches spot-checked same-type+same-flavour. Recipe proven + corrected (3 gaps fixed).
Remaining decisions for Yash: form_matters on these shelves (C6), price-tier width (C7), platform over-scope (D5).

| # | subcat | raw category | status | shelf | notes |
|---|--------|--------------|--------|-------|-------|
| 1 | tomato-ketchup | sauces-spreads | ✅ done | sauces-spreads/tomato-ketchup | 83 prod · 46 matched · 34 only-you · GREEN. **form_matters=TRUE (evidence-backed via form-vision)** — within-size 3-7x ₹/100g across glass/pouch/squeeze → form IS a tier; Claude-vision resolved 98 forms; 0 cross-form rivals. Found 2 recipe gaps (below). Over-scope → type-gate separates. |
| 2 | jam-spreads | sauces-spreads | ✅ done | sauces-spreads/jam-spreads | 169 prod · 71 matched · 92 only-you · GREEN. HEAVY over-scope (only 52/171 jam; 45 mayo, +choc/nut/PB/honey) — type-gate separates. form_matters=false. Hit the pack_resolver ORDER bug (fixed). |
| 3 | dates | dry-fruits-cereals | ✅ done | dry-fruits-cereals/dates | 123 prod · 94 matched · GREEN. Zepto lumps dates+seeds → 48 date_snack, type-gate separates. |
| 4 | atta | atta-rice-dal | ✅ done | atta-rice-dal/atta | 97 prod · 83 matched · GREEN. whole-wheat/multigrain/high-protein/low-gi flavours. |
| 5 | peanut-butter | sauces-spreads | ✅ done | sauces-spreads/peanut-butter | 86 prod · 61 matched · GREEN. creamy/crunchy/chocolate/unsweetened; 4 PB-powder as own type. |
| 6 | corn-flakes | dry-fruits-cereals | ✅ done | dry-fruits-cereals/corn-flakes | 87 prod · 51 matched · GREEN. corn_flakes vs flakes_other. |
| 7 | rice | atta-rice-dal | ✅ done | atta-rice-dal/rice | 198 prod · 165 matched · GREEN. basmati vs non-basmati vs brown; variety flavours. |
| 8 | muesli-granola | dry-fruits-cereals | ✅ done | dry-fruits-cereals/muesli-granola | 125 prod · 79 matched · GREEN. muesli/granola/oats; fruit_nut/chocolate. |
| 9 | ice-cream tubs | ice-creams | ✅ done | ice-creams/ice-cream-tubs | 102 prod · 72 matched · GREEN. form pre-isolated by tubs split; ice_cream vs frozen_dessert. |
| 10 | ice-cream cones | ice-creams | ✅ done | ice-creams/ice-cream-cones | 166 prod · 132 matched · GREEN. form=cone constant; flavour-driven. |

Legend: `⬜ pending` · `🔄 in-progress` · `✅ done` · `⚠ needs-setup` · `🔎 edge-case-surfaced`
