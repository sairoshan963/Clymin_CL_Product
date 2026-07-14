# Garuda — Agent-System Review
> Reviewer lens: world-class AI agent-systems architect (agent contracts, orchestration, agent memory, self-improvement, evals).
> Date: 2026-07-13 · Scope: the repo judged *only* as an agent system (not product-market-fit, not entity-resolution engineering — those are in `REVIEW_AND_ROADMAP.md`).
> Review/plan document — no engine code was changed to produce it. Commit it so it travels.

---

## TL;DR
**Grade as an agent system: C− today · A− achievable.**
You built great agent *specs* and a great *knowledge store*, but there is **no live agent at runtime.** The pipeline is deterministic Python + a human hand-filling verdict text files. Wire ONE real model call into the judge (independent) + grade against a frozen gold set, and it becomes a genuine (small) agent system. Bones are strong — this is execution, not redesign.

---

## 1. What actually executes (grepped the whole `src/`)

| Claimed as | File | Reality |
|---|---|---|
| mapper = "**LIVE AI agent** ⭐" (`mapper-agent.md:1`, `AGENTS.md:52`) | `mapper.py` | 100% deterministic: union-find over `same_product()`, hard gates + `SequenceMatcher`/Jaccard, rules from `veda.variant_config()`. **No model call.** The "LIVE AI agent" label is false. |
| match-judge = "two independent AI judges" | `judge_prep.py` → `judge_apply.py` | `judge_prep` writes `judge_<sub>.txt`; a human/Claude types `PAIR n: SAME\|DIFFERENT`; `judge_apply` does `re.match(...)` and intersects two files. The "two judges" = two text files a person fills. |
| ai_verify = "live LLM per match" (`ai_verify.py:3-9`) | `ai_verify.py` | `certified = set(json.load(_judge_certified.json))`. Membership test. Docstring admits DEV=hand-typed, PROD=TODO. |
| vision escalation (`verify-owner-agent.md:37`) | `vision_run.py` | `GEMINI_API_KEY` hook, not wired. Stub. |

**Grep for `messages.create\|anthropic\|openai\|requests.post` in the executable path → 0 hits.** Every "LLM/live" string is in comments/docstrings describing future prod.

**True runtime = deterministic ETL (extract→normalize→map→score) + a human simulating 2–4 agents via text files that regex parsers consume.** The `agents/*.md` are build-specs, not runtimes; nothing loads or dispatches them.

---

## 2. Architecture gaps (what a real agent system has, this lacks)

1. **No live inference in-loop.** Judge/mapper never call a model. The empty socket.
2. **No orchestrator.** Stage order lives in prose + the founder's head; run by hand via `NARADA_SUBCAT=x python3 src/y.py`. No DAG, no dependency graph, no run-state, no idempotent resume. Crash mid-run loses the thread. (Directly contradicts the `CONSTITUTION.md:60` "24/7 event-driven, no manual go" claim.)
3. **No structured I/O contract.** Inter-stage comms = convention-named JSON/CSV files. `judge_apply.py` trusts a regex; one malformed line silently drops a match — no "every candidate got a verdict" assertion.
4. **No retry/escalate in code.** "3 tries then human" (`normalizer-agent.md:26`, `CONSTITUTION.md:26`) is prose, not a loop with an attempt counter/escalation queue.
5. **No tool/permission/token-budget scoping** per agent. Only a `Model:` line.
6. **Eval is self-graded + correlated.** Judge A and Judge B are both Claude on the same evidence → correlated, not independent. Gold set (`ground_truth_*.json`) was AI-assisted and the pipeline is allowed to "correct" it (D-039b). So "100% precision" has no independent oracle. Classic eval leak.
7. **Silent config fallback.** `mapper.py:~57` `except Exception: pass` on missing veda asset; `veda.py:34` same → runs degraded with no alarm. Loads must be loud-on-miss.
8. **Spec↔code drift.** `mapper-agent.md` describes `review_status: auto/agent/human/rejected`; code also emits `single` + price-disagreement quarantine the spec never mentions. Specs maintained by hand, diverge from code.

---

## 3. The crown jewel — knowledge / agent memory (A− on its own)

Genuinely near best-practice, rare for a solo build:
- **Four-homes split** (`narada-data` raw / `narada` engine / `narada-veda` durable knowledge / `narada-intel` per-snapshot output) with the **KEEP-vs-DROP test** ("true next snapshot?") = clean semantic-vs-episodic memory separation. Prices/counts (episodic) forbidden from veda; brand identities/rules (semantic) live there.
- **Provenance + confidence + status lifecycle** on every fact (`conf \| src \| confirmed N× \| since \| status: active\|disputed\|retired`) = proper memory hygiene (trust, dedup, age-out).
- **Two-axis learning**: PLATFORM knowledge (learn once, reuse — `platforms/*.md`) vs CATEGORY knowledge (grows per category). Makes new categories cheap.
- **Machine + human dual encoding** (`parent_company.json`, `segment_families.json`, `competitor-sets.json` + readable `.md`), and it's **actually wired into runtime** (`mapper.py` reads `veda.variant_config()`) — unlike the agents.
- **Self-critique** via `GAPS.md`; idempotent-completeness (builders create only missing pages, never clobber hand-enriched ones).

Shortfalls: **retrieval is "feature #6 at scale" = not built** (whole-`.md`-into-context won't survive 5k brands — needs an embedding/keyword index); **manual write-back** (memory grows because scripts are hand-run); **fragmented** (richest lessons live in `meta-patterns.md` + `lessons_test.py` REJECTS list instead of one canonical veda page).

**This is the moat. Build the company around it.**

---

## 4. Self-improvement loop (B — real, not ceremonial)

"Note + code fix + regression test" (`CONSTITUTION.md:27`) is realized in `tests/lessons_test.py`: 14 hard-won lessons as executable assertions on live outputs — L9 pins 7 reviewed-DIFFERENT pairs (Coke Zero vs Cherry, Monster vs Ultra…) to stay held; L8 conservation; L10 the price-fence rule (D-038); L12/L13 flavour vocab. Error-driven guardrails that actually run.

Short of SOTA: loop is **human-cranked** (no auto-detect→auto-encode); `lessons_test` grades against **current committed outputs**, not a frozen fixture (ground moves if verdicts are re-typed); the REJECTS list is veda knowledge duplicated in a test file (should be generated from `precedents.md`).

---

## 5. Dev-process (building WITH agents) — productive but rotting

71 files in `src/`, visible sediment: `judge_apply` vs `judge_apply_split`, `normalizer` vs `normalize_part2`, `score_all` vs `score_split`, `uc7_*` fork, `make_matches` vs `make_matched`. `_deprecated/`/`_parked/` exist (good instinct) but live dupes still sit in `src/` root → "which is canonical?" is ambiguous. Data (`_cert_members.json`) leaking into `src/`.

Classic agent-assisted-solo signature: each session an agent spins a new file instead of refactoring the old. Discipline to adopt:
1. One canonical file per stage; deletion is part of "done" (supersede + `_deprecated` in the same commit).
2. A `pipeline.py` entrypoint importing canonical modules → dead files become obvious (nothing imports them) → sweep with `vulture`/deadcode in CI.
3. Instruct the coding agent: edit-in-place unless the interface genuinely forks.
4. `lessons_test` + dead-code linter as a pre-commit gate.
5. Move data/JSON out of `src/`.

---

## 6. What to build (ranked, most impactful first)

1. **Wire a real model call in the `NARADA_JUDGE` branch** — `judge()` hits the API with a structured prompt, returns a validated verdict, instead of reading a hand-typed `.txt`. One cheap call = you now have an agent. (The single change.)
2. **Minimal orchestrator (~200 LOC)** — a DAG (stages + deps) + per-`(subcat, snapshot)` run-state ledger + idempotent resume. Prefect/Dagster or Makefile-with-deps to start.
3. **Independent Judge B** (different model / blinded prompt) + **freeze a human/image/weight-backed gold set** (30–50 pairs/subcat), immutable, engine can't edit. Eval runner computes P/R/held-rate every run, fails build on precision regression.
4. **Pydantic/JSON-Schema contracts** at every stage boundary; kill the regex parse; assert completeness (every candidate → a verdict).
5. **Retry/escalate as code** — attempt counter, escalation queue, bounded loop.
6. **veda retrieval** (embedding/keyword index) + **loud-on-miss** loading (kill the bare `except`).
7. **Repo sweep + relabel the 3 "lies"** — mapper = "rule-based" (not "LIVE AI agent"), judge = "human-in-loop today" (not "two independent judges"). One hour of honest relabelling.

---

## 7. What's genuinely well-designed — KEEP

1. **The veda knowledge/memory architecture** — the moat (see §3).
2. **Adversarial double-verify + precision-first decision rule** — Judge A neutral / Judge B skeptic / SHOWN⇔both-SAME / DOUBT→HOLD. Correct LLM-as-judge design; just needs real independent judges behind it.
3. **The encoded self-improvement loop** — `lessons_test.py` (past errors as executable assertions). Most teams talk about this; here it runs.

---

## 8. The one change + convergence

**Route the judge stage through a real, independent model call, graded against a frozen gold set.** That converts "agent-flavored scripts" → a genuine agent system.

**Convergence signal:** three independent reviews — Product Manager, Principal Engineer, Agent-Systems Architect — all pointed at the *same* thing: **the "AI" isn't live yet, and the accuracy grades itself.** Fix that one thing and every grade jumps.

**Grades: TODAY = C− · after the one change (+ orchestrator + independent gold set) = A−.**

---

## 9. Will these changes BREAK the working system? + safe sequence

Honest answer: **most are additive and safe.** The couple that turn a run red aren't breaking the system — they **surface that it was already quietly broken.**

### Two kinds of "break"
- **Real break** = a working thing stops working. Only #1 (if you *rip out* the hand-typed path) and #7 (if you delete the *canonical* file) risk this. Both avoidable.
- **Truth break** = a change makes an already-broken thing finally show an error / the real number (#3, #4, #6). These are WINS — the "100%" dropping to the real ~92%, or a silently-dropped row now throwing, is honesty surfacing, not damage.

### Per-change risk
| # | Change | Breaks demo? | Why |
|---|---|---|---|
| 1 | Real model call in judge | 🟡 No, if additive | Add as a NEW branch next to the hand-typed path; keep old as fallback; compare. Only risky if you replace the working path. |
| 2 | Orchestrator (DAG + run-state) | 🟢 No | Wrapper calling the same scripts in order. No logic change. Worst case → fall back to manual. |
| 3 | Independent Judge B + frozen gold set | 🟢 No (functionally) | Eval change, not pipeline. Engine still runs; only the *number* changes (fake-100 → real). |
| 4 | Schema validation (kill regex) | 🔴 Turns some runs red — on purpose | Rows previously *silently dropped* now throw. Bug surfacing, not new bug. |
| 5 | Retry/escalate as code | 🟢 No | Additive control flow. |
| 6 | Loud-on-miss config (kill `except: pass`) | 🔴 Halts secretly-degraded runs — on purpose | A run that "worked" while missing a veda file now crashes loudly. It was already broken. |
| 7 | Repo sweep (delete dupes) | 🟡 Only if you delete the wrong file | Relabel docs = zero risk. Deleting: confirm canonical FIRST, move to `_deprecated`, run `lessons_test`, then delete. |

### Safe sequence (nothing real breaks)
1. **#2 orchestrator + #5 retry** — pure additive; gives a safety net (run-state + resume).
2. **#3 independent gold set** — measure the real number. Engine untouched.
3. **#1 model-judge as a NEW mode** — keep hand-typed path as fallback; compare before trusting.
4. **#4 schemas + #6 loud-on-miss** — behind a flag first; fix what they surface; then make default.
5. **#7 sweep** last — confirm canonical, `_deprecated` (don't delete), run tests, then remove.

> **Golden rule:** never remove the working path until the new one beats it on the gold set. Add alongside → compare → switch. Done this way the demo keeps working the whole time and gets more honest at each step.
