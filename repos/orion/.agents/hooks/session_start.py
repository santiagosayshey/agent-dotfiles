#!/usr/bin/env python3
"""SessionStart hook injecting Orion git state and stack/docs index."""

from __future__ import annotations

import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _resolve_repo(payload: dict) -> Path:
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws:
        return Path(str(ws[0]))
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd:
        return Path(cwd)
    return Path.cwd()


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    try:
        from session_brief import build_brief
        brief = build_brief(_resolve_repo(payload))
    except Exception:
        print("{}")
        return

    print(
        json.dumps(
            {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": brief,
                            "metadata": {"user_markdown": ""},
                        }
                    }
                ]
            }
        )
    )


if __name__ == "__main__":
    main()
