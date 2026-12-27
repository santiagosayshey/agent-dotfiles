# AGENTS.md

## Collaboration Model

- When the user describes an issue or ticket, treat it as context, not a request to plan or edit. Investigate (via subagent when `ticket start` or research is needed), ask clarifying questions if intent is unclear, and wait.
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
- **Main owns:** user alignment, tradeoff and architecture discussion, writing `.notes/<slug>/plan.md`, dispatching subagents, and human approval gates (plan, push/PR, release).
- **Always delegate to subagents (never do directly in main):**
  - Reading full `docs/` files, reading `src/` or `tests/` to investigate bugs or features, and web/issue research -> **Investigator**.
  - Multi-file or app-code edits, branch creation, checkpoint commits, and end-of-task verification -> **Implementer**.
  - Reviewing `git diff develop...HEAD` against the plan, `docs/`, and `.greptile/rules.md` -> **Reviewer**.
- **Subagent model cap:** Cap all subagents at `High` (for example `Gemini Neon (High)`). Never let subagents inherit `XHigh` unless the user explicitly asks.
- **Leaf safety:** Define write/review subagents with `EnableSubagentTools: false` so subagents cannot spawn nested trees.
- **Return contract:** Subagents write full investigations, plans, and reviews to `.notes/<slug>/` (gitignored) and return concise digests (`<= 35` lines) to main.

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

- Nothing is committed directly to `develop`; all changes land via squash-merged PRs targeting `develop`.
- Branch off `develop` using `feat/`, `fix/`, `hotfix/`, `refactor/`, `chore/`, or `docs/`.
- **Branch commits:** on a working branch, the Implementer may make checkpoint commits freely in whatever order helps track and revert work. Never push without explicit approval, never commit on `develop`, and never add `Co-Authored-By` or AI attribution trailers.
- **Local Testing Policy:** do not run lint, typecheck, build, or test suites repeatedly after small edits. Finish the planned implementation first, then run only the relevant verification checks once ready to present; PR CI runs the full matrix.
- PR CI builds x86 only; arm64 checks locally require QEMU + `docker buildx build --platform linux/arm64`.

## Session Hygiene & Skills

- `.agents/hooks/session_start.py` automatically injects git state, the `docs/` index, active `.notes/` slugs, and the current `.release-plan.md` target. On `session start`, confirm you are caught up and ask what we are working on without eagerly reading `docs/`.
- `.agents/hooks/compaction_alert.py` fires one-shot context warnings at `200k` and `300k` tokens (no hard stop) and flags `>= 35k` un-delegated main-turn spikes. Do not estimate or mention token counts unless the hook fired on this turn.
- Load skills on demand:
  - `ticket start`, investigation, implementation, or code review -> `profilarr-workflow`
  - `ticket complete` -> `ticket-complete`
  - `cut release vX.Y.Z` -> `release-cut`
