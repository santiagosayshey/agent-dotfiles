#!/usr/bin/env python3
"""PreToolUse guard for Orion: blocks reading .env, appdata/, and secrets/."""

from __future__ import annotations

import json
import re
import sys

SECRET_PATH_RE = re.compile(
    r"(^|/)(appdata|secrets)(/|$)|(^|/)\.env(\.|$)",
    re.IGNORECASE,
)


def _emit(decision: str, reason: str = "") -> None:
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    print(json.dumps(out))


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        _emit("allow")
        return 0

    tc = payload.get("toolCall") or {}
    tname = str(tc.get("name") or "")
    args = tc.get("args") or {}

    if tname in ("read_file", "view_file"):
        path = str(args.get("Path") or args.get("AbsolutePath") or "")
        if not path.endswith(".env.example") and SECRET_PATH_RE.search(path.replace("\\", "/")):
            _emit("deny", "Blocked read_file on secret path (.env, appdata/, or secrets/).")
            return 0

    elif tname == "run_command":
        cmd = str(args.get("CommandLine") or "")
        if ".env.example" not in cmd and re.search(
            r"\b(cat|head|tail|less|grep|awk|sed)\b.*(\.env\b|/appdata/|/secrets/)", cmd
        ):
            _emit("deny", "Blocked shell read of .env, appdata/, or secrets/ in Orion.")
            return 0

    _emit("allow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
