---
name: kometa-assets
description: >-
  Kometa posters, collections, and theme music workflow for Orion, covering
  `docs/kometa.md`, `scripts/kometa/*` encoders, size/tag validation rules, and
  zero-bloat media inspection alongside the `sandbox` skill.
---

# Kometa & Artwork Asset Workflow

Read `docs/kometa.md` (and load the `sandbox` skill for `http://localhost:8080` visual/theme decisions and key-free `/tmdb/*` & `/plex/*` lookups; load `understudy` for actor portraits). Keep main context free of raw media bloat.

## Strict Media Rules

1. **Never `read_file` audio or video** (blocked globally by `guard_media.py`). Use `ffprobe` / `ffmpeg` via `run_command` to inspect duration, loudness, codecs, or trim windows.
2. **Never load batches of high-res PNG/JPGs into main:** Delegate visual checks (alignment, text legibility, cropping) to a `research` subagent (`Role: "Photo Analyst"`, `Model: "Gemini Helium (Medium)"`).
3. **Use `sandbox` (`http://localhost:8080`) for Sam's sign-off:** Load the `sandbox` skill to spin up `tools/sandbox`, read `/llms.txt`, and submit encoded candidates as `choose`, `compare`, or `approve` decisions rather than dumping raw files into chat.
4. **Never scan personal Windows folders** (`/mnt/c/Users/.../Downloads` or `Music`) unless Sam explicitly provides an exact file path.

## Asset & Validator Requirements (`docs/kometa.md`)

- When a track is already in the Plex Music library, pull the lossless FLAC via the `sandbox` Plex proxy instead of downloading from YouTube or scanning local folders.
- Use existing `scripts/kometa/` helpers (`compose-title`, `compose-collection`, `encode-asset`, `encode-theme`) so output format, dimensions, loudness normalization, ID3 tags, and YAML comments match Woodpecker `validate` rules.
- Keep images `<= 3 MB` and encoded themes `<= 10 MB` with required `# track, source` comments (no remote `url_poster` / `url_background` in tracked Kometa YAML).
