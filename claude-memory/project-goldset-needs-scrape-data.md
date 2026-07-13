---
name: project-goldset-needs-scrape-data
description: "To build the answer key (gold set) WITHOUT humans, we need EXTRA SCRAPED FIELDS — barcode/FSSAI/exact-weight/manufacturer — which make matching PROVABLE (a fact) not judged (an opinion)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Key insight (2026-07-11):** A fully-autonomous answer key (gold set / ground truth) — built WITHOUT human labeling — is blocked by **DATA, not algorithm.**

**Why:** a pure-AI answer key (an AI blind-labeler grading the engine's AI matches) has **correlated-error risk** (AI agreeing with AI, not with reality). So it stays "provisional," never fully certified, without an outside anchor. See [[project-ai-judge-milestone]] (biscuits/chips are provisional for exactly this reason).

**The fix = EXTRA HARD IDENTIFIERS in Akash's scrape** (the Elon "reality as the label" move, see [[feedback-elon-discipline]]):
- **BARCODE (EAN/UPC/GTIN)** — same barcode = same product, PROVABLY. Zero judgment.
- **FSSAI license number** — Roshan flagged this early ("FSSAI id is common across platforms"). Same FSSAI ⇒ same maker/product.
- **exact net weight (g/ml)** + **manufacturer** name.

With these, matching AND the answer key become **MEASUREMENT (a fact)**, not **JUDGMENT (an opinion)** → no human needed AND no AI-vs-AI correlation problem. Where the hard ID exists → provable/instant; where absent → fall back to the current stack (AI-judge + web-sample + hold-if-unsure).

**ACTION:** ask **Akash** to add **barcode / FSSAI / net-weight / manufacturer** to the scrape. Current Blinkit/Instamart/Zepto scrape is thin on these (Blinkit gives almost no structured fields). This is the single highest-leverage data ask — it turns "judged ~100%" into "PROVABLY 100%, no human." Also the enabler for the future barcode-matching + self-supervised-gold-set (Sundar-style) path.
