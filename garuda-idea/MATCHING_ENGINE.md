# 🎯 The Matching Agent — how it works & why it's better

> The matching agent is Garuda's brain: it decides whether two listings on different
> platforms are the **same real product**. This is the hard part of the whole business —
> and where our approach genuinely differs from other tools.

---

## 🧠 What the matching agent looks like (inside)

It's not one algorithm — it's **4 layers, each stricter than the last.** A pair must
survive every layer to be shown.

```
   candidate pair
   (Blinkit item  ×  Zepto item)
          │
          ▼
  ┌──────────────────────────────────────────────────────────────┐
  │                      THE MATCHING AGENT                        │
  │                                                                │
  │  LAYER 1 · ATTRIBUTE GATES  (hard — all must agree)           │
  │     brand · size · pack · flavour/variant ───── any fail ───► ❌ NOT a match
  │            │ pass                                              │
  │            ▼                                                   │
  │  LAYER 2 · FUZZY NAME  (Ratcliff–Obershelp)                    │
  │     name similarity → confidence 0.75 – 0.95                   │
  │            │                                                   │
  │            ▼                                                   │
  │  LAYER 3 · PRICE SANITY                                        │
  │     prices disagree ≥ 35% ? ──────────────── yes ───────────► 🔒 hold (review)
  │            │ no                                               │
  │            ▼                                                   │
  │  LAYER 4 · AI VERIFY  (semantic: "truly the same product?")   │
  │     understands flavour-vs-noise, brand-vs-line               │
  │            ├─ unsure  ───────────────────────────────────────► 🔒 needs_review (hidden)
  │            └─ certain ───────────────────────────────────────► ✅ verified (shown)
  └──────────────────────────────────────────────────────────────┘

   + wrapped by a SELF-LEARNING loop: every correction → a permanent rule + test.
```

**The key design choice:** attributes are the **fingerprint** (hard gates); the name only
sets confidence. Names can't override the fingerprint — so "Coke Zero" never matches
"Coke Cherry Zero" just because the words look alike.

---

## ⚔️ Why ours is better — Garuda vs typical matching tools

| Dimension | Typical CI tool | 🟢 Garuda |
|-----------|-----------------|-----------|
| **What it matches on** | name / fuzzy string, or a black-box ML model | **attribute fingerprint FIRST** (brand·size·pack·flavour), name only for confidence |
| **Wrong matches** | fuzzy/ML **over-merge** and get shown | **never shown** — uncertain ones are held (measured **100% precision**) |
| **Uncertainty** | hidden, or shown as if it were fact | **explicitly held** in `needs_review` with a reason |
| **Every match carries** | often just a price | **confidence + reason + 3 product images + 3 live links** |
| **Empty / missing data** | blank cell | **labeled** (not-listed / OOS / white-space / SKU-gap) |
| **Learning** | periodic model retrains | **every correction → a permanent rule + regression test**, cumulative, never forgets |
| **Catches its own mistakes** | manual QA | **17 automated regression tests**, must be green before shipping |
| **Transparency** | black box | **fully open** — rules in `garuda-veda`, every decision logged (D-001…) |
| **Accuracy** | "high" (unproven) | **measured against a human gold set: 100% precision · 92.8% recall** |

---

## 🥇 The 5 things that make it genuinely best-in-class

1. **Fingerprint-first, not name-first** → we don't fall for look-alike names (Coke Zero ≠ Cherry Zero, Monster ≠ Monster Ultra). Most fuzzy/ML matchers do.
2. **Precision-first hold-back** → we would rather *hide* a match than show a wrong one. Trust is the product; one wrong price comparison loses a client.
3. **A brain that compounds** → learn a brand/flavour once, never forget; every mistake becomes a permanent rule. Day-100 Garuda is strictly smarter than day-1. Time is the moat.
4. **It reviews itself** → the regression suite catches regressions *before* a human sees them (it even caught a real one on its first run). Most tools rely on humans to notice.
5. **Provable, not claimed** → we measure against a human answer key and publish the number. "Trust us" → "measured 100% precision."

---

## 🤝 Honest — where we're NOT ahead yet (and the plan)

Being credible means naming the gaps too:

| Area | Status | Plan |
|------|--------|------|
| Data freshness / history | one snapshot | daily/repeated pulls (data team) |
| Multiple locations | one pincode | multi-pincode pulls |
| Scale (millions of SKUs) | proven on one category | blocking already makes it scalable; prove at scale |
| Image / barcode signals | not used yet (barcode unavailable in q-commerce; pHash tested & failed) | **picture-to-picture check on the doubtful "beeps" only** → same=VERIFIED / different=SINGLE. Prototype = Claude's own vision in-chat (small sets); automated vision (`vision_run.py`) is built but NOT switched on — the scale upgrade to lift recall |
| Dashboards / alerts | CSV + HTML | build the delivery layer |

> **The honest read:** on **matching rigor, precision, learning and transparency we're ahead of legacy tools.** Our gaps are **data-breadth and packaging** — not the brain.

---

## The one line
> Others match on names and hope. **We match on a fingerprint, verify with AI, hold back anything uncertain, learn from every correction, check ourselves automatically — and we can prove it: 100% precision, measured.**
