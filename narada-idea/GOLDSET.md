# 📋 The Gold Set — how we PROVE accuracy

> The gold set is Narada's **answer key** — human-verified truth we grade the engine against.
> It's what turns *"trust us, it's accurate"* into *"measured: 100% precision."*

---

## What it is

A set of product **pairs** where a **human** marked the truth:

```
   Product A (Blinkit)  ×  Product B (Zepto)   →   human says:  SAME  /  DIFFERENT
```

That human judgment is the **ground truth**. Narada is scored against it.

---

## Why it exists (the purpose)

```
  Without a gold set:  "Narada is accurate."          ← a claim (unprovable)
  With a gold set:     "100% precision, 84% recall."  ← a measured fact
```

| Purpose | What it gives us |
|---------|------------------|
| **Measure** | grades the engine → precision & recall numbers |
| **Stay honest** | the engine can't grade itself (circular) — the human answer key is the outside truth |
| **Steer** | the number says where to invest: recall low → vision-AI; precision low → hold more |
| **Catch regressions** | if a change quietly drops accuracy, the score reveals it |

---

## The analogy 🎯

```
   Narada         =  the student taking the exam  (matching products)
   Gold set       =  the teacher's answer key
   score_all.py   =  grading the exam → the %
```

A student shouting *"I scored 100%!"* means nothing **without an answer key.**
The gold set is that answer key.

---

## How it flows (the only manual step in the whole project)

```
  build_goldset.py                       score_all.py
        │                                     ▲
        ▼                                     │
  ┌───────────────────┐   👤 human      ┌───────────────────┐
  │ SAME/DIFF checklist│──  ticks   ──► │ ground_truth_*.json│──► precision + recall
  │ (pairs + images)  │   TRUTH column  │  (the answer key) │     vs the bar
  └───────────────────┘                 └───────────────────┘
                                              (P ≥ 99% · R ≥ 70%)
```

The human step is ~30 minutes per category — and it's the **highest-leverage 30 minutes**
in the project: it converts the whole thing from "believe me" to "proven."

---

## What the two numbers mean

| Metric | Definition | Today |
|--------|------------|-------|
| **Precision** | of the matches Narada **showed**, how many the human confirms are truly SAME | **100%** (never show a wrong one) |
| **Recall** | of all pairs the human marked SAME, how many Narada **caught** | **84%** (rest held back / to recover) |

> Precision is the **trust** metric (a wrong match loses a client). Recall is the **coverage**
> metric (grows over time). We optimize precision first, then lift recall.

---

## Why this matters for the pitch

> A skeptical CTO's first question is *"how do you know it's accurate?"*
> The gold set is the answer: **an independent human answer key, and a published number.**
> That's the difference between a demo and a product.
