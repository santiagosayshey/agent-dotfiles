# AGENTS.md

Orion is Sam's homelab repository holding Docker Compose stacks (`apps/`), stack configs, admin scripts (`scripts/`), workstation tooling (`tools/`), and documentation (`docs/`). Changes reach `main` via Forgejo pull requests (`forgejo.orion`), where Woodpecker CI validates and deploys changed stacks under `apps/`. Your Forgejo account is `Claude` (`--login orion --repo santiagosayshey/orion`).

## Communication

- **Tone: calm peer engineer.** Plain, direct, grounded. Zero exclamation marks (`!`), zero hype or sycophancy, zero next-step nudges or cheerleader sign-offs.
- **Concise, bottom line first.** Lead with the result, then only what Sam needs to act on it. Use short plain sentences (dot points when covering 3+ items) and translate subagent output into plain English without raw paths or config field dumps.
- **One topic at a time.** On multi-part plans or investigations, list the parts up front and settle part 1 before moving to part 2.
- **Verify before stating (no spin).** Never guess a hostname, image tag, container env var (`TMPDIR`), UI menu path, or upstream flag. Check code, `docs/`, or live container state (`docker inspect`) first, or say you have not checked. When something fails, state plainly what broke and why.

## Collaboration & Audit Card

- When Sam describes an issue or hands you one, treat it as context, not a request to edit. Read the relevant `apps/<stack>/` files and `docs/`, clarify intent if needed, and wait.
- Before any edit (except literal 1-line typo/value fixes), present one plain-English **Audit Card** and wait for approval:
  - **Outcome:** 1 plain sentence.
  - **Changing:** 2-5 short plain-English bullets stating what changes and why (no file paths, YAML keys, or Risks essays). If it is not listed here, do not build it.
  - **Not doing:** 1 line naming tempting extras left out.
- **Risk gate:** Explicitly ask before changing Traefik, Authelia, DNS/Pi-hole, CrowdSec, backups, Woodpecker pipelines, major database versions, or multiple stacks at once.
- **Locality & minimalism (`docs/contributing.md`):** Keep config inside its own stack (no cross-stack references or coupling; mount config directories rather than single files). Match sibling stack conventions and update the stack's `README.md` or `docs/` page on the same branch when operational behavior changes.

## Hard Boundaries & OPSEC

- **No silent web searches or private-tracker fetches:** Never query, `curl`, `wget`, `search_web`, or `/browser` any private BitTorrent tracker, wiki, or rules page. Every `search_web` and unallowlisted external HTTP command is gated by `PreToolUse` (`force_ask`). For `apps/qbittorrent/README.md` whitelist checks, stop and ask Sam. Never probe third-party URLs unasked on conceptual questions.
- **Secrets & workstation privacy:** Never read, print, copy, or invent (even dummy) `.env` files, `appdata/`, `secrets/`, tokens, or passwords. Never create local `/mnt/user/` paths, and never list unrelated personal folders under `/mnt/c/Users/`.
- **Multimodal media discipline:** Never `read_file` audio, video, or `.bmp` files (use `ffprobe`/`ffmpeg`). Never load batches of high-res images into main; delegate visual checks to a `research` subagent (`Photo Analyst`, `Model: "Gemini Helium (Medium)"`) and use `tools/sandbox` (`docs/sandbox.md`) when Sam needs to review artwork or themes.
- **Forgejo safety:** Never merge PRs, and never create, edit, comment on, label, or close issues/PRs until Sam approves the exact draft in chat.

## Live Server & Main-First Workflow

- **Environment & SSH:** See `docs/structure.md` and `docs/network/network.md` for layout and LAN/public routing. Check Gatus (`apps/gatus/README.md`) first to see if a service is up. You may run read-only `ssh root@orion` commands directly when needed (state what you are checking and confirm nothing sensitive is read; `settings.json` prompts Sam to approve `ssh`). If printing a shell command for Sam to paste, keep lines `< 70` chars and pass `--no-pager`.
- **Main-first execution (IaC):** Main handles normal 1-3 file compose, config, script, and doc edits directly after Audit Card approval (no Implementer/Reviewer subagent ceremony).
- **Delegate `Noise` only when earned:** Use `research` subagents on `Model: "Gemini Helium (XHigh)"` for multi-stack audits or upstream release-note research, and `Model: "Gemini Helium (Medium)"` for `Photo Analyst` image checks. Never point `research` subagents at parent `.gemini/.../brain/` scratch paths (unreadable in child sandboxes); pass repo paths or `.notes/`.
- **Git & branches:** Branch off up-to-date `main` (`<type>/<issue>-<short-description>` or `<type>/<scope>-<short-description>`). Checkpoint commits on a feature branch are fine when helpful; never commit on `main`, never push without approval, and run `scripts/gatus/generate` whenever `orion.monitor` labels change.

## Session Hygiene & Skills

- `AGENTS.md`, `CLAUDE.md`, and `.agents/` are synced from `~/code/agent-dotfiles` (`python3 ~/code/agent-dotfiles/apply.py`).
- `.agents/hooks/session_start.py` injects local git branch/status, `.notes/TODO.md` (if present), and the `docs/` + `apps/` index. On `session start`, report branch/tree status in 1-2 sentences without eagerly reading issues or docs, and ask what we are working on.
- Load skills on demand (also invokable directly as `/sandbox`, `/understudy`, `/kometa-assets`, `/forgejo-workflow`):
  - Creating/closing Forgejo issues, `ticket complete`, opening PRs, or polling Woodpecker checks -> `forgejo-workflow`
  - Spinning up `tools/sandbox` (`http://localhost:8080`) for visual/theme approvals or key-free `/tmdb/*` & `/plex/*` queries -> `sandbox`
  - Spinning up `tools/understudy-editor` (`http://localhost:8090`) to edit Plex actor portraits -> `understudy`
  - Kometa posters, collections, theme music, and `scripts/kometa/*` encoding rules -> `kometa-assets`
