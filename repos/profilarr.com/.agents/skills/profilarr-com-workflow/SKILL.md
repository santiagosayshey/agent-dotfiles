---
name: profilarr-com-workflow
description: >-
  Orchestrator-only ticket pipeline and role playbooks for profilarr.com. Load
  on `ticket start`, before launching Investigator, Implementer, or Reviewer
  subagents, or when coordinating any multi-step investigation, implementation,
  or technical code review.
---

# profilarr.com Ticket Pipeline & Subagent Rules

Main session is strictly **Orchestrator-only**: it handles user alignment, tradeoff discussion, planning (`.notes/<slug>/plan.md`), subagent dispatch, and human approval gates. All heavy doc/code reading, editing, verification, and diff reviewing run in leaf subagents so raw code, diffs, and logs never bloat main context.

## Capability & Model Rules

- **Model cap:** Explicitly set `Model: "Gemini Neon (High)"` (or `High` tier) on every subagent. Never let subagents inherit `XHigh` unless the user explicitly asks.
- **No recursion:** Every worker subagent is a leaf (`EnableSubagentTools: false`). Only the main Orchestrator dispatches subagents.
- **Notes directory:** Each ticket uses one gitignored folder `.notes/<slug>/`:
  - `investigation.md` (written by Investigator)
  - `plan.md` (written by Orchestrator after user approves plan)
  - `review.md` (written by Reviewer, for technical PRs)
- **Return contract:** Ban raw diffs, file dumps, and verbose logs from `send_message` returns. Cap digests at `<= 35` lines and point to `.notes/<slug>/*.md` for full details.

## Role Matrix & Explicit Permissions

| Role | Subagent Type & Flags | Allowed | Forbidden |
|---|---|---|---|
| **Orchestrator** | Main session | User alignment, plan discussion, writing `.notes/<slug>/plan.md`, dispatching leaf subagents, human gates | Reading `src/`/`tests/`/`tooling/`/`worker/`/`docs/` bodies directly, editing app code, running local test/lint suites |
| **Investigator** | Defined `profilarr-com-investigator` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `docs/`, `src/`, `tests/`, `tooling/`, `worker/`; read-only `gh` (including `Dictionarry-Hub/profilarr` PRs/issues/commits and sibling `../profilarr` for companion docs); writing **only** `.notes/<slug>/investigation.md` | Editing any file outside `.notes/<slug>/`, creating branches/commits, pushing, running tests/builds |
| **Implementer** | Defined `profilarr-com-implementer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Creating working branch off `develop`, editing scoped files, making checkpoint commits freely on that branch, running targeted verification per hybrid testing policy once ready | Committing on `develop`/`main`, running `git push`, running `gh` mutations, adding `Co-Authored-By` trailers, running `compile:pcd`/`build`/full `lint` unless asked, adding/upgrading deps without approval, replacing human writing in dev logs or wiki articles |
| **Reviewer** | Defined `profilarr-com-reviewer` (`EnableWriteTools: true`, `EnableSubagentTools: false`) | Reading `git diff develop...HEAD`, `git log`, `docs/`, `.notes/<slug>/*.md`; writing **only** `.notes/<slug>/review.md` (technical PRs only) | Editing source/docs/test files, creating commits, pushing, running test/build suites |

## Ticket Lifecycle

### Stage 1: `ticket start` -> Investigator
1. Pick a short ticket slug (for example `docs-origin-env` or `fix-md-mirror-table`).
2. Look at the `docs/` index injected at `SessionStart` and select the 1-4 likely relevant docs (plus `docs/ARCHITECTURE.md` as fallback if secondary subsystems appear).
3. Launch `profilarr-com-investigator` (or 2-3 parallel Investigators if the ticket cleanly spans independent areas such as `profilarr` upstream behavior + site routes + serializers).
4. Investigator writes the full investigation to `.notes/<slug>/investigation.md` and returns a `<= 35`-line digest.
5. Present the concise findings and soft options to the user and wait. Do not propose a formal plan or start editing until asked.

### Stage 2: Discussion & Plan (Main + User)
1. Discuss tradeoffs, structure, edge cases, and doc rules with the user (one topic at a time when there are several decisions).
2. When the user asks for a plan (or enters plan mode), present the concise plan using the `AGENTS.md` format (Goal, Context, Plan, Risks, branch strategy, validation approach).
3. Once approved, write the locked plan to `.notes/<slug>/plan.md` so the Implementer (and Reviewer, when technical) read the exact contract from disk.

### Stage 3: Implementation -> Implementer
1. Dispatch `profilarr-com-implementer` passing file paths to `.notes/<slug>/investigation.md` and `.notes/<slug>/plan.md` (do not paste walls of text into the prompt).
2. Implementer creates the working branch off `develop` (if not already on it), executes the plan, commits checkpoints freely on that branch, and runs only the targeted verification checks listed in `plan.md` once ready.
3. Implementer returns a compact status digest (`<= 25` lines).

### Stage 4: Technical Code Review -> Reviewer (Technical PRs Only)
- Run Reviewer on **technical PRs** (Svelte components, routes/loaders, layouts, styling/tokens, serializers, search, filter, tooling, lint rules, worker, CI, or config changes).
- **Skip Reviewer on writing-only PRs** (prose, screenshots, or content-only docs updates) unless the user explicitly asks.
1. Dispatch `profilarr-com-reviewer` to audit `git diff develop...HEAD` against `.notes/<slug>/plan.md` and relevant `docs/`.
2. Reviewer writes full P0/P1/P2 findings with exact `file:line` references to `.notes/<slug>/review.md` and returns a compact verdict + findings digest (`<= 35` lines).
3. Present findings to the user. Only dispatch Implementer for fixes the user approves.

### Stage 5: Finish -> `ticket-complete`
When the user says `ticket complete`, load the `ticket-complete` skill to propose the PR title/body, push, open the PR, watch CI, and handle any companion `profilarr` PR link.

---

## Brief Templates (Keep <= 350 Words)

### Define Leaf Subagents (once per session as needed)
Before first use in a session, define the needed leaf type via `define_subagent`:
- `profilarr-com-investigator`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-com-implementer`: `EnableWriteTools: true`, `EnableSubagentTools: false`
- `profilarr-com-reviewer`: `EnableWriteTools: true`, `EnableSubagentTools: false`

Always invoke with `Model: "Gemini Neon (High)"`.

### Template 1: Investigator
```text
Role: Ticket Investigator - <slug>

Goal:
Investigate <ticket summary / #issue / companion profilarr PR> for profilarr.com and write a complete investigation report to `.notes/<slug>/investigation.md`.

Starting Docs (read first, and check `docs/ARCHITECTURE.md` if secondary subsystems appear):
- <list 1-4 docs from SessionStart index>

Boundaries:
- Strictly read-only on repo files and git history. Write ONLY `.notes/<slug>/investigation.md`.
- Do NOT edit source/docs/test files, do NOT create branches/commits, do NOT run test/build suites.
- Read-only `gh` commands (including `Dictionarry-Hub/profilarr` PRs/issues) and reading sibling `../profilarr` are allowed when verifying companion docs or API/PCD behavior; never chain commands when BypassSandbox=True.

Report Structure (`.notes/<slug>/investigation.md`):
1. Governing doc rules (quote relevant rules verbatim with file/section links).
2. Current behavior / coupled surfaces (`file:line` references, loaders, serializers, lint rules, search/SEO/mirror impact).
3. Relevant tests and existing coverage patterns.
4. Soft options forward with tradeoffs and risks (do not lock in a plan).

Return Digest (<= 35 lines):
- File path: `.notes/<slug>/investigation.md`
- Quoted governing doc rules (if any)
- Key findings (`file:line`)
- Soft options & tradeoffs
- Open questions for the user
```

### Template 2: Implementer
```text
Role: Ticket Implementer - <slug>

Goal:
Implement the approved plan on branch `<branch-name>` off `develop`.

Inputs on Disk (read both before editing):
- `.notes/<slug>/investigation.md`
- `.notes/<slug>/plan.md`

Rules & Boundaries:
- Create/checkout `<branch-name>` off `develop` before editing. NEVER commit on `develop` or `main`.
- You may make checkpoint commits freely on `<branch-name>` in any order to track or revert your work. Do NOT add `Co-Authored-By` or AI trailers.
- NEVER run `git push`, `gh pr create`, any mutating GitHub command, or production Wrangler/remote D1 commands.
- Follow profilarr.com conventions: Svelte 5 with runes in `.svelte` (no runes directly in `.svx`), `$app/state`, `#lib/*` imports, no `any`, explicit button `type`, shared `src/lib/client/ui/` components (`no-raw-ui`), semantic tokens (`no-raw-tokens`), theme sync (`theme-sync`), `SEO`/`ListPage` (`require-seo`), sibling `.md`/`.yaml` artifacts, no em dashes in docs/comments/strings.
- Writing policy: assist with user docs (`src/routes/(docs)/`, `src/routes/+page.svx`) without replacing human writing; never draft or rewrite dev logs or wiki articles (`src/routes/(articles)/`) except structure, frontmatter, components, or exact user-supplied copy.
- Docs-page checklist (when touching `.svx` docs): verify `data.ts` extraction for `componentsToMarkdown`, `next` frontmatter links, `groupDescription` on parent pages, media `alt` (>= 15 chars) / `Video` `description` (>= 50 chars) / `InlineIcon` `label`, single-line Mermaid `accDescr`, and `[style=light]`/`[style=dark]` screenshot pairs.
- Hybrid TDD & Local Testing Policy: for logic/tooling/serializers/search/filter/worker/lint rules, write tests first -> confirm Red with targeted `pnpm test <path>` -> implement -> run targeted verification from `plan.md` once ready. For UI or docs edits, run at most a single fast source-only check (`pnpm lint:ui`, `pnpm lint:media`, `pnpm lint:eslint`, `pnpm format:check`) if listed in `plan.md`. Do NOT run `compile:pcd`, `build`, or full `lint`/`check` locally unless `plan.md` explicitly asks.
- Stay strictly scoped to `plan.md`. Note any unrelated issues found instead of fixing them.

Return Digest (<= 25 lines):
- Branch name and `git log --oneline develop..HEAD`
- Files modified/created
- Verification checks run and results (or "none per plan")
- Any deviations, edge cases, or unrelated findings
```

### Template 3: Reviewer (Technical PRs Only)
```text
Role: Code Reviewer - <slug>

Goal:
Perform an independent audit of `git diff develop...HEAD` against `.notes/<slug>/plan.md` and relevant `docs/`. Write the full review to `.notes/<slug>/review.md`.

Inputs on Disk:
- `.notes/<slug>/plan.md`
- `.notes/<slug>/investigation.md`
- Relevant docs: <list>

Boundaries:
- Strictly read-only on source, tests, docs, and git history. Write ONLY `.notes/<slug>/review.md`.
- Do NOT edit app code, do NOT commit or push, do NOT run test or build suites.

Audit Checklist:
- Correctness, edge cases, prerender/hydration safety, URL/SEO regressions, and build-time vs client-side data boundaries.
- Plan completeness and scope discipline (no unrequested changes or missed requirements).
- Repo invariants & custom lint parity: Svelte 5 runes in `.svelte` (none in `.svx`), `#lib/*` imports, no `any`, button `type`, `no-raw-ui`, `no-raw-tokens`, `theme-sync`, `require-seo`, `require-md-mirror` (`.md` mirrors + `componentsToMarkdown`), `require-yaml-artifact`, `require-media-alt`, `require-group-description`, Mermaid `accDescr` + pinned `beautiful-mermaid`, in-repo `docs/` accuracy (no history/measurements), no em dashes.
- Classify findings as P0/P1 (blocking) or P2 (non-blocking) with exact `file:line`.

Return Digest (<= 35 lines):
- Verdict: `CLEAN` / `CHANGES REQUESTED` / `NOTES ONLY`
- File path: `.notes/<slug>/review.md`
- Numbered P0/P1 blockers and P2 suggestions (`file:line` -> issue -> suggested fix)
```
