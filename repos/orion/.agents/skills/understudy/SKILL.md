---
name: understudy
description: >-
  Start, verify, and tear down the workstation Understudy portrait editor
  (`tools/understudy-editor`, `http://localhost:8090`) and review resulting
  `apps/understudy/config/` changes.
---

# Understudy Workstation Editor (`tools/understudy-editor` on `http://localhost:8090`)

See `apps/understudy/README.md`. The editor runs locally on the workstation against Plex on `orion` and writes `1000x1000` portraits plus `configuration.yml` directly into `apps/understudy/config/`. Never read `tools/understudy-editor/.env` or `apps/understudy/.env`.

## 1. Start Editor & Verify Readiness

Run with `--project-directory tools/understudy-editor` from the repo root so Docker Compose resolves `tools/understudy-editor/.env` and the `../../apps/understudy/config` bind mounts cleanly:

```bash
docker compose --project-directory tools/understudy-editor up -d
curl -sf -o /dev/null -w "%{http_code}\n" http://localhost:8090/
```

Tell Sam `http://localhost:8090` is ready and wait while he searches, crops, and applies portraits from the browser review drawer.

## 2. Inspect Changes & Tear Down

Once Sam says he is finished in the editor:

1. Stop the workstation container:
   ```bash
   docker compose --project-directory tools/understudy-editor down
   ```
2. Check `git status --short apps/understudy/config` and `git diff apps/understudy/config/configuration.yml` (do not bulk-load portrait JPEGs into `read_file`; use `Photo Analyst` on `Gemini Helium (Medium)` only if Sam asks for a visual check).
3. Proceed with commit / `forgejo-workflow` PR when Sam asks (merging into `main` recreates `understudy` on the server and clears Plex's photo cache automatically; remind Sam to hard-refresh the Plex client).
