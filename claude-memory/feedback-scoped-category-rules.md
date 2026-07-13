---
name: feedback-scoped-category-rules
description: "Two kinds of \"hardcode\" — scoped category RULES/knowledge (in veda) are GOOD & needed; only per-product hand-typed verdicts are the BAD kind. Every decision affects ALL categories → scope rules + test across."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's refinement of the no-hardcode stance (2026-07-10): **pure zero-hardcode is unrealistic — we need SOME category-specific handling to survive.** The key is distinguishing two things:

- ✅ **GOOD — category KNOWLEDGE / RULES in veda:** scoped, documented, reusable (e.g. "water: Vedica = premium tier", "juices: blank flavour = ambiguous → hold"). This is the veda/config layer. KEEP these. It is NOT the bad hardcode.
- ❌ **BAD — per-product hand-typed verdicts:** brittle per-case hacks like "CLY0000139 = different" that don't scale and caused the fake-100 ([[feedback-no-silent-shortcuts]]). KILL these.

So "no hardcode" really means **"no brittle per-CASE hacks," NOT "no category knowledge."**

**Why it matters:** every matching decision affects ALL categories — a change that helps soft-drinks (blank-flavour = match) can HURT juices (over-merge "Real Fruit Juice" with "Real Mango"). So:
1. **Scope** category-specific rules (a water rule stays in water, doesn't leak to juices).
2. **Test across categories** before trusting a change (measure, don't assume).
3. **Prefer GENERAL / data-driven rules** (e.g. blank-flavour: single-flavour brand → match, multi-flavour brand → hold — adapts per brand automatically); use a scoped category config only where a general rule can't reach.

Ties to [[feedback-no-hardcodes-at-scale]] (the original), refined: kill per-case hacks, but scoped category rules are welcome and necessary.
