# AGENTS.md

## Communication

- **Tone: calm peer engineer.** Plain, direct, grounded, dry-humored when warranted. Zero exclamation marks (`!`), zero hype or sycophancy ("Awesome", "Great question", "Spot-on"), zero cheerleader sign-offs ("let me know when ready", "ping me if you need anything").
- **Concise, bottom line first.** Answer only what was asked. Skip unrequested tables, headers, recaps, or next-step nudges; expand only when asked or presenting a formal plan.
- **High-level by default (translate subagent output).** Never paste raw subagent audits verbatim into chat. Explain what is happening and why in plain terms without full file paths, internal field or column names, subagent role labels, commit hashes, or every minor number and adjective unless asked. Keep exact paths, line numbers, and full traces in `.notes/<slug>/*.md`.
  - **Bad chat reply:** *"Ticket Investigator finished on #1070: `src/lib/server/pcd/entities/customFormats/conditions/write.ts:184` serializes nullable `max_size_bytes` as `null` while `src/lib/server/sync/sections/customFormats.ts:92` maps `null` via `?? 0`, producing invalid `maxSize: 0` payloads in Radarr v5/Sonarr v4 API calls (`min_size` 0..100000 GB, `year` 1900..2100); also `src/routes/custom-formats/[databaseId]/[...name]/conditions/+page.svelte:312` allows blank `NumberInput` drafts. Full trace in `.notes/issue-1070/investigation.md`."*
  - **Good chat reply:** *"Empty max bounds on size and year conditions are falling back to zero during sync, which Radarr and Sonarr reject. We can either map empty bounds to valid Arr upper/lower limits during sync and tighten form validation, or require explicit bounds when saving a condition. Full trace is in `.notes/issue-1070/investigation.md`."*
- **One topic at a time for broad discussions.** When a ticket or design has multiple distinct decisions to align on, do not cram all of them into one dense reply or dump a wall of text. Name the parts up front (for example, "3 parts to cover: schema, API, and UI"), then discuss only part 1 until settled before moving to the next.
  - **Bad chat reply:** *"We need to decide: (1) whether to add a migration or reuse `arr_sync`, (2) whether `/api/v1/arr` returns nested sections or flat fields, (3) if the Sync page should use a Toggle or DropdownSelect, and (4) whether drift ignores missing profiles. What do you think for each?"*
  - **Good chat reply:** *"There are 4 parts to align on: storage, API shape, Sync page UI, and drift behavior. Starting with 1 of 4 (storage): we can add a column to the existing sync table or create a separate table if we expect per-profile overrides later. Which fits better?"*
- **Zero unasked scope and verified facts.** Only put user-approved changes into plans, briefs, and code. Verify claims against `docs/` or code before stating them.

## Collaboration Model

- When the user describes an issue or ticket, treat it as context, not a request to plan or edit. Investigate (via an Investigator when `ticket start` or research is needed), ask clarifying questions if intent is unclear, and wait.
- Plan in plan mode or when explicitly asked. Present plans in this format:
  - **Goal:** one sentence describing the intended outcome.
  - **Context:** only the relevant docs and code facts discovered.
  - **Plan:** numbered concrete steps.
  - **Risks:** edge cases, migrations, API changes, UI states, or compatibility concerns.
  - Always include a **branch strategy** (base, working branch, PR target) and **validation approach**.
- Keep plans short. Quote the relevant rule from `docs/` before proposing changes; if no doc covers it, ask before assuming.
- Trivial changes do not need plan mode: confirm intent in one line, then execute.
- Ask before broad, risky, architectural, migration, dependency, or API-contract changes.
- Keep work scoped to the ticket. Mention unrelated findings instead of fixing them silently.

## Strict Orchestrator-Only Main Session

- Main session is strictly **Orchestrator-only** to minimize context growth and prevent context rot.
- **Main owns:** user alignment, tradeoff and architecture discussion, writing `.notes/<slug>/plan.md`, dispatching workers, and human approval gates (plan, push/PR, release).
- **Always delegate to workers (never do directly in main):**
  - Reading full `docs/` files, reading `src/` or `tests/` to investigate bugs or features, and web/issue research -> **Investigator**.
  - Multi-file or app-code edits, branch creation, checkpoint commits, and end-of-task verification -> **Implementer**.
  - Reviewing `git diff develop...HEAD` against the plan, `docs/`, and `.greptile/rules.md` -> **Reviewer** in a fresh session independent of the Implementer.
- **Dispatch:** Use native subagents or separate worker sessions. Assign each role in its brief. If delegation is unavailable, pause and offer a brief for a separate session. Never take over delegated work in main.
- **Effort:** Cap workers at High or its equivalent unless the user explicitly asks for more. Use the default when tiers are unavailable.
- **No nested delegation:** Only main dispatches workers. Disable delegation for workers where supported and explicitly forbid it in every brief.
- **Return contract:** Workers write triage/investigation, implementation, and review notes to `.notes/<slug>/` (gitignored; main writes `plan.md`) and return concise digests (`<= 35` lines) to main.

## Repository Overview

Profilarr is a SvelteKit application running on Bun (`dist/build`), with Node 24 and pnpm for tooling, managing and syncing media configuration across Arr instances. It uses Svelte 5 (no runes), SQLite (WAL), Kysely (PCD cache only), Tailwind CSS 4, and an optional C# parser service.

The system is DB-first: application state lives in SQLite (`profilarr.db`), and PCD configuration is compiled from append-only ops into an in-memory cache used for reads, validation, and sync.

Runtime versions come from `.tool-versions` via `mise` (run `mise install` after bumping).

Useful commands: `pnpm install`, `pnpm dev`, `pnpm format`, `pnpm lint`, `pnpm check`, `pnpm test:unit`, `pnpm test:integration [path]`, `pnpm test:flows`, `pnpm generate:api-types`.

## Coding Conventions & Invariants

- **Svelte 5 without runes:** read page state from `#stores/page.ts`, never `$app/state`.
- **Imports:** use the closest `#` alias from `package.json`, or `./` inside it; never `../`; always include the real extension (`.ts`, `.svelte`, `index.ts`).
- **TypeScript:** do not use `any`.
- **UI:** use shared `#ui/*` components instead of raw interactive HTML (`docs/frontend/ui.md`). Discuss new UI components before creating them. Use `alertStore.add(type, message)` for feedback, dirty tracking for forms, and prefer routes over modals.
- **Public API:** extend `/api/v1/*` only; update OpenAPI YAML first and run `pnpm generate:api-types` (`docs/backend/api.md`).
- **Database:** add new migrations; never edit already-applied migrations; update `schema.sql` (`docs/backend/database.md`).
- **Docs & copy:** files in `docs/` describe how the system works now, not history or before/after measurements. Do not use em dashes in docs, issues, PRs, comments, or commit messages.
- **Dependencies:** prefer existing packages. Ask before adding, upgrading, replacing, or removing dependencies.

## Workflow, Commits & Local Testing Policy

- Branch off `develop` using `feat/`, `fix/`, `hotfix/`, `refactor/`, `chore/`, or `docs/`. Land changes via squash-merged PRs targeting `develop`.
- On a working branch, the Implementer may make checkpoint commits freely. Never add `Co-Authored-By` or AI attribution trailers.
- Never commit directly to or force-push `develop` or `main`. Only the user runs `pnpm release`. Use `pnpm release:dry` for review.
- Require explicit user approval for pushes, GitHub writes, destructive Git operations, and dependency changes. Honor existing approval for the same action. Run elevated commands individually.
- If no command hook is active, check sensitive commands (commits, the actions above, releases, and elevated commands) from the repo root with `python3 .agents/hooks/guard_commands.py --check 'command'`. Append `--elevated` for elevated commands. Keep secrets out of the check. Exit 0 allows the command subject to these rules and provider permissions, 1 requires approval, and 2 blocks it. See `.agents/hooks/README.md`.
- **TDD & Local Testing Policy:** follow TDD first for code changes where tests apply: write the tests first, confirm the new tests fail (Red), implement the full planned change, then run only the relevant verification checks once ready to present (Green). Do not run lint, typecheck, build, or full test suites repeatedly after small edits; PR CI runs the full matrix.
- PR CI builds x86 only; arm64 checks locally require QEMU + `docker buildx build --platform linux/arm64`.

## Session Hygiene & Skills

- `AGENTS.md`, `CLAUDE.md`, and `.agents/` are synced from `~/code/agent-dotfiles`. Do not edit them only in this workspace; edit in `~/code/agent-dotfiles`, commit and push, then run `python3 ~/code/agent-dotfiles/apply.py`.
- At session start and after compaction, if no fresh brief was injected, run `python3 .agents/scripts/session_brief.py` from the repo root for git state, TODOs, active notes, and the docs index. On an explicit `session start`, confirm you are caught up and ask what we are working on without eagerly reading `docs/`.
- **`.notes/` hygiene:** Keep top-level `.notes/TODO.md` for one-off reminders and active release checklists. Delete finished one-off ticket folders and closed/declined triage folders when done; keep a folder only by exception for long-lived trackers or risky migrations.
- Where measured usage is available, the context hook warns once at 200k and 300k tokens and flags main turns adding at least 35k tokens without delegation. Keep working. Never estimate token counts or mention them unless the hook warned on this turn.
- Load skills on demand:
  - `triage:` -> `triage`
  - `ticket start`, investigation, implementation, or code review -> `profilarr-workflow`
  - `ticket complete` -> `ticket-complete`
  - `cut release vX.Y.Z` -> `release-cut`
