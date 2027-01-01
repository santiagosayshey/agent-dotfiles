#!/usr/bin/env python3
"""Check Profilarr policy without executing the proposed command or granting permissions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys


PROTECTED_BRANCHES = frozenset({"develop", "main"})

# Capture each literal -C path so commits are checked in the target checkout.
GIT_DIR_RE = re.compile(r"""-C\s*('([^']*)'|"([^"]*)"|(?:\\.|[^\s'"\\])+)\s+""")
GIT_PREFIX = rf"\bgit\s+(?P<dirs>(?:{GIT_DIR_RE.pattern})*)"

DESTRUCTIVE_GIT_RE = re.compile(
    GIT_PREFIX + r"(reset\s+--hard|clean\s+-[a-zA-Z]*f|branch\s+-D)\b"
)

FORCE_PUSH_PROTECTED_RE = re.compile(
    GIT_PREFIX + r"push\b.*(--force\b|--force-with-lease\b|-f\b).*\b(develop|main)\b"
)

GIT_COMMIT_RE = re.compile(GIT_PREFIX + r"commit\b")
GIT_PUSH_RE = re.compile(GIT_PREFIX + r"push\b")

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
    r"^\s*" + GIT_PREFIX + r"("
    r"status|diff|log|show|rev-parse|merge-base|fetch|"
    r"add|commit|switch|checkout\s+-b\s+\S+|checkout\s+(?!.*\s--\s)(?!--\s)[A-Za-z0-9._/-]+|"
    r"branch(?!\s+-D\b)"
    r")(\s|$)"
)


def _current_branch(cwd: str, dirs: str) -> str:
    try:
        for match in GIT_DIR_RE.finditer(dirs):
            directory = shlex.split(match[1])[0]
            cwd = str((Path(cwd) / directory).resolve(strict=True))
        res = subprocess.run(
            ["git", "-C", cwd, "branch", "--show-current"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
            check=False,
        )
        return res.stdout.strip()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return ""


def _request(payload: dict) -> tuple[str, str, bool]:
    if not isinstance(payload, dict):
        raise ValueError
    if "toolCall" in payload:
        if "command" in payload or "elevated" in payload:
            raise ValueError
        args = payload["toolCall"]["args"]
        cmd = args["CommandLine"]
        elevated = args.get("BypassSandbox", False)
        cwd = payload.get("cwd")
        if cwd is None:
            paths = payload.get("workspacePaths", [])
            if not isinstance(paths, list):
                raise ValueError
            cwd = paths[0] if paths else str(Path.cwd())
    else:
        cmd, cwd, elevated = payload["command"], payload["cwd"], payload["elevated"]

    if not isinstance(cmd, str) or not cmd.strip() or "\0" in cmd:
        raise ValueError
    if not isinstance(cwd, str) or not cwd.strip() or not Path(cwd).is_dir():
        raise ValueError
    if not isinstance(elevated, bool):
        raise ValueError
    return cmd, cwd, elevated


def _check(cmd: str, cwd: str, elevated: bool) -> tuple[str, str]:
    if elevated and re.search(r"(&&|;|\n)", cmd):
        return "deny", "Run elevated commands separately."

    if PNPM_RELEASE_LIVE_RE.search(cmd):
        return "deny", "Only the user may run a live release."

    if FORCE_PUSH_PROTECTED_RE.search(cmd):
        return "deny", "Blocked force push targeting protected branch (develop/main)."

    if DESTRUCTIVE_GIT_RE.search(cmd):
        return "force_ask", "Destructive git command requires explicit user confirmation."

    for commit in GIT_COMMIT_RE.finditer(cmd):
        branch = _current_branch(cwd, commit["dirs"])
        if not branch:
            return "ask", "Cannot determine the target branch for this commit."
        if branch in PROTECTED_BRANCHES:
            return "deny", f"Blocked commit on protected branch `{branch}`."

    if GIT_PUSH_RE.search(cmd):
        return "force_ask", "Pushing branches requires explicit user approval."

    if GH_MUTATION_RE.search(cmd) or GH_API_MUTATION_RE.search(cmd):
        return "force_ask", "Mutating GitHub state requires explicit user approval."

    if PNPM_DEP_MUTATION_RE.search(cmd):
        return "force_ask", "Dependency changes require explicit user approval."

    if elevated and not SAFE_LOCAL_GIT_RE.match(cmd):
        return "ask", "Defer elevated command approval to the host."
    return "allow", ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", metavar="COMMAND")
    parser.add_argument("--elevated", action="store_true")
    args = parser.parse_args()
    manual = args.check is not None or args.elevated
    try:
        if manual:
            payload = {"command": args.check, "cwd": str(Path.cwd()), "elevated": args.elevated}
        else:
            payload = json.load(sys.stdin)
        decision, reason = _check(*_request(payload))
    except (KeyError, TypeError, ValueError, OSError):
        decision, reason = "ask", "Missing or invalid command guard input."

    print(json.dumps({"decision": decision, "reason": reason}))
    if manual:
        return {"allow": 0, "ask": 1, "force_ask": 1, "deny": 2}[decision]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
