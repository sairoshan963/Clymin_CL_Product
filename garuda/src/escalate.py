#!/usr/bin/env python3
"""
Garuda · ESCALATION LADDER — the single source for "when do we use rules vs AI vs web".

The engine resolves every doubtful decision (a new/unknown word in normalize, or a doubtful match in verify)
through a 4-rung ladder. Each rung fires ONLY when the one above cannot decide — cheap first, expensive last,
and PRECISION-FIRST: when nothing is sure, HOLD (never guess).

    rung 1  RULES        → the confident, structured cases (fast, free)          [LIVE]
    rung 2  CLAUDE (AI)  → doubtful cases Claude can judge from name+attributes   [hook — AI, human-in-loop now]
    rung 3  WEB SEARCH   → the residual Claude does NOT know (new/niche product)   [hook — DORMANT, needs wiring]
    rung 4  HOLD         → even web can't settle it → hold for a human, don't guess [LIVE]

GUARDRAILS (hard rules — do not break):
  • Web is a JUDGE, never a SUPPLIER. It may CONFIRM a fact ("what type is this? / is this the same product?").
    It must NEVER pull a price/MRP/rating/number into our data — every number comes only from Akash's scrape.
  • Web (and Claude) can be INCONCLUSIVE → then rung 4 HOLD. A rung answering "unsure" is not a pass.
  • Any web/AI-based decision must record its evidence (reason/source) for audit.

STATUS (2026-07-15): rungs 1 & 4 are live in code. Rungs 2 (AI) & 3 (web) run HUMAN-IN-THE-LOOP in the prototype —
Claude judges doubtful cases in-chat and, on a new/niche product it doesn't know, does a web search to CONFIRM the
type (verify-only). That works NOW for small volumes. Not built yet = the AUTOMATED hands-free version: `ai_fn`/`web_fn`
calling an LLM / web-search API on their own (needs keys). Until wired they default to None and the ladder safely HOLDS.
Same pattern as vision_run.py: prototype = Claude does it in-chat; automate later for scale.
"""

# A verdict is a dict: {"decision": <value>, "confident": bool, "by": "rule|ai|web|hold", "reason": str}
HOLD = {"decision": None, "confident": False, "by": "hold", "reason": "no rung could decide → held (precision-first)"}


def resolve(item, rule_fn, ai_fn=None, web_fn=None):
    """Run one item down the ladder. Each *_fn returns a verdict dict (or None to pass to the next rung).
    A rung 'decides' only when it returns a verdict with confident=True. Otherwise we fall through → HOLD."""
    # rung 1 — RULES
    v = rule_fn(item)
    if v and v.get("confident"):
        return {**v, "by": "rule"}
    # rung 2 — CLAUDE (AI) on doubt
    if ai_fn is not None:
        v = ai_fn(item)
        if v and v.get("confident"):
            return {**v, "by": "ai"}
    # rung 3 — WEB SEARCH (verify-only) when rules + Claude both failed / unsure
    if web_fn is not None:
        v = web_fn(item)
        if v and v.get("confident"):
            v = _strip_numbers(v)                       # enforce: web confirms facts, never supplies numbers
            return {**v, "by": "web"}
    # rung 4 — HOLD (never guess)
    return dict(HOLD)


def _strip_numbers(v):
    """Guardrail: a web verdict may carry a TYPE/fact, never a price/number to store. Drop any numeric payload."""
    banned = ("price", "mrp", "rating", "discount", "amount", "value")
    v = dict(v)
    for k in list(v):
        if any(b in k.lower() for b in banned):
            v.pop(k, None)
    v.setdefault("reason", "")
    v["reason"] = (v["reason"] + " · web=verify-only (no numbers imported)").strip(" ·")
    return v


# ---- DORMANT hooks (safe defaults) — replace when automating. Both currently return None → ladder holds. ----
def ai_hook_stub(item):
    """Rung 2 placeholder. Today the AI judge is run human-in-the-loop via garuda/agents/match-judge-agent.md.
    To automate: call the LLM with that prompt and return {'decision':..., 'confident':..., 'reason':...}."""
    return None

def web_hook_stub(item):
    """Rung 3 placeholder (DORMANT). To go live: wire a web-search API, ask ONLY 'what type is this / same product?',
    return a verdict WITHOUT any number. Needs an API key (none configured yet)."""
    return None


if __name__ == "__main__":
    # tiny self-test of the ladder wiring (no AI/web — proves rule-pass and hold-fallback work)
    rule_ok = lambda it: {"decision": "cola", "confident": True, "reason": "'cola' in vocab"}
    rule_unsure = lambda it: {"decision": None, "confident": False, "reason": "unknown word"}
    assert resolve("x", rule_ok)["by"] == "rule"
    assert resolve("x", rule_unsure)["by"] == "hold"              # nothing decides → HOLD
    assert resolve("x", rule_unsure, ai_fn=lambda it: {"decision": "kombucha", "confident": True, "reason": "AI knows"})["by"] == "ai"
    # web verdict must not carry a number
    wv = resolve("x", rule_unsure, web_fn=lambda it: {"decision": "kombucha", "confident": True, "reason": "web", "price": 99})
    assert "price" not in wv and wv["by"] == "web"
    print("escalate.py ladder self-test ✓  (rule→ai→web→hold; web numbers stripped)")
