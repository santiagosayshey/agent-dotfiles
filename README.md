# agent-dotfiles

Personal coding-agent configurations, hooks, scripts, and skills managed outside project repositories and applied via symlinks.

## Philosophy

Coding-agent setups (rules, lifecycle hooks, skills, delegation patterns, and context guardrails) are personal developer tooling, not project source code. They reflect how you work and which tools you use (Antigravity, Claude Code, Codex, and so on), in the same category as `.zshrc`, `.vimrc`, or editor preferences.

Checking agent harnesses into a project repository creates three problems:

- **Tool lock-in:** Contributors use different editors and agents; committing one tool's setup clutters the repo for everyone else.
- **Documentation drift:** Project facts duplicated into an agent prompt go stale while real `docs/` move on.
- **History noise:** Tuning hooks, skills, or model rules creates repo churn unrelated to the software itself.

Keeping the boundary clean solves all three:

- **Shared project truth lives in each repo's `docs/`**, where humans and any agent read the same source of truth.
- **Personal agent plumbing lives here**, versioned across machines and symlinked into target repos via `manifest.json`, while those paths stay gitignored in the project.

## Usage

```bash
python3 apply.py --dry-run          # preview symlinks
python3 apply.py                    # apply all configured targets
python3 apply.py --target profilarr # apply a single target
python3 apply.py --check            # verify links match manifest.json
python3 apply.py --force            # replace existing regular files (backs up to *.bak)
```

## Layout

- `manifest.json`: maps source files and directories in this repo to target locations on disk.
- `apply.py`: stdlib-only Python script that creates and verifies symlinks from `manifest.json`.
- `repos/<name>/`: per-repository agent rules, hooks, scripts, and skills.
- `global/`: optional machine-wide configs (for example `~/.gemini/` or `~/.claude/`).
