---
name: feedback-ask-first-dont-overdesign
description: "When a REQUIREMENT/SPEC/DESIGN is unclear (what does Yash/client want?), ASK Roshan FIRST — if he doesn't know, HE asks Yash. NEVER guess, over-design, or gold-plate beyond the written spec."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's rule (2026-07-11): **on any REQUIREMENT/SPEC/DESIGN doubt → ASK Roshan first. If he doesn't know, HE asks Yash. Never guess / over-design / gold-plate beyond the written spec.**

**Why:** I over-designed UC1 THREE times in one session — each time building BEYOND Yash's actual spec instead of asking:
1. Assumed ₹/kg for biscuits (Yash's sheet says ₹/100g) — should have read the sheet.
2. Pitched "price-index + like-for-like" — NOT in Yash's UC1 spec (top-CI polish he never asked for).
3. Proposed "best-value-per-brand" collapse — Yash says "compare every PRODUCT" (SKU-level), so collapsing to brand loses what he wants.
→ Pattern: inventing/redesigning when the spec is ambiguous, instead of asking. STOP. Build EXACTLY to spec.

**How to apply — distinguish two doubt types:**
- **FACTUAL / data doubt** (is this the same product? is this SKU real?) → research web + decide myself, don't wait. See [[feedback-research-dont-wait]].
- **SPEC / requirement / design doubt** (what does Yash want? how should this use case work? what's a "rival"?) → **ASK ROSHAN FIRST** (he escalates to Yash). Do NOT invent an answer.

**Build to spec, not beyond it.** When Yash's written spec is enough → build exactly that. When it's ambiguous → surface clear questions for Roshan→Yash, don't fill the gap with my own design. See [[project-usecases-layer]], `narada/USE_CASES.md`.
