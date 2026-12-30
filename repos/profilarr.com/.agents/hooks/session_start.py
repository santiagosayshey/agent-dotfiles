#!/usr/bin/env python3
"""SessionStart hook: inject deterministic profilarr.com git state, .notes/ status, and docs index."""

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
        "Deterministic profilarr.com session brief loaded via SessionStart hook. "
        "Keep main context strictly Orchestrator-only: use the docs index below to route "
        "Investigator subagents instead of eagerly reading docs/, src/, tooling/, or worker/ in main. "
        "Load profilarr-com-workflow on ticket start or before dispatching Investigator, Implementer, "
        "or Reviewer subagents, and ticket-complete when finishing a branch.\n\n"
        + brief
    )

    result = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": system_msg,
                    "metadata": {
                        "user_markdown": (
                            "**[profilarr.com Session Brief]** Loaded git state, `.notes/` status, "
                            "and `docs/` index."
                        )
                    },
                }
            }
        ]
    }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
