---
name: feedback-mapping-accuracy-first
description: Mapping accuracy is THE top priority — it gates everything; make it exact before building more
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's directive (emphatic): **the mapping engine is the BRAIN of the product. If mapping fails, everything downstream (use-cases, benchmarks, alerts, dashboards) is confidently WRONG and wasted.** So mapping accuracy GATES everything — we need EXACT results.

**Why:** wrong mapping → wrong insights → client loses trust → dead product. Mapping correctness is non-negotiable and comes before expanding use-cases or the product layer.

**How to apply:**
- Don't over-invest in downstream (use-case suite, dashboards) until mapping is PROVABLY exact. Focus effort on mapping quality.
- "EXACT" = high PRECISION (no wrong matches — the dangerous kind; we're strong here, 0 wrong) AND high RECALL (no missed matches — we have gaps: OBS-014 brand-label, single-vs-unmatched, normalization gaps).
- We CAN'T yet prove it's exact: accuracy is "100% of only 8 pairs" — too small. FIRST grow the ground-truth to ~100+ pairs (same & different, both subcategories) to get a trustworthy precision/recall number.
- Then close recall gaps (brand-label fallback, platform-wide presence check, normalization), keep precision ~100% (guards + adversarial verify), and LOCK every fix in regression + ground-truth.
- Only when mapping is provably exact → build the use-case suite on top.

Ties to [[project-mapping-core]] (mapping = the hard nut) and [[project-narada-evolution-vision]]. This overrides the "grow use-cases 1→N" impulse until mapping is proven.
