#!/usr/bin/env python3
"""Deterministic Profilarr session brief: git state, active release target, .notes/, and docs/ index."""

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


def _release_target_section(root: Path) -> list[str]:
    plan_path = root / ".release-plan.md"
    if not plan_path.is_file():
        return []
    try:
        text = plan_path.read_text(encoding="utf-8")
    except Exception:
        return []

    target = ""
    rel_type = ""
    status = ""
    included = 0
    in_first = False
    in_included = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            if in_first:
                break
            in_first = True
            target = line[3:].strip()
            continue
        if not in_first:
            continue
        if line.startswith("Type:"):
            rel_type = line.split(":", 1)[1].strip()
        elif line.startswith("Status:"):
            status = line.split(":", 1)[1].strip()
        elif line == "Included:":
            in_included = True
        elif in_included and raw.startswith("- "):
            included += 1
        elif in_included and line.startswith("---"):
            break

    if not target:
        return []
    meta = ", ".join(part for part in (rel_type, status, f"{included} PRs included") if part)
    return ["### Active Release Plan (`.release-plan.md`)", f"- Current target: `{target}` ({meta})"]


def _notes_section(root: Path) -> list[str]:
    notes_dir = root / ".notes"
    if not notes_dir.is_dir():
        return []
    entries: list[str] = []
    for child in sorted(notes_dir.iterdir(), key=lambda p: p.name.lower()):
        if child.name.startswith(".") or child.name == "archive":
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
                match = re.match(r"^-\s+\[([^\]]+)\]\(\./([^)]+)\):\s*(.+)$", line)
                if match:
                    rel_doc = f"docs/{match.group(2)}"
                    desc = match.group(3).strip()
                    seen_paths.add(rel_doc)
                    section_entries.append(f"- `{rel_doc}`: {desc}")
        except Exception:
            pass

    top_entries: list[str] = [
        "- `docs/ARCHITECTURE.md`: System overview, runtime/memory, glossary, subsystem index",
        "- `docs/CONTRIBUTING.md`: Branch, PR, scope, naming, AI contribution rules",
        "- `docs/DEVELOPMENT.md`: Release flow, develop/stable model, versioning, hotfixes",
        "- `docs/SECURITY.md`: Security policy and vulnerability reporting",
    ]
    seen_paths.update(
        {
            "docs/ARCHITECTURE.md",
            "docs/CONTRIBUTING.md",
            "docs/DEVELOPMENT.md",
            "docs/SECURITY.md",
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
        ["# Profilarr Deterministic Session Brief"],
        _git_section(root),
        _release_target_section(root),
        _notes_section(root),
        _docs_index_section(root),
    ]
    return "\n\n".join("\n".join(b) for b in blocks if b) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit deterministic Profilarr session brief.")
    parser.add_argument("--root", default=".", help="Path to Profilarr repository root.")
    args = parser.parse_args()
    sys.stdout.write(build_brief(Path(args.root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
