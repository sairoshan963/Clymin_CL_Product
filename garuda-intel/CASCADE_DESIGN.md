# Garuda · Hard-Case Cascade (AI agent + Web + VLM)

**Purpose:** decide every uncertain pair into one of three honest states — **matched**, **single**, or **held** —
so that no product is ever *claimed* to be app-exclusive without being checked.
`single` is a client-facing claim ("nobody else sells this"); it must be **earned**, never assumed.

---

## The flow

```
EVERY candidate pair
        │
        ▼
 ① 2 AI JUDGES  (neutral + adversarial · text + image score)
        ├── both say SAME       →  MATCHED                     ✅
        ├── both say DIFFERENT  →  SINGLE (claim now EARNED)   ✅
        └── they DISAGREE       →  the HARD pile  ───────────┐
                                                             │
        ┌────────────────────────────────────────────────────┘
        ▼
 ② THREE INDEPENDENT CHECKS on the hard pile
        1. FRESH AI AGENT   — a clean reasoner, NOT the deadlocked judges
        2. WEB SEARCH       — outside-world fact (is X the same product as Y?)
        3. VLM (Qwen2.5-VL) — reads the actual PACK (flavour / variant / pack-count)
        │
        ▼
 ③ COMBINE
        all/most agree SAME       →  MATCHED
        all/most agree DIFFERENT  →  SINGLE
        still split               →  HELD  →  human review
```

## Why this shape

- **The 2 judges settle ~93%** (measured on 342 pairs: 55.8% both-same, 37.1% both-different, **7.0% disagree**).
  So the expensive checks only ever touch ~7% of pairs.
- **On the hard pile, one extra opinion is not enough** — the judges already deadlocked there. So we bring
  **three genuinely different kinds of evidence**, not three restatements of the same reasoning:
  | Check | Evidence type |
  |---|---|
  | fresh AI agent | product reasoning (clean, not carrying the deadlock) |
  | web search | external fact about the product |
  | VLM | what the physical pack actually says |
- **A fresh agent, not the same judges** — the original two are already stuck; re-asking them adds nothing.

## Cost shape

- Judges = Claude (session-limited) → run on everything, but they're the cheap first line.
- **VLM = LOCAL (Qwen2.5-VL-3B on CPU) → no Claude limit**, so the hard pile costs nothing to look at.
- Web = rate-limited → only when the VLM can't read the pack.
- Human = scarcest → only the final few.

## The three outcomes (all are wins)

| Outcome | Meaning | Value |
|---|---|---|
| **MATCHED** | checks agree it's one product | recall ↑ |
| **SINGLE** | checks agree they're different | the "only 1 app" claim is now **proven** |
| **HELD** | checks still split | honest unknown → human; never faked |

## Rules that do not bend

1. `single` is only assigned when a check actually confirmed no counterpart. Otherwise → **held**.
2. Image/VLM never *overrides* a hard fact (size, sugar, real flavour conflict) — those gates stay mandatory.
3. Nothing is auto-accepted on one signal alone; the hard pile needs agreement across independent checks.
4. Held is a feature, not a failure — forcing the last ambiguous cases would create false matches.

## Build order

1. **Validate the VLM first** — can Qwen actually read our product packs? Test it on pairs the judges already
   decided (known answer key). If it can't read Indian FMCG packs reliably, the VLM leg is not usable and we
   say so before building on it.
2. Wire the fresh-agent + web checks.
3. Combine → matched / single / held.
4. Measure against the frozen `image-embedded-integrated` baseline (672 → 801).
