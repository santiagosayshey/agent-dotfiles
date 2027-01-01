#!/usr/bin/env python3
"""Context warnings and session rehydration. Defaults to legacy PreInvocation JSON.

With --portable, read one JSON object on stdin. Require nonblank session_id and
state_dir strings. Use cwd for the repository root (default process directory).
Optional nonnegative integer metrics are context_tokens, cumulative checkpoints,
turn (1-based), and turn_delta (token growth). A spike check also needs an
explicit boolean delegated for that turn. Missing or invalid metrics skip the
corresponding checks. Store per-session state in state_dir/.compaction_alert_state.json.
Write {"messages": [...]} with system instructions, empty if silent or input is invalid.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# One-shot context warnings only (no hard stop).
WARN_200K = 200_000
WARN_300K = 300_000

# Flag single-turn context growth >= 35k tokens when main did not delegate.
SPIKE_TOKEN_LIMIT = 35_000


def _resolve_repo_root(payload: dict) -> Path:
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws:
        return Path(str(ws[0]))
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd:
        return Path(cwd)
    return Path.cwd()


def _inspect_transcript(transcript_path: Path) -> tuple[int, int, int, int, bool]:
    """Return (checkpoints, latest_ctx_tokens, last_turn_id, last_turn_delta, last_turn_delegated)."""
    checkpoints = 0
    latest_ctx_tokens = 0
    turn_id = 0
    cur_first: int | None = None
    cur_last: int | None = None
    cur_delegated = False

    last_completed_turn = 0
    last_completed_delta = 0
    last_completed_delegated = False

    def _close_turn() -> None:
        nonlocal last_completed_turn, last_completed_delta, last_completed_delegated
        if cur_first is not None and cur_last is not None:
            last_completed_turn = turn_id
            last_completed_delta = max(0, cur_last - cur_first)
            last_completed_delegated = cur_delegated

    with transcript_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not ('"CHECKPOINT"' in line or '"PLANNER_RESPONSE"' in line or '"USER_INPUT"' in line):
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            rtype = rec.get("type")
            if rtype == "CHECKPOINT":
                checkpoints += 1
            elif rtype == "USER_INPUT":
                _close_turn()
                turn_id += 1
                cur_first = None
                cur_last = None
                cur_delegated = False
            elif rtype == "PLANNER_RESPONSE":
                inp = int(rec.get("input_tokens") or 0)
                cached = int(rec.get("cache_read_tokens") or 0)
                tot = inp + cached
                if tot > 0:
                    latest_ctx_tokens = tot
                    if cur_first is None:
                        cur_first = tot
                    cur_last = tot
                for tc in rec.get("tool_calls") or ():
                    if isinstance(tc, dict) and tc.get("name") == "invoke_subagent":
                        cur_delegated = True

    _close_turn()
    return checkpoints, latest_ctx_tokens, last_completed_turn, last_completed_delta, last_completed_delegated


def _emit_steps(steps: list[tuple[str, str]]) -> None:
    if not steps:
        print("{}")
        return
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
                    for system_msg, user_md in steps
                ]
            }
        )
    )


def _alerts(
    root: Path,
    state_path: Path,
    conv_id: str,
    checkpoints: int | None,
    ctx_tokens: int | None,
    last_turn: int | None,
    last_delta: int | None,
    last_delegated: bool | None,
) -> list[tuple[str, str]]:
    state: dict[str, dict[str, int]] = {}
    if state_path.exists():
        try:
            raw_state = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(raw_state, dict):
                for k, v in raw_state.items():
                    if isinstance(v, dict):
                        state[k] = {
                            "checkpoints": int(v.get("checkpoints", 0)),
                            "warn_tier": int(v.get("warn_tier", 0)),
                            "last_spike_turn": int(v.get("last_spike_turn", 0)),
                        }
        except Exception:
            state = {}

    entry = state.get(conv_id, {"checkpoints": 0, "warn_tier": 0, "last_spike_turn": 0})
    last_checkpoints = entry["checkpoints"]
    warn_tier = entry["warn_tier"]
    last_spike_turn = entry["last_spike_turn"]

    if checkpoints is None:
        checkpoints = last_checkpoints

    def _save_state(tier: int) -> None:
        state[conv_id] = {
            "checkpoints": checkpoints,
            "warn_tier": tier,
            "last_spike_turn": last_turn or last_spike_turn,
        }
        try:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps(state), encoding="utf-8")
        except Exception:
            pass

    # 1. Post-compaction re-hydration.
    if checkpoints > last_checkpoints:
        _save_state(0)
        brief = ""
        try:
            from session_brief import build_brief

            brief = "\n\n" + build_brief(root)
        except Exception:
            brief = ""

        policy_note = (
            f"Context compaction occurred (checkpoint #{checkpoints}). "
            "Begin your reply with [COMPACTED]. Authoritative git state, active .notes/ paths, "
            "and docs index are re-injected below. Finish the current step and consider starting a "
            "fresh session at the next clean boundary."
        )
        user_md = (
            f"**[COMPACTED #{checkpoints}]** Re-injected Profilarr session brief. "
            "Consider starting a fresh session at the next clean boundary."
        )
        return [(policy_note + brief, user_md)]

    steps: list[tuple[str, str]] = []

    # 2. 300k warning (one-shot, no hard stop).
    if ctx_tokens is not None and ctx_tokens >= WARN_300K and warn_tier < 2:
        _save_state(2)
        k_tok = ctx_tokens // 1000
        steps.append(
            (
                f"Context has reached ~{k_tok}k tokens (300k warning; no hard stop). "
                "Add ONE brief line at the end of THIS reply only noting that context crossed 300k "
                "and suggesting a fresh session at the next clean boundary. Do not repeat on later turns.",
                f"**[CONTEXT ~{k_tok}k]** Crossed 300k. Consider starting a fresh session at the next clean boundary.",
            )
        )

    # 3. 200k warning (one-shot, no hard stop).
    elif ctx_tokens is not None and ctx_tokens >= WARN_200K and warn_tier < 1:
        _save_state(1)
        k_tok = ctx_tokens // 1000
        steps.append(
            (
                f"Context has reached ~{k_tok}k tokens (200k heads-up; next warning at 300k, no hard stop). "
                "Keep working normally and add ONE brief line at the end of THIS reply only noting that "
                "context crossed 200k. Do not repeat on later turns.",
                f"**[CONTEXT ~{k_tok}k]** Crossed 200k (next heads-up at 300k).",
            )
        )

    # 4. Single-turn un-delegated context-spike check (strict Orchestrator-only enforcement).
    elif (
        last_turn is not None and last_turn > last_spike_turn
        and last_delegated is False
        and last_delta is not None and last_delta >= SPIKE_TOKEN_LIMIT
    ):
        _save_state(warn_tier)
        k_delta = last_delta // 1000
        steps.append(
            (
                f"DELEGATION CHECK: The previous main-session turn added ~{k_delta}k tokens without delegating. "
                "Keep main strictly Orchestrator-only per AGENTS.md and `profilarr-workflow`: "
                "delegate doc/code investigations, implementations, and code reviews to subagents.",
                f"**[CONTEXT SPIKE +{k_delta}k]** Main grew by ~{k_delta}k without delegating; "
                "route heavy reads/edits/reviews through `profilarr-workflow` subagents.",
            )
        )

    return steps


def _portable(payload: dict) -> list[tuple[str, str]]:
    session_id = payload.get("session_id")
    state_dir = payload.get("state_dir")
    if not all(isinstance(v, str) and v.strip() for v in (session_id, state_dir)):
        return []

    def metric(key: str) -> int | None:
        value = payload.get(key)
        return value if type(value) is int and value >= 0 else None

    return _alerts(
        _resolve_repo_root(payload),
        Path(state_dir) / ".compaction_alert_state.json",
        session_id,
        metric("checkpoints"),
        metric("context_tokens"),
        metric("turn"),
        metric("turn_delta"),
        payload.get("delegated"),
    )


def _legacy(payload: dict) -> list[tuple[str, str]]:
    transcript = payload.get("transcriptPath")
    artifact_dir = payload.get("artifactDirectoryPath")
    if payload.get("invocationNum", 0) != 0 or not transcript or not artifact_dir:
        return []

    try:
        metrics = _inspect_transcript(Path(transcript))
    except Exception:
        return []

    return _alerts(
        _resolve_repo_root(payload),
        Path(artifact_dir) / "scratch" / ".compaction_alert_state.json",
        payload.get("conversationId") or "unknown",
        *metrics,
    )


def main() -> None:
    portable = "--portable" in sys.argv[1:]
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = None

    steps = []
    if isinstance(payload, dict):
        steps = _portable(payload) if portable else _legacy(payload)
    if portable:
        print(json.dumps({"messages": [message for message, _ in steps]}))
    else:
        _emit_steps(steps)


if __name__ == "__main__":
    main()
