---
name: profilarr-workflow
description: >-
  Orchestrator-only ticket pipeline and role playbooks for Profilarr. Load on
  `ticket start`, before launching Investigator, Implementer, or Reviewer
  subagents, or when coordinating any multi-step investigation, implementation,
  or code review.
---

# Profilarr Ticket Pipeline & Subagent Rules

Main session is strictly **Orchestrator-only**: it handles user alignment, tradeoff discussion, planning (`.notes/<slug>/plan.md`), subagent dispatch, and human approval gates. All heavy doc/code reading, editing, verification, and diff reviewing run in leaf subagents so raw code, diffs, and logs never bloat main context.

## Capability & Model Rules

- **Model cap:** Explicitly set `Model: "Gemini Neon (High)"` (or `High` tier) on every subagent. Never let subagents inherit `XHigh` unless the user explicitly asks.
- **No recursion:** Every worker subagent is a leaf (`EnableSubagentTools: false`). Only the main Orchestrator dispatches subagents.
- **Notes directory:** Each ticket uses one gitignored folder `.notes/<slug>/` with up to 4 files:
  - `triage.md` (written by Investigator when started via `triage:`) or `investigation.md` (written by Investigator when started directly via `ticket start`)
  - `plan.md` (written by Orchestrator after user approves plan)
  - `implementation.md` (written by Implementer alongside code edits)
  - `review.md` (written by Reviewer)
- **Return contract:** Ban raw diffs, file dumps, and verbose logs from `send_message` returns. Cap digests at `<= 35` lines and point to the `.notes/<slug>/*.md` file for full details.

## Role Matrix & Explicit Permissions

| Role | Subagent Type & Flags | Allowed | Forbidden |
|---|---|---|---|
| **Orchestrator** | Main session | User alignment, plan discussion, writing `.notes/<slug>/plan.md`, dispatching leaf subagents, human gates | Reading `src/`/`tests/`/`docs/` bodies directly, editing app code, running local test/lint suites |
| **Investigator** | Defined `profilarr-investigator` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `docs/`, `src/`, `tests/`; read-only `gh` (`gh issue view`, `gh pr view`, `gh issue list`, `gh pr list`); writing **only** `.notes/<slug>/investigation.md` (or `.notes/<slug>/triage.md` when run from `triage`) | Editing any file outside `.notes/<slug>/`, creating branches/commits, pushing, running tests/builds |
| **Implementer** | Defined `profilarr-implementer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Creating working branch off `develop`, editing scoped files, making checkpoint commits freely on that branch, writing `.notes/<slug>/implementation.md`, running targeted verification once ready to present | Committing on `develop`/`main`, running `git push`, running `gh` mutations, adding `Co-Authored-By` trailers, running tests repeatedly mid-edit, adding/upgrading deps without approval |
| **Reviewer** | Defined `profilarr-reviewer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `git diff develop...HEAD`, `git log`, `docs/`, `.greptile/rules.md`, `.notes/<slug>/{triage,investigation,plan,implementation}.md`; writing **only** `.notes/<slug>/review.md` | Editing source/docs/test files, creating commits, pushing, running test/build suites |

## Ticket Lifecycle

### Stage 1: `ticket start` -> Investigator
1. Pick a short ticket slug (for example `issue-1070-size-bounds` or `sync-retry-backoff`), or reuse the existing `<slug>` if promoted from `triage:`.
2. If `.notes/<slug>/triage.md` already exists from a preceding `triage:`, reuse it instead of reinvestigating from scratch. Run a targeted Investigator follow-up (appending to `triage.md` or writing `investigation.md`) only if deeper code or test tracing is needed before planning.
3. Otherwise, look at the `docs/` index injected at `SessionStart` and select the 1-4 likely relevant docs (plus `docs/ARCHITECTURE.md` as fallback if secondary subsystems appear), then launch `profilarr-investigator` (or 2-3 parallel Investigators if the ticket cleanly spans independent areas such as backend + frontend + GitHub issue history).
4. Investigator writes the full investigation to `.notes/<slug>/investigation.md` and returns a `<= 35`-line digest.
5. Present the concise findings and soft options to the user and wait. Do not propose a formal plan or start editing until asked.

### Stage 2: Discussion & Plan (Main + User)
1. Discuss tradeoffs, architecture, edge cases, and doc rules with the user.
2. When the user asks for a plan (or enters plan mode), present the concise plan using the `AGENTS.md` format (Goal, Context, Plan, Risks, branch strategy, validation approach).
3. Once approved, write the locked plan to `.notes/<slug>/plan.md` so the Implementer and Reviewer read the exact contract from disk.

### Stage 3: Implementation -> Implementer
1. Dispatch `profilarr-implementer` passing file paths to whichever intake note exists (`.notes/<slug>/triage.md` and/or `.notes/<slug>/investigation.md`) plus `.notes/<slug>/plan.md` (do not paste walls of text into the prompt).
2. Implementer creates the working branch off `develop` (if not already on it), executes the plan, commits checkpoints freely on that branch, runs only the relevant verification checks once implementation is complete, and writes concise handoff notes to `.notes/<slug>/implementation.md`.
3. Implementer returns a compact status digest (`<= 25` lines).

### Stage 4: Code Review -> Reviewer
1. Dispatch `profilarr-reviewer` to audit `git diff develop...HEAD` against `.notes/<slug>/plan.md`, whichever intake note exists (`triage.md` and/or `investigation.md`), `.notes/<slug>/implementation.md`, relevant `docs/`, and `.greptile/rules.md`.
2. Reviewer writes full P0/P1/P2 findings with exact `file:line` references to `.notes/<slug>/review.md` and returns a compact verdict + findings digest (`<= 35` lines).
3. Present findings to the user. Only dispatch Implementer for fixes the user approves.

### Stage 5: Finish -> `ticket-complete`
When the user says `ticket complete`, load the `ticket-complete` skill to propose the PR title/body, push, open the PR, watch CI, and summarize Greptile/Potty feedback.

---

## Brief Templates (Keep <= 350 Words)

### Define Leaf Subagents (once per session as needed)
Before first use in a session, define the needed leaf type via `define_subagent`:
- `profilarr-investigator`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-implementer`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-reviewer`: `EnableWriteTools: true`, `EnableSubagentTools: false`

Always invoke with `Model: "Gemini Neon (High)"`.

### Template 1: Investigator
```text
Role: Ticket Investigator - <slug>

Goal:
Investigate <ticket summary / #issue> for Profilarr and write a complete investigation report to `.notes/<slug>/investigation.md`.

Starting Docs (read first, and check `docs/ARCHITECTURE.md` if secondary subsystems appear):
- <list 1-4 docs from SessionStart index>

Boundaries:
- Strictly read-only on repo files and git history. Write ONLY `.notes/<slug>/investigation.md`.
- Do NOT edit source/docs/test files, do NOT create branches/commits, do NOT run test suites.
- Read-only `gh` commands (e.g. `gh issue view`, `gh pr view`) are allowed if an issue/PR number was given; never chain commands when BypassSandbox=True.

Report Structure (`.notes/<slug>/investigation.md`):
1. Governing doc rules (quote relevant rules verbatim with file/section links).
2. Root cause / current behavior (`file:line` references, callers, data flow, edge cases).
3. Relevant tests and existing coverage patterns.
4. Soft options forward with tradeoffs and risks (do not lock in a plan).

Return Digest (<= 35 lines):
- File path: `.notes/<slug>/investigation.md`
- Quoted governing doc rules (if any)
- Root cause / key code facts (`file:line`)
- Soft options & tradeoffs
- Open questions for the user
```

### Template 2: Implementer
```text
Role: Ticket Implementer - <slug>

Goal:
Implement the approved plan on branch `<branch-name>` off `develop`.

Inputs on Disk (read before editing):
- `.notes/<slug>/triage.md` and/or `.notes/<slug>/investigation.md` (list whichever exists)
- `.notes/<slug>/plan.md`

Rules & Boundaries:
- Create/checkout `<branch-name>` off `develop` before editing. NEVER commit on `develop` or `main`.
- You may make checkpoint commits freely on `<branch-name>` in any order to track or revert your work. Do NOT add `Co-Authored-By` or AI trailers.
- NEVER run `git push`, `gh pr create`, or any mutating GitHub command.
- Follow Profilarr conventions: Svelte 5 without runes, `#stores/page.ts`, `#` imports with real extensions (no `../`), no `any`, `#ui/*` wrappers, OpenAPI-first + `pnpm generate:api-types` for `/api/v1/*`, new migrations only (never edit applied migrations), no em dashes in docs/comments/strings.
- TDD & Local Testing Policy: where tests apply, follow TDD first (write the tests first, run the targeted test file once to confirm Red, implement the full planned change, then run the verification checks listed in `plan.md` once ready to present). Do NOT run lint, typecheck, build, or full test suites repeatedly after small edits.
- Stay strictly scoped to `plan.md`. Note any unrelated issues found instead of fixing them.
- Before returning, write concise handoff notes for the Reviewer to `.notes/<slug>/implementation.md` covering: deviations from `plan.md`, key implementation decisions, verification checks run and results, and any unrelated findings.

Return Digest (<= 25 lines):
- File path: `.notes/<slug>/implementation.md`
- Branch name and `git log --oneline develop..HEAD`
- Files modified/created
- Verification checks run and results (or "none per plan")
- Any deviations, edge cases, or unrelated findings
```

### Template 3: Reviewer
```text
Role: Code Reviewer - <slug>

Goal:
Perform an independent audit of `git diff develop...HEAD` against `.notes/<slug>/plan.md`, `.notes/<slug>/implementation.md`, relevant `docs/`, and `.greptile/rules.md`. Write the full review to `.notes/<slug>/review.md`.

Inputs on Disk:
- `.notes/<slug>/plan.md`
- `.notes/<slug>/triage.md` and/or `.notes/<slug>/investigation.md` (list whichever exists)
- `.notes/<slug>/implementation.md`
- `.greptile/rules.md`
- Relevant docs: <list>

Boundaries:
- Strictly read-only on source, tests, docs, and git history. Write ONLY `.notes/<slug>/review.md`.
- Do NOT edit app code, do NOT commit or push, do NOT run test or build suites.

Audit Checklist:
- Correctness, edge cases, data loss, upgrade/migration safety, security flaws, secret stripping.
- Plan completeness and scope discipline (no unrequested changes or missed requirements).
- Repo invariants (`.greptile/rules.md`): migrations, Svelte 5 no runes, `#stores/page.ts`, `#` imports, no `any`, `#ui/*`, `/api/v1/*` OpenAPI artifacts, in-repo `docs/` accuracy (no history/measurements), no em dashes.
- Classify findings as P0/P1 (blocking) or P2 (non-blocking) with exact `file:line`.

Return Digest (<= 35 lines):
- Verdict: `CLEAN` / `CHANGES REQUESTED` / `NOTES ONLY`
- File path: `.notes/<slug>/review.md`
- Numbered P0/P1 blockers and P2 suggestions (`file:line` -> issue -> suggested fix)
```
