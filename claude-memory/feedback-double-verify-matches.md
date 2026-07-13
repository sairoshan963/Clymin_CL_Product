---
name: feedback-double-verify-matches
description: Every trusted match must be verified by an agent TWICE (independent passes) before Roshan sees it
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**NORTH STAR (Roshan's core requirement):** EVERY data row Roshan sees must be **AI-verified / AI-certified**. Accuracy is goal #1 — time and AI cost are NOT constraints. Simple statement: "every row I see = AI-certified match data." Claude committed YES.
- Process guarantee (100%): only AI-certified matches reach the trusted view; uncertain ones held back → Roshan never sees an uncertified row.
- Honest boundary: "AI-verified" = very accurate (measured), NOT literally 100%-infallible (no honest system promises that). So we MEASURE certification accuracy vs ground-truth and show the real % (e.g. "certified, 97%"), and ERR toward holding back → shown rows are the safest subset.
- Since cost/time no object: Pass-2 = a full LIVE AI agent (even multiple independent passes, majority must agree); held-back queue also handled by AI.

Roshan's requirement: **every match in the mapped output must be REVIEWED & VERIFIED by an agent TWICE (two independent passes) before it is shown to him as trusted.** A wrong match shown to a client is very costly, so the verification cost is worth it.

**Why:** the product's value = trust. One wrong match/insight shown to a client can lose the account. So the bar for "trusted output Roshan/Yash/clients see" is high: double independent agent verification. (This is the adversarial-verify pattern — brahma-style; ties to [[feedback-mapping-accuracy-first]].)

**How to apply — the double-verify gate:**
- Rules do the cheap first-pass matching → candidate matches.
- Then TWO INDEPENDENT agent passes on each MATCHED row (different angles: #1 confirm "are these the same?", #2 adversarial "try to refute"). They must be independent so they don't share a blind spot.
- BOTH must confirm → the match is "verified/trusted" → Roshan sees it.
- Either disputes → quarantined to a separate "needs-review" file → NEVER shown as trusted.
- Cost is BOUNDED: only verify MATCHED rows (cross-platform), not the many single-platform rows (nothing to verify). ~2 agent calls × matched rows.
- Caveat: agents reason over OUR data (names/prices), not the real apps → still measure verified output against the human ground-truth; double-verify reduces but doesn't eliminate error.
- In production this = 2 automated LLM calls per matched row; in dev, Claude acts as the two reviewers.

Outcome: the mapped CSV Roshan opens shows ONLY double-verified matches. This is the trusted-output gate. See [[project-mapping-core]].

**SCALE TRUTH (Roshan's point):** at scale/DAILY, humans CANNOT review everything → the AGENT double-verify must be the PRIMARY verifier (that's why it must be powerful; target >95%). Humans are OFF the hot path. But ">95%" must be MEASURED, not believed:
- Agent double-verify auto-decides the mass: both agree → trusted; both refute → reject; DISAGREE → tiny human queue.
- Humans do only two bounded things (NOT the daily flood): (1) resolve rare agent DISAGREEMENTS, (2) audit a small daily SAMPLE (~100 rows) vs reality → this MEASURES real accuracy and PROVES >95%.
- The audit sample is what LICENSES trusting the agent on the millions not reviewed. "Believe 95%" → "proven 96%".
- Every human disagreement-resolution → a rule/lesson → fewer disagreements → agent more powerful → human effort → near-zero (compounding). Ties to [[feedback-mapping-accuracy-first]] (measure, don't assume) + [[project-narada-evolution-vision]].
