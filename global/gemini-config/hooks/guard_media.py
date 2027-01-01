#!/usr/bin/env python3
"""Global PreToolUse hook enforcing multimodal media policy across Main and subagents."""

from __future__ import annotations

import json
import os
import sqlite3
import sys

AUDIO_VIDEO_EXTS = frozenset({
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".aiff", ".wma",
    ".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v", ".ogv", ".flv",
})

IMAGE_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".heif", ".avif", ".tif", ".tiff",
})


def _is_subagent(conversation_id: str) -> bool:
    if not conversation_id:
        return False
    base = os.path.expanduser("~/.gemini/antigravity-cli")

    summaries_db = os.path.join(base, "conversation_summaries.db")
    if os.path.exists(summaries_db):
        try:
            con = sqlite3.connect(f"file:{summaries_db}?mode=ro", uri=True, timeout=1.0)
            try:
                row = con.execute(
                    "SELECT non_top_level, parent_conversation_id, spawner_conversation_id "
                    "FROM conversation_summaries WHERE conversation_id = ?",
                    (conversation_id,),
                ).fetchone()
                if row and (row[0] or row[1] or row[2]):
                    return True
                prow = con.execute(
                    "SELECT 1 FROM conversation_parents WHERE conversation_id = ? LIMIT 1",
                    (conversation_id,),
                ).fetchone()
                if prow:
                    return True
            finally:
                con.close()
        except Exception:
            pass

    conv_db = os.path.join(base, "conversations", f"{conversation_id}.db")
    if os.path.exists(conv_db):
        try:
            con = sqlite3.connect(f"file:{conv_db}?mode=ro", uri=True, timeout=1.0)
            try:
                row = con.execute("SELECT data FROM trajectory_metadata_blob LIMIT 1").fetchone()
                if row and row[0] and b"subagent_reminder" in row[0]:
                    return True
            finally:
                con.close()
        except Exception:
            pass

    return False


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
    args = tc.get("args") or {}
    path = str(args.get("Path") or args.get("AbsolutePath") or "")
    name = os.path.basename(path) or path
    ext = os.path.splitext(path)[1].lower()

    if ext in AUDIO_VIDEO_EXTS or args.get("AudioOptions") or args.get("VideoOptions"):
        _emit(
            "deny",
            f"Hard user policy block on `{name}` (NOT a format limitation — do NOT route around this by "
            "extracting video frames/contact sheets into `.jpg`/`.png`, transcoding formats, or splitting clips "
            "to inspect them): agents are forbidden from listening to audio or viewing video frames. Only check "
            "stream metadata or loudness via `ffprobe`/`ffmpeg` when explicitly needed for encoding; otherwise "
            "stop and ask the user.",
        )
        return 0

    if ext == ".bmp":
        _emit(
            "deny",
            f"Hard user policy block on `{name}` (do NOT route around this in the main conversation): raw `.bmp` "
            "files stall every subsequent turn, and the main conversation is forbidden from reading images. If "
            "visual inspection is required, convert to `.png`/`.jpg` under `.notes/` and delegate to a `research` "
            "subagent (`Role: \"Photo Analyst\"`, `Model: \"Gemini Helium (Medium)\"`).",
        )
        return 0

    if ext in IMAGE_EXTS or args.get("ImageOptions"):
        cid = str(payload.get("conversationId") or "")
        if not _is_subagent(cid):
            _emit(
                "deny",
                f"Hard user policy block on `{name}` (do NOT route around this): the main conversation is "
                "forbidden from reading images directly because inline image tokens persist across every turn in "
                "main history. If visual verification is genuinely needed, place any temporary image under "
                "`.notes/` (never `.gemini/.../brain/`, which child sandboxes cannot read) and delegate to a "
                "`research` subagent (`Role: \"Photo Analyst\"`, `Model: \"Gemini Helium (Medium)\"`), or hand "
                "encoded candidates to the user via the sandbox.",
            )
            return 0

    _emit("allow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
