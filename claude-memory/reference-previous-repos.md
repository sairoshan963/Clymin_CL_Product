---
name: reference-previous-repos
description: "Roshan's previous project repos (added for stack/style context)"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan added his previous projects into the working dirs for ONE reason: so I can **learn how the agents build & orchestrate** in those repos (the "brahma agents" — how they were structured, how orchestration flowed, the CLAUDE.md / AGENTS.md setups). It is **LEARNING ONLY — about the agent build/orchestration approach**, NOT a signal about tech stack or code style.

**🚫 READ-ONLY — NEVER MODIFY THESE REPOS.** The Trippy repos (brahma, brahma-agent-evolution, partner-app/web/api, and anything under /home/roshan/Music/Trippyin/ or /home/roshan/Music/ClyminCI_product/Trippyin/) are EXAMPLE / REFERENCE ONLY. Do NOT change a single line in them. Only read them for learning. All work for our project goes elsewhere (see [[project-qcommerce-ci]]).

**IMPORTANT — do NOT treat these repos as the tech-stack/style decision.** Style and tech stack for the Q-Commerce CI product are **still to be decided in the future** (undecided). The future flow is not known yet. Don't default to their stack; wait until stack/style is actually decided.

Context for [[project-qcommerce-ci]] and [[feedback-8020-agent-first]].

Stacks observed:
- `/home/roshan/projects/mira` — **Python / Django** (manage.py, requirements.txt, docker-compose). "companion" + "mira" apps.
- `/home/roshan/Music/Trippyin/partner-web` — **Next.js + TypeScript**, Playwright tests. Has CLAUDE.md + AGENTS.md.
- `/home/roshan/Music/Trippyin/partner-api` — **Node + TypeScript**, **Drizzle ORM**, vitest. Backend/API. Has CLAUDE.md + db/migrations.
- `/home/roshan/Music/Trippyin/partner-app` — **React Native / Expo**, NativeWind (Tailwind). Mobile app. Has CLAUDE.md.
- Also present: practo-cms modules (NestJS-style), ruflo (has node_modules).

Stacks noted only as background (NOT a decision): TS/Next.js/Node/Drizzle, React Native, Django. The useful thing to study here is **how these repos set up agent orchestration** (CLAUDE.md, AGENTS.md, workflow/agent structure) — that's the transferable learning for building the CI product mostly with agents.
