#!/usr/bin/env python3
"""Safely overlay the latest main-branch source on a cPanel installation.

Run with the application's virtualenv Python:
  python update_cpanel.py
The script preserves secrets, database data, backups, logs and Passenger runtime files.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

OWNER = "SH-Support"
REPOSITORY = "King-Of-Kings-KOK_GAME"
BRANCH = "main"
API_URL = f"https://api.github.com/repos/{OWNER}/{REPOSITORY}/commits/{BRANCH}"
ARCHIVE_URL = f"https://codeload.github.com/{OWNER}/{REPOSITORY}/zip/refs/heads/{BRANCH}"
ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / ".kok-source-version"
BACKUP_ROOT = ROOT / ".update-backups"
PRESERVE_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "tmp", "backups",
    ".update-backups", "storage", "uploads", "instance",
}
PRESERVE_FILES = {
    ".env", ".htaccess", "stderr.log", "error_log", "passenger_wsgi.py.local",
}
MAX_ARCHIVE_BYTES = 80 * 1024 * 1024


def request_bytes(url: str, accept: str = "*/*") -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "KingOfKings-cPanel-Updater/1.0",
            "Accept": accept,
        },
    )
    with urllib.request.urlopen(req, timeout=90) as response:
        data = response.read(MAX_ARCHIVE_BYTES + 1)
    if len(data) > MAX_ARCHIVE_BYTES:
        raise RuntimeError("GitHub source archive is larger than the safety limit.")
    return data


def is_preserved(relative: Path) -> bool:
    parts = relative.parts
    if not parts:
        return True
    if any(part in PRESERVE_DIRS for part in parts):
        return True
    if relative.name in PRESERVE_FILES:
        return True
    if relative.name.endswith((".log", ".pyc")):
        return True
    return False


def main() -> int:
    print("King of Kings — cPanel source updater")
    print(f"Installation: {ROOT}")
    print(f"Source: {OWNER}/{REPOSITORY}@{BRANCH}")

    metadata = json.loads(request_bytes(API_URL, "application/vnd.github+json"))
    latest_sha = str(metadata.get("sha", "")).strip()
    if len(latest_sha) != 40:
        raise RuntimeError("Could not verify the latest GitHub commit.")

    installed_sha = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else ""
    if installed_sha == latest_sha:
        print(f"Already up to date ({latest_sha[:12]}).")
        return 0

    print(f"Latest version: {latest_sha[:12]}")
    archive = request_bytes(ARCHIVE_URL)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = BACKUP_ROOT / stamp
    changed: list[Path] = []
    created: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="kok-update-") as temp_name:
        temp_dir = Path(temp_name)
        archive_path = temp_dir / "source.zip"
        archive_path.write_bytes(archive)
        extract_dir = temp_dir / "extract"
        extract_dir.mkdir()

        with zipfile.ZipFile(archive_path) as bundle:
            members = bundle.infolist()
            if not members:
                raise RuntimeError("GitHub returned an empty source archive.")
            for member in members:
                raw = PurePosixPath(member.filename)
                if raw.is_absolute() or ".." in raw.parts:
                    raise RuntimeError("Unsafe path detected in source archive.")
                if len(raw.parts) < 2:
                    continue
                relative = Path(*raw.parts[1:])
                if is_preserved(relative):
                    continue
                target = (extract_dir / relative).resolve()
                if extract_dir.resolve() not in target.parents and target != extract_dir.resolve():
                    raise RuntimeError("Archive path escaped extraction directory.")
                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with bundle.open(member) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output)

        staged_files = [p for p in extract_dir.rglob("*") if p.is_file()]
        if not staged_files:
            raise RuntimeError("No source files were found in the GitHub archive.")

        BACKUP_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
        backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)

        try:
            for source in staged_files:
                relative = source.relative_to(extract_dir)
                if is_preserved(relative):
                    continue
                destination = ROOT / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    saved = backup_dir / relative
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(destination, saved)
                    changed.append(relative)
                else:
                    created.append(relative)
                temporary_target = destination.with_name(destination.name + ".kok-new")
                shutil.copy2(source, temporary_target)
                os.replace(temporary_target, destination)

            requirements = ROOT / "requirements.txt"
            if requirements.exists():
                print("Installing/updating Python dependencies...")
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "-r", str(requirements)],
                    cwd=str(ROOT),
                    check=True,
                )

            VERSION_FILE.write_text(latest_sha + "\n", encoding="utf-8")
            restart_dir = ROOT / "tmp"
            restart_dir.mkdir(exist_ok=True)
            (restart_dir / "restart.txt").touch()
        except Exception:
            print("Update failed; restoring the previous source files...")
            for relative in reversed(created):
                target = ROOT / relative
                if target.exists():
                    target.unlink()
            for relative in reversed(changed):
                saved = backup_dir / relative
                target = ROOT / relative
                if saved.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(saved, target)
            raise

    print("Update completed.")
    print(f"Installed commit: {latest_sha}")
    print("Passenger restart requested (tmp/restart.txt).")
    print(f"Source backup: {backup_dir}")
    print("Database records and cPanel environment variables were not changed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"UPDATE FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
