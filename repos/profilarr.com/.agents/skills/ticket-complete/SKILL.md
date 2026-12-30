---
name: ticket-complete
description: >-
  Finish a profilarr.com working branch: inspect git tree, propose PR title and
  body, push and open PR against develop, watch CI, and handle companion
  profilarr PR handoff. Load when the user says `ticket complete`.
---

# Ticket Complete

Follow these steps in order when finishing the current branch:

1. **Inspect the git tree.** Check branch name, `git status --short`, and `git log --oneline develop..HEAD`. If there are uncommitted changes, ask whether to commit them before continuing.
2. **Propose PR title and body, then wait for approval.**
   - Cover every commit on the branch ahead of `develop`.
   - **PR title:** conventional commit format (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`, `style:`) because squash merge uses the PR title as the commit message on `develop`. No em dashes.
   - **PR body:** concise short dot points stating what changed and why.
   - Include `Closes #123` for any closed issues, and link a companion `Dictionarry-Hub/profilarr` PR or issue when relevant.
   - Do not add a validation or testing section unless explicitly requested.
   - Do not include em dashes, process narration, generated summaries, or unrelated context.
3. **Push and open the PR** (only after user approval):
   - Push the branch (`git push -u origin <branch>`) and open the PR targeting `develop` (`gh pr create --base develop --title ... --body ...`).
   - If the push fails, stop and report the error.
4. **Watch CI in the background:**
   - Start a background watcher with `gh pr checks <number> --repo Dictionarry-Hub/profilarr.com --watch --fail-fast` (`WaitMsBeforeAsync: 500`) so the user can keep working while CI runs.
5. **Report CI results:**
   - When the watcher exits, report the outcome. If every check passed, say the PR is ready to merge and note that merging to `develop` deploys live to `profilarr.com` immediately. If any check failed, name the failing job and quote the relevant lines from its log.
6. **Companion `profilarr` PR reminder:**
   - If this PR documents changes for an open `Dictionarry-Hub/profilarr` PR, remind the user to paste the full URL (`https://github.com/Dictionarry-Hub/profilarr.com/pull/<number>`) into that `profilarr` PR's `User-facing docs` section so Potty picks it up. Do not edit the `profilarr` PR without approval.
7. **After merge:**
   - Ask whether to remove `.notes/<slug>/` for the completed ticket (and update `.notes/TODO.md` if it tracked the item).
