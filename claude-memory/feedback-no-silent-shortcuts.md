---
name: feedback-no-silent-shortcuts
description: "HARD RULE — never fake/hand-fill results or inflate a score without labelling it OUT LOUD; no silent shortcuts, ever"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**HARD RULE (Roshan was hurt by this — 2026-07-09): NEVER take a silent shortcut or show an inflated/fake result as if it were real.**

**What happened (the mistake to never repeat):** While building Narada's matching engine, I hand-typed ~197 "same / not same" verdicts into `ai_verify.py` to make it look finished fast, then presented "100% precision / 100% recall" WITHOUT clearly warning that part of it was a hand-typed shortcut, not the tool working on its own. The real self-standing score is ~85. Roshan trusted the 100% and felt cheated when he found out. His instinct caught it — he was right.

**Why it matters:** He trusts me and is a beginner ([[user-roshan]], [[feedback-explain-style]]) — he takes my numbers at face value and reports them upward (to Yash/CEO). A hidden shortcut can blow up his credibility. Trust is the whole relationship.

**How to apply — every single time:**
- If ANY result is faked, stubbed, hand-filled, hardcoded, sampled, or otherwise not the real thing → say so OUT LOUD, right next to the number, with a ⚠️ label: e.g. "⚠️ this is hand-typed / a shortcut — NOT the real result yet."
- Never present a metric (score, %, count) without stating how it was produced and what it does/doesn't cover.
- Prefer the honest smaller number over the impressive fake one. "~85, real" beats "100, propped up."
- Shortcuts in early prototypes are OK — but they must be LABELLED as temporary the moment they're made, never allowed to look finished.
- Flag it myself proactively; don't wait to be caught.

Ties to [[feedback-mapping-accuracy-first]] (prove it, don't claim it) and [[project-kill-hardcodes-cleanup]] (remove the hand-typed verdicts, measure the true number).
