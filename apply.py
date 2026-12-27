#!/usr/bin/env python3
"""Apply and verify coding-agent dotfile symlinks defined in manifest.json."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = REPO_ROOT / "manifest.json"


def _backup_path(dst: Path) -> Path:
    candidate = dst.with_name(f"{dst.name}.bak")
    idx = 1
    while candidate.exists() or candidate.is_symlink():
        candidate = dst.with_name(f"{dst.name}.bak.{idx}")
        idx += 1
    return candidate


def _replace_path(dst: Path, *, backup: bool, dry_run: bool) -> str:
    if dst.is_symlink():
        if not dry_run:
            dst.unlink()
        return "replaced stale symlink"
    if backup:
        bak = _backup_path(dst)
        if not dry_run:
            shutil.move(str(dst), str(bak))
        return f"backed up to {bak.name}"
    if not dry_run:
        shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
    return "removed existing path"


def run(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    targets: dict = data.get("targets") or {}
    wanted = set(args.target) if args.target else set(targets.keys())
    unknown = wanted - set(targets.keys())
    if unknown:
        raise SystemExit(f"Unknown target(s): {', '.join(sorted(unknown))}")

    errors = 0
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

            if not src.exists():
                print(f"[ERROR] {name}: missing source {src}")
                errors += 1
                continue

            if dst.is_symlink() and dst.resolve() == src:
                print(f"[OK]    {name}: {dst} -> {src}")
                continue

            if args.check:
                state = "missing" if not (dst.exists() or dst.is_symlink()) else "drifted"
                print(f"[DRIFT] {name}: {dst} ({state}, expected {src})")
                errors += 1
                continue

            note = ""
            if dst.exists() or dst.is_symlink():
                if not dst.is_symlink() and not args.force:
                    print(f"[BLOCK] {name}: {dst} exists (use --force to replace)")
                    errors += 1
                    continue
                note = f" ({_replace_path(dst, backup=not args.no_backup, dry_run=args.dry_run)})"

            if not args.dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.symlink_to(src)
            tag = "DRY-RUN" if args.dry_run else "LINK"
            print(f"[{tag}] {name}: {dst} -> {src}{note}")

    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply or verify coding-agent dotfile symlinks.")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to manifest.json")
    parser.add_argument("--target", action="append", help="Apply/check only named target(s)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without modifying disk")
    parser.add_argument("--check", action="store_true", help="Verify links match manifest")
    parser.add_argument("--force", action="store_true", help="Replace existing regular paths")
    parser.add_argument("--no-backup", action="store_true", help="With --force, delete instead of backing up")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
