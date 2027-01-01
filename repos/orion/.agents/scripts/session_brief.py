#!/usr/bin/env python3
"""Build compact offline startup brief for Orion sessions."""

from __future__ import annotations

from pathlib import Path
import subprocess


def _git(repo: Path, *args: str) -> str:
    try:
        r = subprocess.run(
            ["git", "-C", str(repo), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
            check=False,
        )
        return r.stdout.strip()
    except Exception:
        return ""


def build_brief(repo: Path) -> str:
    branch = _git(repo, "branch", "--show-current") or "HEAD"
    status = _git(repo, "status", "--short", "--branch")
    ahead = _git(repo, "log", "--oneline", "origin/main..HEAD")

    docs = sorted(
        p.relative_to(repo).as_posix()
        for p in (repo / "docs").rglob("*.md")
        if "docs/logs/" not in p.as_posix()
    ) if (repo / "docs").is_dir() else []

    apps = sorted(
        p.name for p in (repo / "apps").iterdir() if p.is_dir()
    ) if (repo / "apps").is_dir() else []

    lines = [
        "[ORION SESSION BRIEF]",
        f"Branch: {branch}",
        f"Git status:\n{status or '(clean)'}",
    ]
    if ahead:
        lines.append(f"Commits ahead of origin/main:\n{ahead}")
    else:
        lines.append("Commits ahead of origin/main: (none)")

    todo = repo / ".notes" / "TODO.md"
    if todo.is_file():
        txt = todo.read_text(encoding="utf-8", errors="replace").strip()
        if txt:
            lines.append(f"Active .notes/TODO.md:\n{txt[:1500]}")

    lines.append(f"Stacks ({len(apps)}): {', '.join(apps)}")
    lines.append(f"Docs index ({len(docs)}): {', '.join(docs)}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(build_brief(Path.cwd()))
