---
name: forgejo-workflow
description: >-
  Forgejo (`tea`) issue and pull request workflow for Orion, including duplicate
  checks, draft approval gates, `ticket complete` PR creation, Woodpecker CI
  status polling, and opt-in review watching.
---

# Orion Forgejo Issue & PR Workflow

All Forgejo commands use `--login orion --repo santiagosayshey/orion` (account: `Claude`). Never merge PRs, and never create, edit, comment on, label, or close issues/PRs without Sam approving the exact draft in chat first.

## 1. Issues (`tea issues`)

- **Check duplicates first:**
  `tea issues list --login orion --repo santiagosayshey/orion --state all --keyword '<term>'`
  (read one with `tea issues <id> --login orion --repo santiagosayshey/orion --comments`).
- **Draft style:** Plain sentence title (not Conventional Commit). One or two short prose paragraphs stating the problem or goal (plus genuinely relevant caveats or upstream links). Never include definitions of done, task lists, or validation checklists. Show draft as a quoted block and wait for approval.
- **Create (after approval):**
  `tea issues create --login orion --repo santiagosayshey/orion --title '...' --description '...'` (note `--description`, not `--body`).
- **Close without PR (after draft comment approval):**
  `tea comments <id> --login orion --repo santiagosayshey/orion --description '...'`
  `tea issues close <id> --login orion --repo santiagosayshey/orion`

## 2. `ticket complete` & Pull Requests (`tea pulls`)

1. Check `git status --short --branch` and `git log --oneline origin/main..HEAD`. Ask before committing any uncommitted changes.
2. Propose a **Conventional Commit** PR title (Orion squash-merges, so the PR title becomes the `main` commit; see `docs/contributing.md`) and a short description (`Closes #<id>.` + 1 short paragraph + 2-4 bullets on what changed and why; omit file lists, command dumps, and validation claims). Wait for Sam's approval.
3. Push and open PR once approved:
   ```bash
   git push -u origin <branch>
   tea pulls create --login orion --repo santiagosayshey/orion --base main --head <branch> --title '...' --description '...'
   ```
4. **Wait for Woodpecker CI (`validate` & `pr-title`):** Guard against `"null"` before Woodpecker posts initial status:
   ```bash
   base=http://forgejo.orion/api/v1/repos/santiagosayshey/orion
   sha=$(git rev-parse HEAD)
   until st=$(curl -sf --max-time 10 "$base/commits/$sha/status" | jq -r '.state // "pending"') && [ "$st" != "pending" ] && [ "$st" != "null" ] && [ -n "$st" ]; do sleep 5; done
   curl -sf --max-time 10 "$base/commits/$sha/status" | jq -r '.state, (.statuses[]? | "\(.context) \(.status) \(.target_url)")'
   ```
5. Report CI status. If `failure`, fetch the failing Woodpecker log URL, quote the error, and present an Audit Card for the fix. Only start `tools/pr/watch <pr>` in the background if Sam says he is leaving a Forgejo review.
