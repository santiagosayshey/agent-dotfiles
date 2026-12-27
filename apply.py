#!/usr/bin/env python3
"""Sync and verify coding-agent dotfiles defined in manifest.json."""

from __future__ import annotations

import argparse
import filecmp
import json
import os
from pathlib import Path
import shutil

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = REPO_ROOT / "manifest.json"
IGNORE_NAMES = frozenset({"__pycache__", ".DS_Store"})


def _iter_files(base: Path) -> dict[str, Path]:
    if base.is_file():
        return {"": base}
    out: dict[str, Path] = {}
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in IGNORE_NAMES]
        for fname in files:
            if fname in IGNORE_NAMES or fname.endswith((".pyc", ".pyo")):
                continue
            full = Path(root) / fname
            out[full.relative_to(base).as_posix()] = full
    return out


def _diff_paths(src: Path, dst: Path) -> list[str]:
    if dst.is_symlink():
        return ["target is a symlink (expected real file/dir)"]
    if not dst.exists():
        return ["missing"]
    if src.is_file() != dst.is_file():
        return ["type mismatch (file vs directory)"]
    if src.is_file():
        return [] if filecmp.cmp(src, dst, shallow=False) else ["modified"]

    src_files = _iter_files(src)
    dst_files = _iter_files(dst)
    diffs: list[str] = []
    for rel, sp in sorted(src_files.items()):
        dp = dst_files.get(rel)
        if dp is None:
            diffs.append(f"missing {rel}")
        elif not filecmp.cmp(sp, dp, shallow=False):
            diffs.append(f"modified {rel}")
    for rel in sorted(set(dst_files) - set(src_files)):
        diffs.append(f"extra {rel}")
    return diffs


def _sync_pair(src: Path, dst: Path, *, dry_run: bool) -> None:
    if dry_run:
        return
    if dst.is_symlink():
        dst.unlink()
    if src.is_file():
        if dst.is_dir():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return

    if dst.is_file():
        dst.unlink()
    src_files = _iter_files(src)
    dst_files = _iter_files(dst) if dst.is_dir() else {}
    for rel, sp in src_files.items():
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or not filecmp.cmp(sp, target, shallow=False):
            shutil.copy2(sp, target)
    for rel in set(dst_files) - set(src_files):
        extra = dst / rel
        if extra.is_file() or extra.is_symlink():
            extra.unlink()
    # Prune empty directories left behind after removing extra files.
    if dst.is_dir():
        for root, dirs, files in os.walk(dst, topdown=False):
            p = Path(root)
            if p != dst and p.name not in IGNORE_NAMES and not any(p.iterdir()):
                p.rmdir()


def run(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    targets: dict = data.get("targets") or {}
    wanted = set(args.target) if args.target else set(targets.keys())
    unknown = wanted - set(targets.keys())
    if unknown:
        raise SystemExit(f"Unknown target(s): {', '.join(sorted(unknown))}")

    errors = 0
    seen_pull_src: set[Path] = set()

    for name, cfg in targets.items():
        if name not in wanted:
            continue
        root = Path(os.path.expanduser(cfg.get("root", "~"))).resolve()
        if not root.exists():
            print(f"[SKIP]  {name}: target root missing ({root})")
            continue

        for item in cfg.get("links") or []:
            src = (REPO_ROOT / item["src"]).resolve()
            dst_raw = Path(os.path.expanduser(item["dst"]))
            dst = dst_raw if dst_raw.is_absolute() else (root / dst_raw)

            if args.pull:
                if src in seen_pull_src:
                    print(f"[SKIP]  {name}: alias {dst.name} (already pulled primary for {item['src']})")
                    continue
                seen_pull_src.add(src)
                if not dst.exists() or dst.is_symlink():
                    print(f"[ERROR] {name}: cannot pull from {dst}")
                    errors += 1
                    continue
                diffs = _diff_paths(dst, src)
                if not diffs:
                    print(f"[OK]    {name}: {item['src']} matches {dst}")
                    continue
                _sync_pair(dst, src, dry_run=args.dry_run)
                tag = "DRY-RUN" if args.dry_run else "PULL"
                print(f"[{tag}] {name}: {dst} -> {src} ({', '.join(diffs[:4])})")
                continue

            if not src.exists():
                print(f"[ERROR] {name}: missing source {src}")
                errors += 1
                continue

            diffs = _diff_paths(src, dst)
            if not diffs:
                print(f"[OK]    {name}: {dst}")
                continue

            if args.check:
                print(f"[DRIFT] {name}: {dst} ({', '.join(diffs[:5])})")
                errors += 1
                continue

            _sync_pair(src, dst, dry_run=args.dry_run)
            tag = "DRY-RUN" if args.dry_run else "SYNC"
            print(f"[{tag}] {name}: {src} -> {dst} ({', '.join(diffs[:4])})")

    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync or verify coding-agent dotfiles.")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to manifest.json")
    parser.add_argument("--target", action="append", help="Apply/check only named target(s)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without modifying disk")
    parser.add_argument("--check", action="store_true", help="Verify targets match manifest")
    parser.add_argument("--pull", action="store_true", help="Sync edits from targets back into this repo")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
