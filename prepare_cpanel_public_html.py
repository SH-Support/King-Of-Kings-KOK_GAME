#!/usr/bin/env python3
"""Safely copy the extracted King of Kings source into cPanel's public_html.

Run this script from the extracted repository directory:
    python3 prepare_cpanel_public_html.py

The script merges the project into the parent public_html directory, backs up
conflicting files outside the web root, and preserves cPanel-managed runtime
files and credentials. It does not create Passenger's .htaccess; cPanel creates
that file when the Python application is configured with app root public_html.
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
TARGET = SOURCE.parent
IGNORED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules",
    "tmp", "backups", ".update-backups", "storage", "uploads", "instance",
}
PRESERVED_FILES = {
    ".env", ".htaccess", "stderr.log", "error_log", "passenger_wsgi.py.local",
}
MAX_BACKUP_ROOT = Path.home() / ".kok-public-html-backups"


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def backup_existing(path: Path, relative: Path, backup_root: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    saved = backup_root / relative
    saved.parent.mkdir(parents=True, exist_ok=True)
    if path.is_dir() and not path.is_symlink():
        if saved.exists():
            shutil.rmtree(saved)
        shutil.copytree(path, saved, symlinks=True)
    else:
        shutil.copy2(path, saved, follow_symlinks=False)


def main() -> int:
    required = [
        SOURCE / "passenger_wsgi.py",
        SOURCE / "cpanel_setup.py",
        SOURCE / "requirements.txt",
        SOURCE / "medieval_app" / "__init__.py",
    ]
    missing = [str(p.name if p.parent == SOURCE else p.relative_to(SOURCE)) for p in required if not p.is_file()]
    if missing:
        fail("This does not look like the extracted King of Kings project. Missing: " + ", ".join(missing))

    if TARGET.name.lower() != "public_html":
        fail(
            f"Expected the extracted project directly inside public_html; current parent is {TARGET}. "
            "Move/extract the project folder into public_html, then run this script again."
        )

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup_root = MAX_BACKUP_ROOT / stamp
    copied = 0
    preserved = 0
    backed_up = 0

    print("King of Kings — cPanel public_html deployment")
    print(f"Source: {SOURCE}")
    print(f"Target: {TARGET}")
    print("Existing cPanel settings, .htaccess and secrets will be preserved.")

    for source_dir, dirnames, filenames in __import__("os").walk(SOURCE):
        source_path = Path(source_dir)
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS and not (source_path / d).is_symlink())
        relative_dir = source_path.relative_to(SOURCE)
        destination_dir = TARGET / relative_dir
        destination_dir.mkdir(parents=True, exist_ok=True)

        for filename in sorted(filenames):
            src = source_path / filename
            if src.is_symlink() or filename.endswith((".pyc", ".log")):
                continue
            relative = src.relative_to(SOURCE)
            if filename in PRESERVED_FILES:
                preserved += 1
                continue

            dst = TARGET / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists() or dst.is_symlink():
                backup_existing(dst, relative, backup_root)
                backed_up += 1
                if dst.is_dir() and not dst.is_symlink():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()

            shutil.copy2(src, dst)
            copied += 1

    restart_dir = TARGET / "tmp"
    restart_dir.mkdir(parents=True, exist_ok=True)
    (restart_dir / "restart.txt").touch()

    print("")
    print(f"Files copied: {copied}")
    print(f"Existing protected files left untouched: {preserved}")
    print(f"Conflicting files backed up: {backed_up}")
    if backed_up:
        print(f"Backup location (outside public_html): {backup_root}")
    print("")
    print("Source files are now in public_html.")
    print("NEXT: In cPanel > Setup Python App, create/configure:")
    print("  Python version: 3.11")
    print("  Application root: public_html")
    print("  Application URL: your domain, path /")
    print("  Startup file: passenger_wsgi.py")
    print("  Entry point: application")
    print("cPanel will generate/manage the Passenger .htaccess file.")
    print("Then install requirements in that app's virtualenv, set its environment")
    print("variables, run cpanel_setup.py, and restart the Python application.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
