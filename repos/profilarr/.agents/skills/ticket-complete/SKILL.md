---
name: ticket-complete
description: >-
  Finish a Profilarr working branch: inspect git tree, propose PR title and
  body following the PR template, push and open PR against develop, watch CI,
  summarize Greptile and Potty feedback, and update release plan on merge. Load
  when the user says `ticket complete`.
---

# Ticket Complete

Follow these steps in order when finishing the current branch:

1. **Inspect the git tree.** Check branch name, `git status --short`, and `git log --oneline develop..HEAD`. If there are uncommitted changes, ask whether to commit them before continuing.
2. **Propose PR title and body, then wait for approval.**
   - Cover every commit on the branch ahead of `develop`.
   - **PR title:** conventional commit format (`feat:`, `fix:`, `refactor:`, `chore:`, `docs:`) because squash merge uses the PR title as the commit message on `develop`. No em dashes.
   - **PR body:** follow `.github/pull_request_template.md`. Keep its `##` headings and answer every required section (`Description`, `User-facing docs`, `Technical docs`, `Testing`, `Confirmation`). Remove `Related issue` and `Upgrade impact` when they do not apply.
   - **Description:** one plain sentence stating at a high level what changed. No full file paths, no per-file bullets. For investigation-driven PRs, a short `### Background` with the cause and key numbers is fine. Keep every section short.
   - **User-facing docs:** link the companion `profilarr.com` PR as a full URL (`https://github.com/Dictionarry-Hub/profilarr.com/pull/N`), or explain why no update is needed. Never use the short `owner/repo#N` form (the docs review workflow greps for the full URL).
   - **Technical docs:** name updated `docs/` files, or explain why none are needed.
   - **Testing:** if tests were added or updated, describe what they cover. If automated tests do not apply (such as docs, `.gitignore`, or trivial chores), state why in one sentence and stop; do not invent "Verify by..." recipes or manual verification steps unless a real manual check was performed on an untested code change. Never restate what CI runs, and never describe how tests were run or whether they passed or failed.
   - **Confirmation:** tick all three checkboxes.
   - Do not include em dashes, process narration, generated summaries, or unrelated context.
3. **Push and open the PR** (only after user approval):
   - Push the branch (`git push -u origin <branch>`) and open the PR targeting `develop` (`gh pr create --base develop --title ... --body ...`).
   - If the push fails, stop and report the error.
4. **Watch CI in the background:**
   - Start a background watcher with `gh pr checks <number> --repo Dictionarry-Hub/profilarr --watch --fail-fast` (`WaitMsBeforeAsync: 500`) so the user can keep working while CI runs.
5. **Report CI results:**
   - When the watcher exits, report the outcome. If every check passed, say the PR is ready to merge. If any check failed, name the failing job and quote the relevant lines from its log.
6. **Summarize automated reviews:**
   - Read the latest Greptile and Potty (`Docs Review`) comments on the PR and summarize their findings in plain language. Do not act on them until asked.
7. **Re-review rules:**
   - Pushing code fixes triggers both Greptile and Potty automatically on non-draft maintainer PRs.
   - Adding a companion `profilarr.com` PR link to the PR body also triggers Potty automatically; comment `@potty review` only when re-running without a new push (for example after updating a companion `profilarr.com` PR) or on contributor PRs.
8. **After merge:**
   - When the user says the PR is merged, assign the PR to the active release milestone (for example `v2.4.0`, asking if unclear) and ensure it is in the `Testing` column on GitHub Project #3 (`Profilarr Roadmap`, owner `Dictionarry-Hub`), skipping Dependabot PRs.
   - If it changes behavior users should know about, add a bullet under `### Upgrade notes` in `.release-notes.md`. If it has off-repo release-day tasks (companion `profilarr.com` PRs or soak checks), add a checkbox under the active `Release vX.Y.Z` heading in `.notes/TODO.md` (using `.notes/release-vX.Y.Z.md` only if a standalone file exists).
   - Remove `.notes/<slug>/` by default once merged for finished one-off tickets (keeping it only if flagged as a long-lived tracker or large/risky migration).
