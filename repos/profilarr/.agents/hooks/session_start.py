#!/usr/bin/env python3
"""SessionStart hook: inject deterministic Profilarr git state, release target, and docs index."""

from __future__ import annotations

import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


def _resolve_repo_root(payload: dict) -> Path:
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws:
        return Path(str(ws[0]))
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd:
        return Path(cwd)
    return Path.cwd()


def main() -> None:
    payload: dict = {}
    try:
        loaded = json.load(sys.stdin)
        if isinstance(loaded, dict):
            payload = loaded
    except Exception:
        pass

    try:
        from session_brief import build_brief

        brief = build_brief(_resolve_repo_root(payload))
    except Exception:
        print("{}")
        return

    system_msg = (
        "Deterministic Profilarr session brief loaded via SessionStart hook. "
        "Keep main context strictly Orchestrator-only: use the docs index below to route "
        "Investigator subagents instead of eagerly reading docs/ or src/ in main. "
        "Load profilarr-workflow on ticket start, ticket-complete when finishing a branch, "
        "and release-cut when cutting a release.\n\n"
        + brief
    )

    result = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": system_msg,
                    "metadata": {
                        "user_markdown": (
                            "**[Profilarr Session Brief]** Loaded git state, active release target, "
                            "`.notes/` status, and `docs/` index."
                        )
                    },
                }
            }
        ]
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
