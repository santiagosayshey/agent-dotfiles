---
name: release-cut
description: >-
  Cut a Profilarr release tag (`cut release vX.Y.Z`): verify develop, compare
  release dry-run against .release-plan.md, watch the release workflow, confirm
  GitHub release notes, and roll over .release-plan.md and .release-notes.md.
---

# Release Cut (`cut release vX.Y.Z`)

Follow these steps in order:

1. **Check `develop` and release plan alignment:**
   - Confirm `develop` is clean and up to date with `origin/develop`.
   - Compare `pnpm release:dry` against the included list in `.release-plan.md` and report anything missing on either side.
2. **Preview release notes:**
   - Run `pnpm release:dry vX.Y.Z .release-notes.md` and show the output.
   - Wait for user approval.
3. **User runs the release command:**
   - The user runs `pnpm release vX.Y.Z .release-notes.md` themselves (it pushes a public tag and asks them to type the version to confirm). Never run `pnpm release` directly.
4. **Verify release workflow and GitHub release:**
   - Watch the GitHub Actions release workflow until completion.
   - Confirm the published GitHub release shows the expected intro from `.release-notes.md`.
5. **Update local release tracking:**
   - Mark the section in `.release-plan.md` as released with status, release date, and release link.
   - List any release-day tasks noted under that section (for example publishing advisories, merging companion `profilarr.com` PRs, bulletin announcements) and ask before doing anything public.
   - Empty `.release-notes.md`.
   - Ask what goes in the next cut and start its section in `.release-plan.md`.
