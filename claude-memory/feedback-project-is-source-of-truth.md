---
name: feedback-project-is-source-of-truth
description: "All decisions/principles/content MUST live in the PROJECT files (GitHub-ready, laptop-proof), not only Claude-memory"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Roshan's directive (important):** EVERYTHING — every decision, principle, and piece of content — must live IN THE PROJECT FILES so it is portable and durable. Reasons: (1) he switches to a NEW LAPTOP in a few weeks → no mismatch allowed; (2) one wrong/lost decision can break the whole system; (3) the agent will be pushed to GITHUB → everything must be there; (4) he wants it structured like BRAHMA (which keeps all content + decisions in-repo — that's why he showed brahma as the good-structure example).

**CRITICAL fact:** Claude-memory (`~/.claude/projects/.../memory/*.md`) is machine-local — it does NOT travel to a new laptop or to GitHub. Only the PROJECT files (`narada/` + `PROJECT_NOTES.md`, `MAPPING.md`) travel. So the PROJECT is the SOURCE OF TRUTH; Claude-memory is only a convenience layer.

**How to apply:**
- Log every decision in `narada/knowledge/decisions.md` (append-only, D-001…). ✅ done so far.
- Keep principles in `narada/CONSTITUTION.md`, lessons in `meta-patterns.md`, contract in `conventions.md`, agent defs in `agents/`. All in-repo.
- When saving anything strategic to Claude-memory, ALSO mirror it into a project file so it survives.
- Keep the project brahma-structured, self-contained, and GitHub-ready at all times.
- Before the laptop switch / GitHub push: verify the project alone contains the full story (decisions + principles + code + knowledge) with nothing critical living only in Claude-memory.
