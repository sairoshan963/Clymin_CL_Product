# Garuda — Claude Code Tooling Setup (skills · connectors · hooks)
> Goal: work faster, more accurately, more productively — by turning the 3 reviews' discipline into automatic tooling.
> Date: 2026-07-13 · Setup/plan doc (no engine code changed). Accurate to Claude Code as of July 2026.
> Docs: skills https://code.claude.com/docs/en/skills.md · MCP https://code.claude.com/docs/en/mcp.md · hooks https://code.claude.com/docs/en/hooks-guide.md

---

## Why this set (each item maps to a review finding)
- **Stop-hook** → enforces the self-improvement loop (regression gate) automatically.
- **DB connector** → the on-ramp to the #1 architecture fix (append-only time-series store).
- **`/pipeline` skill** → the missing orchestrator (stop hand-running env-var scripts).
- **`/honest-check` skill** → builds the independent accuracy eval (kills the self-graded "100%").
- **`CLAUDE.md`** → fights the 72-file sprawl ("which file is canonical?").

The tooling doesn't fix the deep architecture by itself — it's the **guardrails + power tools** that make building the fixes faster and stop backsliding.

---

## Benefits at a glance
| Add | Before | After | Gain |
|---|---|---|---|
| `/pipeline <subcat>` | ~8 env-var commands by hand, miss steps | one command, ordered, stops loud on failure | speed + no silent half-runs |
| `/new-category` | recall 6 playbook steps | one command | repeatable new categories |
| `/honest-check` | tedious → you skip the eval | one command builds blind checklist | you get the REAL accuracy number |
| Stop hook (tests) | break a lesson, notice weeks later | session can't end red | regressions caught free; agents can't merge rot |
| PreToolUse block (data/.env) | risk overwriting raw data / leaking key | impossible | data integrity + secret safety by code |
| PostToolUse black+ruff | style drift across files | auto-clean each edit | review-ready code for free |
| DB MCP | data locked in JSON, no history | Claude queries data + dated snapshots | instant answers + unlocks time-series + incremental rewrite |
| GitHub MCP | manual repo/PR, bugs in a doc | Claude files issues/PRs | tracked open-bugs, less context-switch |
| `CLAUDE.md` | agents edit wrong dupe, re-explain rules | session starts informed | less rot, instant productivity |

Net: **faster** (skills + `/batch`), **safer/more accurate** (hooks + regression gate + code-review make discipline automatic), **new capability** (DB → time-series).

---

## A. Custom skills to create (`.claude/skills/<name>/SKILL.md`)

### `/pipeline <subcat>` — the missing orchestrator
```yaml
---
name: pipeline
description: Run the full Garuda pipeline for one subcategory in order; stop loud on any failure. Use to process a subcat end-to-end.
disable-model-invocation: true
allowed-tools: Bash(python3 *)
arguments: [subcat]
---
# Run pipeline for $subcat (stop on first non-zero exit)
```bash
set -e
export NARADA_SUBCAT=$subcat
for s in blinkit_extractor instamart_extractor zepto_extractor \
         normalizer mapper reconciler completeness_guard ai_verify; do
  echo "== $s =="; python3 narada/src/$s.py || { echo "FAILED at $s"; exit 1; }
done
python3 narada/tests/regression_test.py
```
> NOTE: confirm the CANONICAL stage list + judge step before trusting (judge is currently human-in-loop; see AGENT_SYSTEM_REVIEW.md). Update as stages change.
```

### `/honest-check <subcat>` — the independent accuracy eval (#1 priority)
```yaml
---
name: honest-check
description: Build a BLIND same/different checklist of ~30 certified pairs with image URLs + net-weights, for a human to score independently of the engine. Use to measure real precision.
disable-model-invocation: true
arguments: [subcat]
---
# Blind gold-check for $subcat
Pull ~30 shown/certified pairs for $subcat. For each pair output ONLY:
- pair id, the two product names, both image_url, both net_weight_g, both pack_text
- a blank verdict column (SAME/DIFFERENT) — do NOT show the engine's verdict
Save to narada-intel/<cat>/$subcat/_blind_check.csv so I can score it by eye/image.
Then compute precision = (my SAME that engine also SAME) / (engine SAME) and report with the count + a confidence interval.
```

### `/new-category <cat>` — your documented playbook, one command
```yaml
---
name: new-category
description: Add a new category following the New-Category Playbook (config → extractors → normalize+self-learn vocab → veda → match → measure).
disable-model-invocation: true
arguments: [cat]
---
Follow narada/AGENTS.md "New-Category Playbook" for $cat:
1. subcategories.py: add per-platform folder paths + subcat entries.
2. Run the 3 extractors → clean.json.
3. normalize + bootstrap_vocab (self-learn, no hand-typed vocab).
4. Create narada-veda/categories/$cat/_category.md (what "same product" means here).
5. Match → tier → measure vs a small blind gold set (/honest-check).
Confirm each step's output before the next. No new hardcodes.
```

---

## B. Hooks (`.claude/settings.json`)

```json
{
  "hooks": {
    "Stop": [
      { "hooks": [
        { "type": "command",
          "command": "python3 narada/tests/lessons_test.py && python3 narada/tests/regression_test.py" }
      ] }
    ],
    "PreToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [
          { "type": "command",
            "command": "f=$(jq -r '.tool_input.file_path'); case \"$f\" in *narada-data/*|*.env*) echo \"BLOCKED: $f is read-only (raw data / secret)\" >&2; exit 2;; esac" }
        ] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [
          { "type": "command",
            "command": "f=$(jq -r '.tool_input.file_path'); case \"$f\" in *.py) black \"$f\" >/dev/null 2>&1; ruff check --fix \"$f\" >/dev/null 2>&1;; esac" }
        ] }
    ]
  }
}
```
- **Stop** → session can't end with a broken lesson/regression.
- **PreToolUse** → enforces Constitution "raw data READ-ONLY" + protects `.env`.
- **PostToolUse** → auto-format/lint Python on every edit. (Use `/hooks` in-session to view/verify.)

---

## C. Connectors (MCP)

```bash
# 1. DB — the on-ramp to append-only time-series (highest leverage)
#    DuckDB (local, zero-infra) or Postgres. Point it at a read-only DSN.
claude mcp add --scope project --transport stdio db -- \
  npx -y @bytebase/dbhub --dsn "postgresql://readonly:pass@localhost:5432/garuda"

# 2. GitHub — repo/PR/issue management (file the audit's open bugs as issues)
claude mcp add --transport http github https://api.githubcopilot.com/mcp/ \
  --header "Authorization: Bearer <YOUR_GITHUB_PAT>"

# manage / verify
claude mcp list
```
- `--scope project` writes to `.mcp.json` (commit it → same setup on any machine).
- Skip Sentry/Slack/Jira for now (premature at demo stage). Browser MCP tempting for spot-checking a live product page, but respect the closed-system principle.

---

## D. Built-in skills to use routinely
- `/code-review --fix` before any change (trust product — catch bugs early).
- `/security-review` on the `make_*` HTML generators (injection risk).
- `/simplify` for the file-sprawl / dupe-lineage cleanup.
- `/run` + `/verify` to smoke-test the pipeline end-to-end (not just unit tests).
- `/batch` for big additive migrations (move UC readers to the DB store; sweep dupes).
- `/doctor` once — health-check the setup.

---

## E. Root `CLAUDE.md` (loads every session — fights the sprawl)
Create `/CLAUDE.md` with at least:
```markdown
# Garuda — competitive-intelligence engine

## Canonical file per stage (edit THESE, not the dupes)
- extract: blinkit_extractor.py / instamart_extractor.py / zepto_extractor.py
- normalize: normalizer.py (NOT normalize_part2 unless confirmed)
- match: mapper.py
- verify/judge: ai_verify.py + judge_apply(_split).py  ← confirm which is live
- use-cases: uc1_segmented / uc2_parity / uc4_discount / uc5_mrp / uc7_* / uc10 / uc11 (+ uc_common)
- deprecated: anything in _deprecated/ or _parked/ — do NOT edit

## Hard rules
- narada-data/ is READ-ONLY (raw scrape). Never write it.
- No fake numbers; never say "100%" until measured vs an independent gold set.
- A lesson isn't done until: note + code fix + regression test.

## Run
- One subcat: `/pipeline <subcat>`  ·  Tests: `python3 narada/tests/lessons_test.py`

## Known-open bugs (see REVIEW_AND_ROADMAP.md §5)
- Instamart 4× dup · veda silent fallback · missing-stock→OOS · 3-way price rounding · twin_detector no-write · self-graded metric
```

---

## Install order
1. `CLAUDE.md` (canonical files + rules) → every session starts smart.
2. Stop hook + PreToolUse data-protection → safety net.
3. `/pipeline` skill → stop hand-running scripts.
4. DB MCP → query data + start the storage on-ramp.
5. `/honest-check` skill → begin earning the real accuracy number.

> Commit `.claude/skills/`, `.claude/settings.json`, `.mcp.json`, and `CLAUDE.md` to the repo so the setup travels (laptop-proof, per project-is-source-of-truth).
