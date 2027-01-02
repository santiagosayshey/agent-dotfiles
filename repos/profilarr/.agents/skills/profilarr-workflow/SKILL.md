---
name: profilarr-workflow
description: >-
  Orchestrator-only ticket pipeline and role playbooks for Profilarr. Load on
  `ticket start`, before launching Investigator, Implementer, or Reviewer
  subagents, or when coordinating any multi-step investigation, implementation,
  or code review.
---

# Profilarr Ticket Pipeline & Subagent Rules

Main session acts as **Tech Lead** (Signal vs. Noise): it delegates cold repo search, multi-file edit/test loops, and full invariant audits to leaf subagents, while directly reading the 1-3 anchor files/doc sections before planning and reading `git diff` on changed source files after Implementer returns so it owns the architectural glue.

## Capability & Model Rules

- **Model routing:** Explicitly pass `Model: "Gemini Helium (XHigh)"` on `Investigator`, `Model: "Gemini Neon (High)"` on `Implementer` (`"Gemini Neon (XHigh)"` only for complex backend invariants), and `Model: "Gemini Neon (XHigh)"` on `Reviewer`.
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
| **Tech Lead** | Main session | User alignment, reading 1-3 anchor files & governing `docs/` sections before planning, small surgical edits (`<= ~40` lines in `1-2` read files), writing `.notes/<slug>/plan.md`, dispatching leaf subagents, reading `git diff` post-Implementer, human gates | Cold search thrashing across many files, multi-file test/lint/build loops, raw log/media dumps |
| **Investigator** | Defined `profilarr-investigator` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `docs/`, `src/`, `tests/`; read-only `gh` (`gh issue view`, `gh pr view`, `gh issue list`, `gh pr list`); writing **only** `.notes/<slug>/investigation.md` (or `.notes/<slug>/triage.md` when run from `triage`) | Editing any file outside `.notes/<slug>/`, creating branches/commits, pushing, running tests/builds |
| **Implementer** | Defined `profilarr-implementer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Creating working branch off `develop`, editing only files listed in `plan.md`, writing `.notes/<slug>/implementation.md`, running targeted verification once ready to present | Running `git commit` without explicit user instruction, committing on `develop`/`main`, running `git push`, running `gh` mutations, adding `Co-Authored-By` trailers, creating unlisted files, running tests repeatedly mid-edit, adding/upgrading deps without approval |
| **Reviewer** | Defined `profilarr-reviewer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `git diff develop`, `git status -sb`, `git log`, `docs/`, `.greptile/rules.md`, `.notes/<slug>/{plan,implementation}.md`, and `~/code/dictionarry/profilarr.com/src/routes/(docs)/` (or read-only `gh search code --repo Dictionarry-Hub/profilarr.com`); writing **only** `.notes/<slug>/review.md` | Editing source/docs/test files, creating commits, pushing, running test/build suites |

## Ticket Lifecycle

### Stage 1: `ticket start` -> Investigator
1. Pick a short ticket slug (for example `issue-1070-size-bounds` or `sync-retry-backoff`), or reuse the existing `<slug>` if promoted from `triage:`.
2. If `.notes/<slug>/triage.md` already exists from a preceding `triage:`, reuse it instead of reinvestigating from scratch. Run a targeted Investigator follow-up (appending to `triage.md` or writing `investigation.md`) only if deeper code or test tracing is needed before planning.
3. Otherwise, look at the `docs/` index injected at `SessionStart` and select the 1-4 likely relevant docs (plus `docs/ARCHITECTURE.md` as fallback if secondary subsystems appear), then launch `profilarr-investigator` (or 2-3 parallel Investigators if the ticket cleanly spans independent areas such as backend + frontend + GitHub issue history).
4. Investigator writes the full investigation to `.notes/<slug>/investigation.md` and returns a `<= 35`-line digest.
5. Present the concise findings and soft options to the user and wait. Do not propose a formal plan or start editing until asked.

### Stage 2: Discussion & Audit Card (Main + User)
1. Read the 1-3 anchor source files and governing `docs/` section identified by Investigator directly so main sees real types, fixtures, and conventions firsthand. Then discuss tradeoffs, architecture, and edge cases with the user and settle open questions before proposing edits.
2. Before any code edit (formal tickets and quick/prototype checks, except literal single-spot typo/value fixes), present one plain-English audit card in chat (`Outcome`, 2-5 short `Changing` bullets, 1-line `Not doing`; split into sequential small cards one message at a time if more than 5 bullets are needed) and wait for approval. No file paths, internal symbols, branch names, test commands, or Risks essays in chat.
3. Only after the user approves the audit card, write the technical contract to `.notes/<slug>/plan.md` mapping the approved bullets 1:1 to exact allowed files, 1-2 existing sibling examples + fixtures/components to clone, an approximate line-diff ceiling (stop and ask if >2x), non-goals, branch name, and targeted verification commands.

### Stage 3: Implementation -> Implementer
1. Dispatch `profilarr-implementer` passing **only** `.notes/<slug>/plan.md` (never pass raw `triage.md` or `investigation.md` to the Implementer, and do not paste walls of text into the prompt).
2. Implementer creates the working branch off `develop` (if not already on it), executes `plan.md` strictly within the listed files and minimalism ceilings, leaves edits uncommitted unless the user explicitly asked to commit, runs `git status -sb` + `git diff --stat` to prune any unapproved hunk, runs only the verification checks listed in `plan.md` once complete, and writes concise handoff notes to `.notes/<slug>/implementation.md`.
3. Implementer returns a compact status digest (`<= 25` lines). Main runs `git diff --stat` and reads `git diff` on touched source files (skipping lockfiles/generated outputs) to verify fit and scope before launching Reviewer or presenting to the user.

### Stage 4: Code Review -> Reviewer
1. Dispatch `profilarr-reviewer` to audit `git diff develop` and `git status -sb` (covering uncommitted working-tree changes alongside any user-requested commits) against `.notes/<slug>/plan.md` only (not raw `triage.md` or `investigation.md`), `.notes/<slug>/implementation.md`, relevant `docs/`, `.greptile/rules.md`, and user-facing guides in `profilarr.com`.
2. Reviewer flags any unapproved file, UI element, fixture, abstraction, or defensive guard for deletion (and does not suggest speculative P2 edge-case additions outside `plan.md`), checks whether user-facing docs in `profilarr.com` are affected by the diff, writes P0/P1/P2 findings with exact `file:line` references to `.notes/<slug>/review.md`, and returns a compact verdict + findings digest (`<= 35` lines).
3. Present findings to the user. Only dispatch Implementer for fixes the user approves.

### Stage 5: Finish -> `ticket-complete`
When the user says `ticket complete`, load the `ticket-complete` skill to propose the PR title/body, push, open the PR, watch CI, and summarize Greptile feedback.

---

## Brief Templates (Keep <= 350 Words)

### Define Leaf Subagents (once per session as needed)
Before first use in a session, define the needed leaf type via `define_subagent`:
- `profilarr-investigator`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-implementer`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-reviewer`: `EnableWriteTools: true`, `EnableSubagentTools: false`

Invoke `Investigator` with `Model: "Gemini Helium (XHigh)"`, `Implementer` with `Model: "Gemini Neon (High)"`, and `Reviewer` with `Model: "Gemini Neon (XHigh)"`.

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
- Read-only `gh` commands (e.g. `gh issue view`, `gh pr view`) are allowed if an issue/PR number was given.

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

Inputs on Disk (read ONLY this file before editing; do NOT read `triage.md` or `investigation.md`):
- `.notes/<slug>/plan.md`

Rules & Boundaries:
- Create/checkout `<branch-name>` off `develop` before editing.
- Commits happen ONLY when the user explicitly asks to commit and this prompt instructs you to run `git commit`; otherwise leave edits uncommitted on `<branch-name>`. NEVER commit on `develop` or `main`, NEVER run `git push`, `gh pr create`, or any mutating GitHub command, and NEVER add `Co-Authored-By` or AI trailers.
- Minimalism ceilings: touch ONLY files explicitly listed in `plan.md` (never create unlisted files). Reuse existing fixtures, data, helpers, and components. Do NOT add unrequested UI chrome (reset buttons, status counters), extra sample datasets, adjacent control wiring, speculative defensive guards, or unrequested tests. Abort immediately on red-flag rationalizations ("to make it easier to test", "while I'm in this file", "just in case").
- Follow Profilarr conventions: Svelte 5 without runes, `#stores/page.ts`, `#` imports with real extensions (no `../`), no `any`, `#ui/*` wrappers, OpenAPI-first + `pnpm generate:api-types` for `/api/v1/*`, new migrations only (never edit applied migrations), no em dashes in docs/comments/strings.
- Hybrid TDD & Local Testing Policy: follow TDD first for backend, domain, sync, PCD, parser, and shared utility logic (write tests first, run targeted test once to confirm Red, implement, then run verification checks listed in `plan.md` once ready to present). For pure UI/layout tweaks or prototypes, do not add test scaffolding unless requested in `plan.md`. Do NOT run lint, typecheck, build, or full test suites repeatedly after small edits.
- Pre-return diff prune: run `git status -sb` and `git diff --stat` and revert any hunk whose removal does not break an explicit bullet in `plan.md`.
- Stay strictly scoped to `plan.md`. Note any unrelated issues found instead of fixing them.
- Before returning, write concise handoff notes for the Reviewer to `.notes/<slug>/implementation.md` covering: deviations from `plan.md`, key implementation decisions, verification checks run and results, and any unrelated findings.

Return Digest (<= 25 lines):
- File path: `.notes/<slug>/implementation.md`
- Branch name and `git status -sb`
- Files modified/created
- Verification checks run and results (or "none per plan")
- Any deviations, edge cases, or unrelated findings
```

### Template 3: Reviewer
```text
Role: Code Reviewer - <slug>

Goal:
Perform an independent audit of `git diff develop` and `git status -sb` against `.notes/<slug>/plan.md`, `.notes/<slug>/implementation.md`, relevant `docs/`, and `.greptile/rules.md`. Write the full review to `.notes/<slug>/review.md`.

Inputs on Disk (audit against `plan.md` only; do NOT read `triage.md` or `investigation.md`):
- `.notes/<slug>/plan.md`
- `.notes/<slug>/implementation.md`
- `.greptile/rules.md`
- Relevant docs: <list>

Boundaries:
- Strictly read-only on source, tests, docs, and git history. Write ONLY `.notes/<slug>/review.md`.
- Do NOT edit app code, do NOT commit or push, do NOT run test or build suites.

Audit Checklist:
- Correctness, edge cases within approved scope, data loss, upgrade/migration safety, security flaws, secret stripping.
- Plan completeness and bloat check: flag any unapproved file, UI element, fixture, abstraction, or defensive guard for deletion; do NOT suggest speculative P2 edge-case additions outside `plan.md`.
- Repo invariants (`.greptile/rules.md`): migrations, Svelte 5 no runes, `#stores/page.ts`, `#` imports, no `any`, `#ui/*`, `/api/v1/*` OpenAPI artifacts, in-repo `docs/` accuracy (no history/measurements), no em dashes.
- User-facing docs (`profilarr.com`): check whether this diff changes user-visible behavior, settings, env vars, defaults, setup/upgrade steps, UI workflows, or contribution rules documented in `~/code/dictionarry/profilarr.com/src/routes/(docs)/` (fall back to read-only `gh search code --repo Dictionarry-Hub/profilarr.com` if unavailable). Ignore OpenAPI-generated API reference pages and pre-existing doc gaps; report only mismatches introduced or left behind by this change (`file:line`).
- Classify findings as P0/P1 (blocking) or P2 (non-blocking) with exact `file:line`.

Return Digest (<= 35 lines):
- Verdict: `CLEAN` / `CHANGES REQUESTED` / `NOTES ONLY`
- File path: `.notes/<slug>/review.md`
- User-facing docs (`profilarr.com`): `not affected` / `needs update` (`file:line` -> mismatch)
- Numbered P0/P1 blockers and P2 suggestions (`file:line` -> issue -> suggested fix)
```
