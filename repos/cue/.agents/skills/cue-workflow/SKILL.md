---
name: cue-workflow
description: >-
  Orchestrator-only ticket pipeline and role playbooks for cue. Load on
  `ticket start`, before launching Investigator, Implementer, or Reviewer
  subagents, or when coordinating any multi-step investigation, implementation,
  or code review.
---

# cue Ticket Pipeline & Subagent Rules

Main session is strictly **Orchestrator-only**: it handles user alignment, tradeoff discussion, planning (`.notes/<slug>/plan.md`), subagent dispatch, and human approval gates. All heavy doc/code reading, editing, verification, and diff reviewing run in leaf subagents so raw code, diffs, and logs never bloat main context.

## Capability & Model Rules

- **Model cap:** Explicitly set `Model: "Gemini Neon (High)"` (or `High` tier) on every subagent. Never let subagents inherit `XHigh` unless the user explicitly asks.
- **No recursion:** Every worker subagent is a leaf (`EnableSubagentTools: false`). Only the main Orchestrator dispatches subagents.
- **Notes directory:** Each task uses one gitignored folder `.notes/<slug>/`:
  - `investigation.md` (written by Investigator)
  - `plan.md` (written by Orchestrator after user approves plan)
  - `review.md` (written by Reviewer)
- **Return contract:** Ban raw diffs, file dumps, and verbose logs from `send_message` returns. Cap digests at `<= 35` lines and point to `.notes/<slug>/*.md` for full details.

## Role Matrix & Explicit Permissions

| Role | Subagent Type & Flags | Allowed | Forbidden |
|---|---|---|---|
| **Orchestrator** | Main session | User alignment, plan discussion, writing `.notes/<slug>/plan.md`, dispatching leaf subagents, human gates | Reading `cmd/`/`internal/`/`tests/`/`docs/` bodies directly, editing app code, running local test/lint suites |
| **Investigator** | Defined `cue-investigator` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `docs/`, `cmd/`, `internal/`, `tests/`; read-only `gh`; writing **only** `.notes/<slug>/investigation.md` | Editing any file outside `.notes/<slug>/`, creating branches/commits, pushing, running tests/builds |
| **Implementer** | Defined `cue-implementer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Creating working branch off `develop`, editing scoped files, making checkpoint commits freely on that branch, running targeted verification once ready to present | Committing on `develop`/`main`, running `git push`, running `gh` mutations, adding `Co-Authored-By` trailers, running tests repeatedly mid-edit, adding/upgrading Go modules without approval |
| **Reviewer** | Defined `cue-reviewer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `git diff develop...HEAD`, `git log`, `docs/`, `.notes/<slug>/*.md`; writing **only** `.notes/<slug>/review.md` | Editing source/docs/test files, creating commits, pushing, running test/build suites |

## Lifecycle

### Stage 1: Investigation -> Investigator
1. Pick a short slug (for example `walking-skeleton` or `layer-merge`).
2. Dispatch `cue-investigator` with relevant `docs/` pointers.
3. Investigator writes `.notes/<slug>/investigation.md` and returns a `<= 35`-line digest.
4. Present concise findings and soft options to the user and wait.

### Stage 2: Discussion & Plan (Main + User)
1. Discuss tradeoffs, schema/API shape, and invariants one topic at a time.
2. Present a short plan (Goal, Context, Plan, Risks, branch strategy, validation approach).
3. Once approved, write the locked plan to `.notes/<slug>/plan.md`.

### Stage 3: Implementation -> Implementer
1. Dispatch `cue-implementer` passing paths to `.notes/<slug>/investigation.md` and `.notes/<slug>/plan.md`.
2. Implementer branches off `develop`, follows Contract/Pure-Unit TDD (write tests -> confirm Red -> implement -> run targeted `go test` and `golangci-lint` once ready -> Green), commits checkpoints freely on the working branch, and returns a `<= 25`-line digest.

### Stage 4: Code Review -> Reviewer
1. Dispatch `cue-reviewer` to audit `git diff develop...HEAD` against `.notes/<slug>/plan.md` and `docs/DESIGN.md`.
2. Reviewer writes P0/P1/P2 findings with exact `file:line` references to `.notes/<slug>/review.md` and returns a `<= 35`-line verdict + digest.
3. Present findings to the user. Only dispatch Implementer for fixes the user approves.
