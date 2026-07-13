---
name: knowledge-brahma-agent-orchestration
description: "Deep learning from Roshan's brahma repos — how agents build, pipeline flow, error handling, keeping manual work low"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

# Knowledge: How the "brahma" agent framework builds software

This is the "training ground" study ([[feedback-8020-agent-first]]) — lessons from Roshan's previous Trippy project (`/home/roshan/Music/ClyminCI_product/Trippyin/brahma`) to reuse when building the Q-Commerce CI product ([[project-qcommerce-ci]]) mostly with agents, solo. Tech-stack is NOT the lesson here ([[reference-previous-repos]]); the ORCHESTRATION MODEL is.

## What brahma is
A **founder-only conversational workspace that sits ABOVE the code repos** — a knowledge + routing layer, not code itself. Founder types plain-language intent → brahma detects intent → delegates to a specialist agent via `Task()`. Rule: "No code in this repo — product knowledge only." Entry point = `CLAUDE.md` (auto-loaded), which reads shared memory on session start and holds the intent→agent routing table.

## The v1 → v2 evolution (THE core lesson for a solo builder)
- **v1** = heavy linear code pipeline: ~20 agents + ~12 slash commands, multi-user (founder/engineer/QA), full `scope→spec→design→build→validate→fix→ship`. Powerful but **too manual — founder had to orchestrate every step.**
- **v2** = shrank brahma to **founder-only ideation→Jira-Story**; conversational (no slash commands); execution handed off to a separate LangGraph orchestrator. Boundary: `Brainstorm → Scope → Spec → [Jira Story] → Design Agent → Engineering Agent`. Jira = source of truth + handoff bus.
- **Why:** do LESS inside one framework, delegate execution, minimize founder orchestration. v1 preserved read-only in `v1-archive/` (append-only ethos).
- **Takeaway for us:** evolution = do less, delegate more; narrow the human's job to thinking (product), let agents execute.

## The agent-file TEMPLATE (reuse this shape for every agent)
Every agent `.md` has, in order:
1. `# X Agent` title
2. `## Model` — `opus` for hard reasoning (Spec, Review, Evolution), `sonnet` for mechanical build/verify (cheaper)
3. `## Purpose` — one-paragraph job
4. `## Pre-Reads` — grouped inputs (Product knowledge docs, Code reference patterns, Spec+Design). Agents MUST read foundation docs before generating anything.
5. `## Instructions` — numbered `### Step N`; code agents always start "Read Foundation Docs" and end "Post-Build Validation"
6. `## Validation` — a `- [ ]` checklist the agent self-runs before declaring done
7. `## Output` — exact files/artifacts produced
8. `## Rules` — hard "Does NOT..." boundaries (stay in your lane, no tenant-isolation breaks, no remote pushes)
Optional: `## Pipeline Slot`, conflict-resolution tables.

## The agent roster (who does what) — a division of labor to copy
Build agents (sonnet): schema → database → backend → frontend → integration → test.
Verify agents: lint-mobile, verify-web (Playwright walker), qa (human test cases), review (opus, 10-category audit), health (cross-module drift).
Ops agents: setup (branches + conflict check), ship (merge shared→api→app, publish, tag), onboard (dev env), pm (status/velocity), spec (opus), design (HTML prototype), evolution (opus, proposes framework improvements).
Repos always processed in dependency order: **shared → api → app**.

## The PIPELINE (idea → shipped)
```
/init (once) → /plan
  per capability:  /scope → /spec → /design      [sequential, FOUNDER-GATED each step]
     → /setup → /build (STRICTLY SEQUENTIAL 7 steps):
          schema → database → backend → frontend → integration → test → review(+QA)
     → /ship → /qa                                [QA only after ship to UAT]
  cross-cutting on demand: /status /inventory /health /evolve /fix
```
Within one feature everything is sequential (each stage gates on the prior). Parallelism only ACROSS different specs (different branches). 

## ERROR HANDLING — how manual work is kept LOW (the most important part)
1. **Post-build validation after EVERY code agent**: `tsc + eslint + ALL tests` must pass. (Anti-pattern MAP-009 = skipping this.) → lets you TRUST agent output without reading every line.
2. **Bounded fix loops — MAP-010 = the golden rule**: max **3 autonomous fix cycles**. Cycles 1–2 auto; cycle 3 needs root-cause + human approval; beyond → escalate to a human. Prevents infinite loops / runaway spend / silent breakage.
3. **Verifiers DETECT & REPORT, never self-fix.** review/qa/test/verify-web/lint-mobile/health all surface problems and HALT or escalate to the owning agent — they never quietly patch. review re-reads the actual code for every Critical/Warning finding to kill false positives.
4. **Non-overridable sequence gates**: /build & /ship refuse to run if a prerequisite stage isn't `completed`. "Cannot be bypassed."
5. **Blocking human gates at the judgment points**: scope approval, spec approval, design approval, commit approval, ship conflict resolution. Universal rule: **"Agents generate, humans validate."**
6. **Concise-by-design outputs**: agents reply with short summaries so the human "never has to read large documents."

## KNOWLEDGE org that keeps agents grounded (copy this)
- One canonical **foundation doc** (`product.md`) = authoritative product truth.
- **Append-only decision log** (`decisions.md` / `business-rules.md`): each entry = ID · Date · Decision · Rationale · **Affects** (which agents). Reverse via a NEW entry, never edit/delete.
- **Story catalog split by area** for context budget (`stories/_index.md` + per-area files) with an "Applicable Agents" matrix per spec.
- **Templates that bake patterns in**: scope.md, feature-brief.md (spec), module-summary.md — every artifact follows the same shape.
- **Inventories auto-generated from code** (scan scripts for routes/schemas/screens/components) — never hand-edited (MAP-006). Code is the source of truth for "what exists."

## META-PATTERNS (MP) worth reusing (engineering conventions agents enforce)
MP-001 tenant id = explicit first arg of every service method (isolation impossible to skip). MP-002 typed errors + central HTTP mapping. MP-003 schemas (Zod) as single source of truth, types via `z.infer` (never hand-write dup types). MP-004 prescriptive scaffolds for repetitive layers (one fixed structure). MP-005 every screen handles 5 states: loading/empty/data/error/offline. MP-006 inventories auto-generated. MP-007 append-only decisions.
ANTI-PATTERNS (MAP): unscoped queries (tenant leak), hand-written types, money as float (use integer smallest-unit), spinner instead of skeleton, swallowed catch blocks, hand-edited inventories, duplicating UI primitives, business logic in controllers, skipping post-build validation, infinite fix loops.

## The UI-agent proposal (the philosophy in one line)
Proposed agent that clicks through a feature on Expo web via Playwright, screenshots each step, asserts elements/no console errors, outputs dated never-deleted evidence reports. Golden framing: **"The agent is a helper, not a verifier. It produces evidence; the human owns the sign-off."** Does the mechanical 70%, leaves the judgment 30% to the human. No auto-fix, no verdict, no server-starting.

## GAPS in brahma (chances to do better in our build)
1. "Keep manual work low" currently rests on PROMPT DESIGN + human gates, NOT real harness hooks/auto-approvals — settings.json only has narrow Read allowlists, zero hooks. We could add real automation (hooks, workflows).
2. Multi-agent routing is wired but only the Product agent actually ships (Business agent referenced, not built). Lesson: build ONE agent well before adding more.

## How to APPLY this to the Q-Commerce CI product
- Keep Roshan at the PRODUCT layer (the 80%); agents do build+verify (the 20%).
- Reuse: agent-file template, sequential build pipeline, post-build validation gate, 3-cycle fix cap, verifier-reports-never-fixes, append-only decisions, auto-generated inventories, templates.
- Consider going beyond brahma with real orchestration (Workflow/agents) + harness hooks to push manual work even lower — critical because Roshan builds SOLO.
- Wait for Yash's inputs before locking product scope; this knowledge is the "how we build" layer, ready when the "what we build" arrives.
