# Batch Progress — SMALL batch (10 subcats)   ·   resumable across account/session switches

**RESUME RULE (any session, any account):** read this file + `garuda/BATCH_ROLLOUT_PLAN.md`, then continue from
the **first `⬜ pending`** row below. Everything above it is already done (GREEN shelf + published to the hub).

**UPDATE RULE:** the moment a subcat finishes (gate GREEN + published to INDEX), flip its box to `✅ done` and
fill in the shelf path + any edge case. This file is committed after each subcat, so a fresh session on a
different account always sees the true state. A switch MID-subcat costs at most **re-doing that ONE subcat** —
completed shelves are never lost.

**STATUS:** ⬜ NOT STARTED — waiting for Roshan's "start" signal.

| # | subcat | raw category | status | shelf | notes |
|---|--------|--------------|--------|-------|-------|
| 1 | tomato-ketchup | sauces-spreads | ⬜ pending | — | PILOT — proves new-category plumbing |
| 2 | jam-spreads | sauces-spreads | ⬜ pending | — | |
| 3 | dates | dry-fruits-cereals | ⬜ pending | — | |
| 4 | atta | atta-rice-dal | ⬜ pending | — | |
| 5 | peanut-butter | sauces-spreads | ⬜ pending | — | protein% name-facet |
| 6 | corn-flakes | dry-fruits-cereals | ⬜ pending | — | |
| 7 | rice | atta-rice-dal | ⬜ pending | — | basmati grade |
| 8 | muesli-granola | dry-fruits-cereals | ⬜ pending | — | |
| 9 | ice-cream tubs | ice-creams-more | ⬜ pending | — | ml/L + flavour |
| 10 | ice-cream cones | ice-creams-more | ⬜ pending | — | count-based multipacks |

Legend: `⬜ pending` · `🔄 in-progress` · `✅ done` · `⚠ needs-setup` · `🔎 edge-case-surfaced`
