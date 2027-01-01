---
name: triage
description: >-
  Evaluate a single GitHub issue, PR, feature request, or informal note before
  deciding whether to build, defer, or decline. Load when the user starts a
  message with `triage:`.
---

# Profilarr Triage (`triage:`)

Evaluate an inbound issue, PR, or idea in read-only mode so the user can have an opinionated peer discussion on fit, tradeoffs, and direction without assuming a plan or code change will follow.

## Trigger & Scope

- **Trigger:** `triage:` followed by an issue number, PR number, URL, or raw text/notes (inline or multi-line).
- **Single item by default:** Focus on one item per triage. Only group multiple items when they are directly related and need a combined decision.

## Workflow (Orchestrator-Only)

1. Pick a short, descriptive slug for `.notes/<slug>/` (for example `issue-1091-xyz` or `security-advisories`).
2. Select 1-4 likely relevant docs from the session’s docs index (or list doc filenames if missing). Include `docs/ARCHITECTURE.md` if secondary subsystems appear.
3. Follow the delegation and effort rules in `AGENTS.md`. Dispatch an Investigator using the brief below via a native subagent or separate worker session. If unavailable, pause and offer the brief for a separate session.
4. The Investigator reads code/docs/git, runs read-only `gh` commands (issues, PRs, search), writes `.notes/<slug>/triage.md`, and returns a `<= 35`-line digest.
5. Translate the digest into a plain, high-level peer discussion and wait.
   - Do NOT propose a formal plan or start edits until the user asks.
   - Never draft GitHub replies unless the user explicitly asks.

## Exits

- **Promote to `ticket start`:** Keep `.notes/<slug>/triage.md` in place. When the user moves to `ticket start`, `profilarr-workflow` builds directly on `triage.md` instead of repeating the investigation.
- **Close, decline, or park:** Delete `.notes/<slug>/` once the discussion wraps up. If parking for later, optionally add a 1-line entry to `.notes/TODO.md`. Keep the folder only if the user explicitly asks.

## Brief Template (Investigator Triage)

```text
Role: Triage Investigator - <slug>

Goal:
Triage <issue / PR / pasted request summary> for Profilarr and write a concise triage report to `.notes/<slug>/triage.md`.

Starting Docs (read first, and check `docs/ARCHITECTURE.md` if secondary subsystems appear):
- <list 1-4 docs from the docs index>

Boundaries:
- Work directly within this role. Do not delegate or launch other workers.
- Strictly read-only on repo files and git history. Write ONLY `.notes/<slug>/triage.md`.
- Do NOT edit source/docs/test files, do NOT create branches/commits, do NOT run test suites.
- Read-only `gh` commands are allowed (`gh issue view`, `gh pr view`, `gh issue list --search`, `gh pr list --search`). Run each command separately when requesting elevated permissions.
- Do NOT use em dashes in `.notes/<slug>/triage.md`.

Report Structure (`.notes/<slug>/triage.md`):
1. Request synthesis: what is being asked, reported, or proposed; key assumptions and missing info.
2. Current behavior and governing `docs/` rules (quote relevant rules verbatim with file/section links where applicable, plus `file:line` references).
3. Related or duplicate GitHub issues/PRs and historical context.
4. Rough blast radius, feasibility, and architecture fit (DB/migration, PCD schema bump, `/api/v1/*`, Arr sync, UI, `profilarr.com` docs).
5. Candid assessment and soft options forward (including deferring, declining, workarounds, or simpler alternatives; do not lock in a plan).

Return Digest (<= 35 lines):
- File path: `.notes/<slug>/triage.md`
- Request summary & unknowns
- Governing doc rules & current behavior (`file:line`)
- Related issues/PRs
- Blast radius, candid take, and soft options
```
