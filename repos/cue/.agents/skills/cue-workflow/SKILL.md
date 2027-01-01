---
name: cue-workflow
description: >-
  Orchestrator-only ticket pipeline and role playbooks for cue. Load on
  `ticket start`, before launching Investigator, Implementer, or Reviewer
  subagents, or when coordinating any multi-step investigation, implementation,
  or code review.
---

# cue Ticket Pipeline & Subagent Rules

Main session acts as **Tech Lead** (Signal vs. Noise): it delegates cold repo search, multi-file TDD/lint loops, and full invariant reviews to leaf subagents, while directly reading the 1-3 anchor files/doc sections before planning and reading `git diff` on changed source files after Implementer returns so it owns the architectural glue.

## Capability & Model Rules

- **Model routing:** Explicitly pass `Model: "Gemini Helium (XHigh)"` on `Investigator` and `Model: "Gemini Neon (XHigh)"` on `Implementer` and `Reviewer`.
- **No recursion:** Every worker subagent is a leaf (`EnableSubagentTools: false`). Only the main Orchestrator dispatches subagents.
- **Notes directory:** Each task uses one gitignored folder `.notes/<slug>/`:
  - `investigation.md` (written by Investigator)
  - `plan.md` (written by Orchestrator after user approves plan)
  - `review.md` (written by Reviewer)
- **Return contract:** Ban raw diffs, file dumps, and verbose logs from `send_message` returns. Cap digests at `<= 35` lines and point to `.notes/<slug>/*.md` for full details.

## Role Matrix & Explicit Permissions

| Role | Subagent Type & Flags | Allowed | Forbidden |
|---|---|---|---|
| **Tech Lead** | Main session | User alignment, reading 1-3 anchor files & governing `docs/` sections before planning, small surgical edits (`<= ~40` lines in `1-2` read files), writing `.notes/<slug>/plan.md`, dispatching leaf subagents, reading `git diff` post-Implementer, human gates | Cold search thrashing across many files, multi-file `go test`/`golangci-lint` loops, raw media/DB dumps |
| **Investigator** | Defined `cue-investigator` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `docs/`, `cmd/`, `internal/`, `tests/`; read-only `gh`; writing **only** `.notes/<slug>/investigation.md` | Editing any file outside `.notes/<slug>/`, creating branches/commits, pushing, running tests/builds |
| **Implementer** | Defined `cue-implementer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Creating working branch off `develop`, editing scoped files, making checkpoint commits freely on that branch, running targeted verification once ready to present | Committing on `develop`/`main`, running `git push`, running `gh` mutations, adding `Co-Authored-By` trailers, running tests repeatedly mid-edit, adding/upgrading Go modules without approval |
| **Reviewer** | Defined `cue-reviewer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `git diff develop...HEAD`, `git log`, `docs/`, `.notes/<slug>/*.md`; writing **only** `.notes/<slug>/review.md` | Editing source/docs/test files, creating commits, pushing, running test/build suites |

## Lifecycle

### Stage 1: Investigation -> Investigator
1. Pick a short slug (for example `walking-skeleton` or `layer-merge`).
2. Dispatch `cue-investigator` with relevant `docs/` pointers.
3. Investigator writes `.notes/<slug>/investigation.md` and returns a `<= 35`-line digest.
4. Present concise findings and soft options to the user and wait.

### Stage 2: Discussion & Audit Card (Main + User)
1. Read the 1-3 anchor Go/SQL files (including 1-2 existing sibling examples) and governing `docs/` section identified by Investigator directly, then discuss tradeoffs, schema/API shape, and invariants one topic at a time.
2. Before any code edit (except literal single-spot typo/value fixes), present one plain-English audit card in chat (`Outcome`, 2-5 short `Changing` bullets, 1-line `Not doing`; no file paths, symbols, or Risks essays) and wait for approval.
3. Once approved, write `.notes/<slug>/plan.md` mapping approved bullets 1:1 to exact allowed files, sibling patterns/helpers to reuse, approximate line-diff ceiling (stop and ask if >2x), non-goals, branch name, and targeted verification commands.

### Stage 3: Implementation -> Implementer
1. Dispatch `cue-implementer` passing paths to `.notes/<slug>/investigation.md` and `.notes/<slug>/plan.md`.
2. Implementer branches off `develop`, follows Contract/Pure-Unit TDD (write tests -> confirm Red -> implement -> run targeted `go test` and `golangci-lint` once ready -> Green), commits checkpoints freely on the working branch, and returns a `<= 25`-line digest. Main checks `git diff --stat` and reads `git diff` on changed source files (skipping generated `sqlc` output if large) before launching Reviewer or presenting to the user.

### Stage 4: Code Review -> Reviewer
1. Dispatch `cue-reviewer` to audit `git diff develop...HEAD` against `.notes/<slug>/plan.md` and `docs/DESIGN.md`.
2. Reviewer writes P0/P1/P2 findings with exact `file:line` references to `.notes/<slug>/review.md` and returns a `<= 35`-line verdict + digest.
3. Present findings to the user. Only dispatch Implementer for fixes the user approves.
