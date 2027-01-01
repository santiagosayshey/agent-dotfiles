#!/usr/bin/env python3
"""PreInvocation hook for Orion: 200k/300k context heads-ups and compaction re-hydration."""

from __future__ import annotations

import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

WARN_200K = 200_000
WARN_300K = 300_000


def _resolve_repo(payload: dict) -> Path:
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws:
        return Path(str(ws[0]))
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd:
        return Path(cwd)
    return Path.cwd()


def _inspect_transcript(transcript_path: Path) -> tuple[int, int]:
    checkpoints = 0
    latest_ctx = 0
    with transcript_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not ('"CHECKPOINT"' in line or '"PLANNER_RESPONSE"' in line):
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            rtype = rec.get("type")
            if rtype == "CHECKPOINT":
                checkpoints += 1
            elif rtype == "PLANNER_RESPONSE":
                tot = int(rec.get("input_tokens") or 0) + int(rec.get("cache_read_tokens") or 0)
                if tot > 0:
                    latest_ctx = tot
    return checkpoints, latest_ctx


def _emit(system_msg: str, user_md: str) -> None:
    print(
        json.dumps(
            {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": system_msg,
                            "metadata": {"user_markdown": user_md},
                        }
                    }
                ]
            }
        )
    )


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    if not isinstance(payload, dict) or payload.get("invocationNum", 0) != 0:
        print("{}")
        return

    transcript_raw = payload.get("transcriptPath")
    conv_id = payload.get("conversationId") or "unknown"
    artifact_dir = payload.get("artifactDirectoryPath")
    if not transcript_raw or not artifact_dir or not Path(transcript_raw).exists():
        print("{}")
        return

    try:
        checkpoints, ctx_tokens = _inspect_transcript(Path(transcript_raw))
    except Exception:
        print("{}")
        return

    state_path = Path(artifact_dir) / "scratch" / ".compaction_alert_state.json"
    state: dict[str, dict[str, int]] = {}
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}

    entry = state.get(conv_id) if isinstance(state.get(conv_id), dict) else {"checkpoints": 0, "warn_tier": 0}
    last_cp = int(entry.get("checkpoints", 0))
    warn_tier = int(entry.get("warn_tier", 0))

    def _save(cp: int, tier: int) -> None:
        state[conv_id] = {"checkpoints": cp, "warn_tier": tier}
        try:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps(state), encoding="utf-8")
        except Exception:
            pass

    if checkpoints > last_cp:
        _save(checkpoints, 0)
        brief = ""
        try:
            from session_brief import build_brief
            brief = "\n\n" + build_brief(_resolve_repo(payload))
        except Exception:
            brief = ""
        _emit(
            f"Context compaction occurred (checkpoint #{checkpoints}). Begin reply with [COMPACTED]. "
            "Finish the active step normally and suggest a fresh session at the next clean boundary." + brief,
            f"**[COMPACTED #{checkpoints}]** Re-injected Orion session brief.",
        )
        return

    if ctx_tokens >= WARN_300K and warn_tier < 2:
        _save(checkpoints, 2)
        k = ctx_tokens // 1000
        _emit(
            f"Context reached ~{k}k tokens (300k warning; no hard stop). Finish the active task normally "
            "and add ONE brief line at the end of THIS reply only suggesting a fresh session at the next clean boundary.",
            f"**[CONTEXT ~{k}k]** Crossed 300k. Consider a fresh session at the next clean boundary.",
        )
        return

    if ctx_tokens >= WARN_200K and warn_tier < 1:
        _save(checkpoints, 1)
        k = ctx_tokens // 1000
        _emit(
            f"Context reached ~{k}k tokens (200k heads-up; next at 300k). Keep working normally and add ONE "
            "brief line at the end of THIS reply only noting context crossed 200k.",
            f"**[CONTEXT ~{k}k]** Crossed 200k (next heads-up at 300k).",
        )
        return

    print("{}")


if __name__ == "__main__":
    main()
