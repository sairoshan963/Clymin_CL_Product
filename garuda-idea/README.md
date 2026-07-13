# 💡 garuda-idea — the story, strategy & pitch

> This is the **human-facing** home for Garuda: what it is, how it works (in pictures),
> where it's going, and how it stacks up against the best. Written to be read by
> **Yash, a CTO, or a CEO** — not just engineers.
>
> (The *code* lives in `garuda/`, the *brain* in `garuda-veda/`, the *outputs* in
> `garuda-intel/`, the *raw data* in `garuda-data/`. This repo is the **narrative layer**.)

## What Garuda is (one line)
> A Q-Commerce competitive-intelligence engine that resolves the *same* product across
> Blinkit, Instamart & Zepto into one verified "golden" product — then turns it into
> the decisions a brand manager pays for (price gaps, out-of-stock, white-space).

## What's in here
| File | For | What it is |
|---|---|---|
| [GARUDA_ONEPAGER.txt](GARUDA_ONEPAGER.txt) | **Slack / share with anyone** | **EVERYTHING in one plain-text file** — idea, workflow, matching brain, proof, numbers, FAQ. Drop it in a chat, anyone gets the full picture. ⭐⭐ |
| [MATCHING_ENGINE.md](MATCHING_ENGINE.md) | the hero pitch | **the matching agent** (4-layer brain) + honest comparison of why ours beats other tools |
| [WORKFLOW_TABLE.md](WORKFLOW_TABLE.md) | anyone (Cursor-friendly) | **complete detailed reference** — every stage, rule, threshold as clean tables. Renders natively in Cursor/GitHub preview. |
| [GARUDA_WORKFLOW.txt](GARUDA_WORKFLOW.txt) | presenting / screen-share | box **flowchart** (vertical, plain text — looks perfect anywhere, no rendering) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | GitHub | the 8 flows as **mermaid diagrams** (auto-render on GitHub) |
| [architecture_offline.html](architecture_offline.html) | polished view | rendered coloured diagrams, **fully offline** (double-click) |
| [STRATEGY.md](STRATEGY.md) | Yash / leadership | vs the best CI companies, the gaps, the prioritized roadmap |
| [FAQ.md](FAQ.md) | anyone with doubts | 16 common questions, crisp answers (barcode, moat, scale, accuracy, what's next…) |
| [GOLDSET.md](GOLDSET.md) | "how do you prove accuracy?" | the answer-key that makes accuracy measured, not claimed |
| [DEMO.md](DEMO.md) | you, before a call | screen-share checklist + the walk-through flow |

## The numbers today (measured)
```
Category:   cold-drinks-juices — COMPLETE (14 subcategories)
Matches:    216 certified golden products
Precision:  100%  (we never show a wrong match)
Recall:     84%   (we deliberately hold the uncertain ones)
Self-check: 17/17 automated regression tests green
Brain:      215+ brands, 33 flavours/types — cumulative, never forgets
```

## How to present it
1. Open **ARCHITECTURE.md** (GitHub renders the diagrams) — walk the room through the flow.
2. Open **`garuda-intel/VERIFY_HOME.html`** — show the real matched data with product images.
3. **"Here's how it works"** + **"here's it actually working"** = the demo.

> 📇 **Which subcategory data is useful for what** → auto-generated at `../garuda-intel/DATA_USEFULNESS.md` (it's data analysis, so it lives with the OUTPUT).
