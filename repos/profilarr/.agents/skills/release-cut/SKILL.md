---
name: release-cut
description: >-
  Cut a Profilarr release tag (`cut release vX.Y.Z`): verify develop, compare
  release dry-run against the GitHub milestone and local release checklist,
  watch the release workflow, confirm GitHub release notes, and roll over
  milestones and Project #3 cards.
---

# Release Cut (`cut release vX.Y.Z`)

Follow these steps in order:

1. **Check `develop`, milestone, and checklist alignment:**
   - Confirm `develop` is clean and up to date with `origin/develop`.
   - Compare `pnpm release:dry` against the `vX.Y.Z` GitHub milestone and report anything missing on either side.
   - Review the `Release vX.Y.Z` section in `.notes/TODO.md` (and `.notes/release-vX.Y.Z.md` if present) for remaining soak checks, companion `profilarr.com` PRs, and open decisions.
   - Remind the user to check GitHub's private Security Advisories tab for any draft advisories tied to this release.
2. **Preview release notes:**
   - Run `pnpm release:dry vX.Y.Z .release-notes.md` and show the output.
   - Wait for user approval.
3. **User runs the release command:**
   - The user runs `pnpm release vX.Y.Z .release-notes.md` themselves (it pushes a public tag and asks them to type the version to confirm). Never run `pnpm release` directly.
4. **Verify release workflow and GitHub release:**
   - Watch the GitHub Actions release workflow until completion.
   - Confirm the published GitHub release shows the expected intro from `.release-notes.md`.
5. **Roll over tracking state:**
   - Move `vX.Y.Z` items on GitHub Project #3 (`Profilarr Roadmap`, owner `Dictionarry-Hub`) from `Testing` to `Released`, and close the `vX.Y.Z` milestone.
   - List any post-release tasks from the `Release vX.Y.Z` section in `.notes/TODO.md` (and `.notes/release-vX.Y.Z.md` if present), such as publishing advisories, merging companion `profilarr.com` PRs, or bulletin announcements, and ask before doing anything public.
   - Empty `.release-notes.md`, clean up the completed `Release vX.Y.Z` section in `.notes/TODO.md`, and remove `.notes/release-vX.Y.Z.md` if present.
   - Ensure the next target milestone exists on GitHub.
