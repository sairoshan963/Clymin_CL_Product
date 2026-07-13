---
name: project-next-session-goal
description: The goal for the next work session — deliver mapping data for ~10 subcategories (no use-cases)
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Next session goal (Roshan will give the "start" command in a few hours, ~2026-07-08):**
- **Deliver MAPPING DATA for ~10 subcategories.** Per subcategory → the AI-certified matched products across the 3 platforms = `narada-intel/<subcat>/verified.csv` (the mapping data) + `needs_review.csv` (held-back). 
- **NO use-cases / benchmarks yet** — just the clean mapping data. (Use-cases come later.)
- **Method:** the LEARN→MAP loop per subcategory (fill narada-veda + map + AI-verify/certify), accuracy-first, only certified matches shown.
- **Then:** Roshan eyeballs/tests the mapping data → if good → sends for review (Yash).

**Prep needed / open:** WHICH 10 subcategories? Claude recommended OPTION A = 10 subcategories WITHIN Cold Drinks & Juices (shared veda/brand overlap → faster+more accurate+coherent; depth-first). Alternative: spread across categories (breadth). To run each, `narada/src/subcategories.py` needs the per-platform folder paths for each subcategory (config) — pre-stage these once the 10 are chosen.

**YASH STRATEGY (Roshan's plan):** Yash has NOT been involved yet. Plan = show him a LIVE WORKING MODEL on THIS laptop (he checks it in person), not a report. Show > tell. So the 10-subcategory mapping data is the DEMO substance. To make the demo land: tell a 5-min STORY (problem: same product 3 names → magic: matched in verified.csv → insight: who's cheapest → proof: AI-certified, measured 100% precision+recall → moat: learns every run via veda). Prep suggestions: build a clean ONE-COMMAND demo view (demo.py) that prints an impressive summary; have verified.csv ready to open; lead with the accuracy number + the moat; show the held-back queue too (integrity). Keep it simple (Yash is checking, not debugging). Build the mapping data + prep the demo flow → then Yash demo → decision.

Done so far: soft-drinks ✅ + energy-drinks ✅ (both mapped, AI-certified, 100% precision+recall on 14 GT pairs). Data is in narada-data/ (local). Reminder: mapping data is location-independent → veda trained here gives accuracy on future locations too.
