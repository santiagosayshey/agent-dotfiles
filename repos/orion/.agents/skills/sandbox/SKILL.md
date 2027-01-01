---
name: sandbox
description: >-
  Start, use, and tear down the workstation decision and API-proxy sandbox
  (`tools/sandbox`, `http://localhost:8080`) for Kometa visual/theme approvals
  and key-free TMDb (`/tmdb/*`) and Plex (`/plex/*`) queries.
---

# Workstation Sandbox (`tools/sandbox` on `http://localhost:8080`)

See `docs/sandbox.md` for architecture; the authoritative API contract for decisions (`choose`, `compare`, `approve`, etc.) is served live by the container at `http://localhost:8080/llms.txt`. Never read `tools/sandbox/.env`.

## 1. Bring Sandbox Up & Load Live Rules

Always pass `--project-directory tools/sandbox` from the repo root so Docker Compose loads `tools/sandbox/.env` without the agent ever reading secrets:

```bash
docker compose --project-directory tools/sandbox up -d
curl -sf http://localhost:8080/llms.txt
curl -sf http://localhost:8080/upstreams
```

*(If `llms.txt` or image behavior is out of date, run `docker compose --project-directory tools/sandbox pull && docker compose --project-directory tools/sandbox up -d`.)*

## 2. Using the Sandbox

- **Key-free TMDb & Plex queries:** Query `http://localhost:8080/tmdb/3/...` and `http://localhost:8080/plex/...` instead of touching API keys or tokens (`GET /upstreams` lists allowed routes).
- **Pull lossless FLAC tracks from Plex Music:** Look up the Music section key from `GET /plex/library/sections`, query `GET /plex/library/sections/<music-id>/all?type=10&title=...` to read `Part.key`, and fetch `GET /plex<Part.key>?download=1` (`?download=1` is required or Plex returns `503`).
- **Kometa decisions (`docs/sandbox.md`):** Encode candidate assets with `scripts/kometa/encode-asset` (or `encode-theme`) *before* uploading so Sam judges the exact file that would be committed:
  - Multiple candidates -> `choose` (attach current `apps/kometa/config/assets/...` file for context).
  - Single replacement -> `compare` (`current` vs `new`).
  - Theme or single new asset -> `approve`.
- Give Sam the `http://localhost:8080` link, read the decision result over HTTP once he answers, and copy approved files into `apps/kometa/config/assets/` (`movies/<tmdb-id>/`, `shows/<tvdb-id>/`, `collections/<kebab-slug>/`).

## 3. Teardown

Sandbox state lives in a 512 MB tmpfs; tear it down once review work for the session is finished:

```bash
docker compose --project-directory tools/sandbox down
```
