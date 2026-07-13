---
name: knowledge-rules-vs-ai-layers
description: Why rule-based .py has a ceiling and how the AI layer on top delivers accuracy at scale
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Roshan's recurring fear (valid & architecturally correct):** the rule-based `.py` files (mapper thresholds, variant vocab, flavour lists) are effectively hardcoded → they always have a residual error (~"±10%") → they can't reach the needed accuracy alone, and he worries they can't scale.

**The resolution — Narada has TWO engines, each doing what it's best at:**
- **`.py` RULES = the SCALE engine.** Fast, cheap, count-independent (sub-second, handles millions via blocking). Its job is SPEED + coverage of the clear ~90%, NOT final accuracy. It's EXPECTED and FINE that rules have residual error — that is not their job to fix.
- **AI AGENT = the ACCURACY engine.** NOT hardcoded — it UNDERSTANDS (cherry≠plain, focus≠performance, "Pepsi Imported"=7UP's maker). It sits ON TOP of the rules, catches the rules' ~10% error, and only AI-CERTIFIED matches are shown. PROVEN: the independent AI audit caught error CLY0000392 that the rules + first pass missed (MAP-008).
- **MEASUREMENT (ground-truth) = the PROOF.** Turns "certified" into a real % (>95%).

**Direct answer to "can .py scale?":** `.py` alone scales for SPEED but PLATEAUS on ACCURACY (fear is right). `.py` (fast mass) + AI (judgment/verify) + measurement = scales AND is accurate. The ±10% of the rules never reaches Roshan because the AI catches it first.

**Mental model:** `.py` = skeleton (does the mass cheaply at scale); AI = brain (judges the hard part + verifies so the shown result is accurate). Cost stays bounded: rules run on everything (cheap); AI runs on the uncertain subset + verifying matches (small %), not all rows.

So: never rely on `.py` rules for final accuracy — that's the AI layer's job.

**PLUGGED IN (D-021, 2026-07-08):** the .py code now READS its knowledge FROM narada-veda (single source), not hardcoded. `narada-veda/data/brand-aliases.json` + `variant-config.json` (machine-readable) + `narada/src/veda.py` loader. normalizer reads brand aliases; mapper reads flavours/tokens/price-ratio — all from veda. veda has TWO forms: .md (human/AI) + data/*.json (code). Verified: 15/15 regression, 100% precision+recall. Effect: veda is now the BRAIN the engine runs on — update veda's json (new brand/flavour) → code auto-uses it next run, no code change → the learning loop is REAL. This fixed the hardcode/drift gap. Ties to [[feedback-mapping-accuracy-first]], [[feedback-double-verify-matches]], [[feedback-no-hardcodes-at-scale]].
