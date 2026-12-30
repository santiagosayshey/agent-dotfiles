#!/usr/bin/env python3
"""Deterministic profilarr.com session brief: git state, .notes/TODO.md, .notes/, and docs/ index."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys


def _run_git(root: Path, args: list[str], *, strip_leading: bool = True) -> str:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
            check=False,
        )
        return res.stdout.strip() if strip_leading else res.stdout.rstrip("\n")
    except Exception:
        return ""


def _git_section(root: Path) -> list[str]:
    branch = _run_git(root, ["branch", "--show-current"]) or "(detached)"
    status = _run_git(root, ["status", "--short"], strip_leading=False)
    dirty_lines = [ln for ln in status.splitlines() if ln.strip()]
    commits = _run_git(root, ["log", "-n", "5", "--oneline"])

    lines = [
        "### Git State",
        f"- Branch: `{branch}` | Dirty files: `{len(dirty_lines)}`",
    ]
    if dirty_lines:
        lines.append("- Status:")
        lines.extend(f"  - `{ln}`" for ln in dirty_lines[:15])
        if len(dirty_lines) > 15:
            lines.append(f"  - ... (+{len(dirty_lines) - 15} more)")
    if commits:
        lines.append("- Recent commits:")
        lines.extend(f"  - `{ln}`" for ln in commits.splitlines())
    return lines


def _todo_section(root: Path) -> list[str]:
    todo_path = root / ".notes" / "TODO.md"
    if not todo_path.is_file():
        return []
    try:
        content = todo_path.read_text(encoding="utf-8").strip()
    except Exception:
        return []
    if not content:
        return []
    lines = content.splitlines()
    if len(lines) > 60:
        lines = [*lines[:60], "... (truncated; read .notes/TODO.md for full file)"]
    return ["### Session Handoff (`.notes/TODO.md`)", *lines]


def _notes_section(root: Path) -> list[str]:
    notes_dir = root / ".notes"
    if not notes_dir.is_dir():
        return []
    entries: list[str] = []
    for child in sorted(notes_dir.iterdir(), key=lambda p: p.name.lower()):
        if child.name.startswith(".") or child.name in ("archive", "TODO.md"):
            continue
        if child.is_dir():
            files = sorted(f.name for f in child.iterdir() if f.is_file())
            suffix = f" ({', '.join(files)})" if files else " (empty)"
            entries.append(f"- `.notes/{child.name}/`{suffix}")
        elif child.is_file():
            entries.append(f"- `.notes/{child.name}`")
    if not entries:
        return []
    return ["### Local Ticket Notes (`.notes/`)", *entries[:10]]


def _docs_index_section(root: Path) -> list[str]:
    docs_dir = root / "docs"
    if not docs_dir.is_dir():
        return []

    arch_path = docs_dir / "ARCHITECTURE.md"
    section_entries: list[str] = []
    seen_paths: set[str] = set()

    if arch_path.is_file():
        try:
            in_sections = False
            for raw in arch_path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if line == "## Architecture Sections":
                    in_sections = True
                    continue
                if in_sections and line.startswith("## "):
                    break
                if not in_sections:
                    continue
                match = re.match(r"^-\s+\[([^\]]+)\]\(\./([^)]+)\)\s*(?::|-)\s*(.+)$", line)
                if match:
                    rel_doc = f"docs/{match.group(2)}"
                    desc = match.group(3).strip()
                    seen_paths.add(rel_doc)
                    section_entries.append(f"- `{rel_doc}`: {desc}")
        except Exception:
            pass

    top_entries: list[str] = [
        "- `docs/ARCHITECTURE.md`: Site purpose, tech stack, and subsystem index",
        "- `docs/CONTRIBUTING.md`: Branch, PR, scope, naming, and AI content rules",
        "- `docs/DEVELOPMENT.md`: Branching model, CI matrix, and GitHub Pages deployment",
    ]
    seen_paths.update(
        {
            "docs/ARCHITECTURE.md",
            "docs/CONTRIBUTING.md",
            "docs/DEVELOPMENT.md",
        }
    )

    extras: list[str] = []
    for md in sorted(docs_dir.rglob("*.md")):
        rel = md.relative_to(root).as_posix()
        if rel in seen_paths:
            continue
        title = ""
        try:
            for ln in md.read_text(encoding="utf-8").splitlines():
                s = ln.strip()
                if s.startswith("#"):
                    title = s.lstrip("#").strip()
                    break
        except Exception:
            pass
        extras.append(f"- `{rel}`: {title}" if title else f"- `{rel}`")

    return [
        "### Reference Docs Index (read via Investigator on demand; do not bulk-load in main)",
        *top_entries,
        *section_entries,
        *extras,
    ]


def build_brief(repo_root: Path) -> str:
    root = repo_root.resolve()
    blocks: list[list[str]] = [
        ["# profilarr.com Deterministic Session Brief"],
        _git_section(root),
        _todo_section(root),
        _notes_section(root),
        _docs_index_section(root),
    ]
    return "\n\n".join("\n".join(b) for b in blocks if b) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit deterministic profilarr.com session brief.")
    parser.add_argument("--root", default=".", help="Path to profilarr.com repository root.")
    args = parser.parse_args()
    sys.stdout.write(build_brief(Path(args.root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
