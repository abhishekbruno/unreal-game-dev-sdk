"""Install or refresh the AI Bridge extension in Blender's user extensions dir.

Usage:
    python scripts/install_extension.py            # copy into Blender 5.2
    python scripts/install_extension.py --zip      # also rebuild ai_bridge.zip
    python scripts/install_extension.py --blender-version 5.3

After copying you must reload the add-on in Blender: Edit > Preferences >
Add-ons, untick and re-tick "AI Bridge" (or restart Blender). Python modules are
only re-read on registration.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "blender_extension"
PACKAGE_ID = "ai_bridge"
SKIP_DIRS = {"__pycache__", ".git"}


def user_extensions_dir(version: str) -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        root = base / "Blender Foundation" / "Blender"
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support/Blender"
    else:
        root = Path.home() / ".config/blender"
    return root / version / "extensions" / "user_default"


def iter_source_files():
    for path in SOURCE.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(SOURCE).parts):
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_file():
            yield path


def copy_into(target: Path) -> int:
    if target.exists():
        for child in target.iterdir():
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.unlink()
    target.mkdir(parents=True, exist_ok=True)

    count = 0
    for path in iter_source_files():
        relative = path.relative_to(SOURCE)
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        count += 1
    return count


def build_zip(output: Path) -> int:
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        count = 0
        for path in iter_source_files():
            archive.write(path, Path(PACKAGE_ID) / path.relative_to(SOURCE))
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender-version", default="5.2")
    parser.add_argument("--zip", action="store_true",
                        help="also rebuild ai_bridge.zip in the repo root")
    parser.add_argument("--zip-only", action="store_true",
                        help="only rebuild the zip, do not copy")
    args = parser.parse_args()

    if not SOURCE.is_dir():
        print(f"Source not found: {SOURCE}", file=sys.stderr)
        return 1

    if args.zip or args.zip_only:
        archive = REPO / "ai_bridge.zip"
        count = build_zip(archive)
        print(f"Built {archive} ({count} files)")

    if args.zip_only:
        return 0

    target = user_extensions_dir(args.blender_version) / PACKAGE_ID
    if not target.parent.parent.exists():
        print(f"Blender {args.blender_version} config not found at "
              f"{target.parent.parent}. Pass --blender-version.", file=sys.stderr)
        return 1

    count = copy_into(target)
    print(f"Copied {count} files to {target}")
    print()
    print("Now reload the add-on in Blender:")
    print("  Edit > Preferences > Add-ons > untick and re-tick 'AI Bridge'")
    print("  (or restart Blender), then Start Bridge in the 3D view sidebar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
