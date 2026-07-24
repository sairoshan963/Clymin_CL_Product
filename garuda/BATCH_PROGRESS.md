# Batch Progress — SMALL batch (10 subcats)   ·   resumable across account/session switches

**RESUME RULE (any session, any account):** read this file + `garuda/BATCH_ROLLOUT_PLAN.md`, then continue from
the **first `⬜ pending`** row below. Everything above it is already done (GREEN shelf + published to the hub).

**UPDATE RULE:** the moment a subcat finishes (gate GREEN + published to INDEX), flip its box to `✅ done` and
fill in the shelf path + any edge case. This file is committed after each subcat, so a fresh session on a
different account always sees the true state. A switch MID-subcat costs at most **re-doing that ONE subcat** —
completed shelves are never lost.

**STATUS:** 🔄 RUNNING — 2/10 done (tomato-ketchup, jam-spreads). Recipe proven + corrected (3 gaps fixed:
pack_resolver step, its ORDER after stage3_group, and the matched>0 guard). Resume from row 3 (dates).

| # | subcat | raw category | status | shelf | notes |
|---|--------|--------------|--------|-------|-------|
| 1 | tomato-ketchup | sauces-spreads | ✅ done | sauces-spreads/tomato-ketchup | 77 prod · 53 matched · 21 only-you · GREEN. Found 2 recipe gaps (below). form_matters=false (provisional). Zepto/Blinkit over-scope → 46 ketchup + 31 other sauces (type-gate separates). |
| 2 | jam-spreads | sauces-spreads | ✅ done | sauces-spreads/jam-spreads | 169 prod · 71 matched · 92 only-you · GREEN. HEAVY over-scope (only 52/171 jam; 45 mayo, +choc/nut/PB/honey) — type-gate separates. form_matters=false. Hit the pack_resolver ORDER bug (fixed). |
| 3 | dates | dry-fruits-cereals | ⬜ pending | — | |
| 4 | atta | atta-rice-dal | ⬜ pending | — | |
| 5 | peanut-butter | sauces-spreads | ⬜ pending | — | protein% name-facet |
| 6 | corn-flakes | dry-fruits-cereals | ⬜ pending | — | |
| 7 | rice | atta-rice-dal | ⬜ pending | — | basmati grade |
| 8 | muesli-granola | dry-fruits-cereals | ⬜ pending | — | |
| 9 | ice-cream tubs | ice-creams-more | ⬜ pending | — | ml/L + flavour |
| 10 | ice-cream cones | ice-creams-more | ⬜ pending | — | count-based multipacks |

Legend: `⬜ pending` · `🔄 in-progress` · `✅ done` · `⚠ needs-setup` · `🔎 edge-case-surfaced`
