#!/usr/bin/env python3
"""Antigravity PreToolUse hook enforcing Profilarr branch safety, approval gates, and frictionless sandboxed tools."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys


PROTECTED_BRANCHES = frozenset({"develop", "main"})

DESTRUCTIVE_GIT_RE = re.compile(
    r"\bgit\s+(reset\s+--hard|clean\s+-[a-zA-Z]*f|branch\s+-D)\b"
)

FORCE_PUSH_PROTECTED_RE = re.compile(
    r"\bgit\s+push\b.*(--force\b|--force-with-lease\b|-f\b).*\b(develop|main)\b"
)

GIT_COMMIT_RE = re.compile(r"\bgit\s+commit\b")
GIT_PUSH_RE = re.compile(r"\bgit\s+push\b")

PNPM_RELEASE_LIVE_RE = re.compile(r"\bpnpm\s+(run\s+)?release(\s|$)")

GH_MUTATION_RE = re.compile(
    r"\bgh\s+(pr\s+(create|merge|edit|close|reopen|comment|review|ready)\b|"
    r"issue\s+(create|close|reopen|edit|comment)\b|"
    r"release\s+(create|delete|edit)\b)"
)

GH_API_MUTATION_RE = re.compile(
    r"\bgh\s+api\b.*(-X\s*(POST|PUT|PATCH|DELETE)\b|--method\s*(POST|PUT|PATCH|DELETE)\b|\s-[fF]\s|--field\b|--raw-field\b)"
)

PNPM_DEP_MUTATION_RE = re.compile(
    r"\bpnpm\s+(add|remove|rm|up|update|upgrade)\b"
)

SAFE_LOCAL_GIT_RE = re.compile(
    r"^\s*git\s+(-C\s+\S+\s+)?("
    r"status|diff|log|show|rev-parse|merge-base|fetch|"
    r"add|switch|checkout\s+-b\s+\S+|checkout\s+(?!.*\s--\s)(?!--\s)[A-Za-z0-9._/-]+|"
    r"branch(?!\s+-D\b)"
    r")(\s|$)"
)


def _emit(decision: str, reason: str) -> None:
    print(json.dumps({"decision": decision, "reason": reason}))


def _current_branch(cwd: str) -> str:
    try:
        res = subprocess.run(
            ["git", "-C", cwd, "branch", "--show-current"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
            check=False,
        )
        return res.stdout.strip()
    except Exception:
        return ""


def _resolve_cwd(payload: dict) -> str:
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd and Path(cwd).exists():
        return cwd
    ws = payload.get("workspacePaths")
    if isinstance(ws, list) and ws and Path(str(ws[0])).exists():
        return str(ws[0])
    return str(Path.cwd())


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        _emit("ask", "Failed to parse hook input.")
        return 0

    tc = payload.get("toolCall") or {}
    args = tc.get("args") or {}
    cmd = str(args.get("CommandLine") or "")
    bypass = bool(args.get("BypassSandbox", False))
    cwd = _resolve_cwd(payload)

    # 1. Never chain commands when BypassSandbox=True (breaks Always Allow prefix matching).
    if bypass and re.search(r"(&&|;\s|\n)", cmd):
        _emit(
            "deny",
            "Do not chain commands with &&, ;, or newlines when BypassSandbox=True "
            "(breaks Always Allow prefix matching). Run one clean command per tool call.",
        )
        return 0

    # 2. Never run live `pnpm release` (the user runs it themselves per release-cut).
    if PNPM_RELEASE_LIVE_RE.search(cmd) and "release:dry" not in cmd:
        _emit(
            "deny",
            "Do not run `pnpm release`; the user runs release tagging themselves after reviewing `pnpm release:dry`.",
        )
        return 0

    # 3. Never force-push develop/main or run destructive git resets/cleans.
    if FORCE_PUSH_PROTECTED_RE.search(cmd):
        _emit("deny", "Blocked force push targeting protected branch (develop/main).")
        return 0

    if DESTRUCTIVE_GIT_RE.search(cmd):
        _emit(
            "force_ask",
            "Destructive git command requires explicit user confirmation.",
        )
        return 0

    # 4. Never commit directly on develop or main; otherwise require explicit user approval.
    if GIT_COMMIT_RE.search(cmd):
        branch = _current_branch(cwd)
        if branch in PROTECTED_BRANCHES:
            _emit(
                "deny",
                f"Blocked commit on protected branch `{branch}`. Create a feature/fix/chore branch off `develop` first.",
            )
            return 0
        _emit(
            "force_ask",
            "Commits only happen when you explicitly ask to commit.",
        )
        return 0

    # 5. Always require explicit user approval before pushing or mutating GitHub state.
    if GIT_PUSH_RE.search(cmd):
        _emit(
            "force_ask",
            "Pushing branches requires explicit user approval (Implementer must never push silently).",
        )
        return 0

    if GH_MUTATION_RE.search(cmd) or GH_API_MUTATION_RE.search(cmd):
        _emit(
            "force_ask",
            "Mutating GitHub state (PR/issue/release/API write) requires explicit user approval.",
        )
        return 0

    # 6. Dependency changes always require approval.
    if PNPM_DEP_MUTATION_RE.search(cmd):
        _emit(
            "force_ask",
            "Adding, upgrading, or removing dependencies requires explicit user approval per AGENTS.md.",
        )
        return 0

    # 7. Clean sandboxed commands and safe local git commands (already branch-guarded above) auto-allow;
    # other unsandboxed commands defer to Always Allow.
    if bypass:
        if SAFE_LOCAL_GIT_RE.match(cmd):
            _emit("allow", "")
        else:
            _emit("ask", "")
    else:
        _emit("allow", "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
