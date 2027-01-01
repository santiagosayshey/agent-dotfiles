#!/usr/bin/env python3
"""Global PreToolUse hook blocking persistent audio, video, and .bmp ingestion in read_file."""

from __future__ import annotations

import json
import os
import sys

BLOCKED_EXTS = frozenset({
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".aiff", ".wma",
    ".mp4", ".webm", ".mkv", ".mov", ".avi",
    ".bmp",
})


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return 0

    args = (payload.get("toolCall") or {}).get("args") or {}
    path = str(args.get("Path") or args.get("AbsolutePath") or "")
    ext = os.path.splitext(path)[1].lower()
    if ext in BLOCKED_EXTS:
        print(json.dumps({
            "decision": "deny",
            "reason": (
                f"Blocked read_file on `{ext}` media ({os.path.basename(path)}): "
                "inline audio/video/BMP blobs stay in transcript history and stall every later turn. "
                "Use ffprobe/ffmpeg via run_command (or convert .bmp to .jpg/.png first)."
            ),
        }))
        return 0

    print(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
