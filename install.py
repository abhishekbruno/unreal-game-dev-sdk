"""Install validated SDK skills into an explicitly selected workspace."""

import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path

from sdk import stage


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_path(root, child):
    if child.resolve() != child or not child.is_relative_to(root):
        raise ValueError(f"Linked workspace path is not supported: {child.name}")


def manage(workspace, command):
    root = workspace.resolve(strict=True)
    if not root.is_dir() or root == Path(root.anchor):
        raise ValueError("Select an existing workspace directory")
    base = root / ".agents" / "skills"
    check_path(root, base)
    with tempfile.TemporaryDirectory() as temp:
        staging = Path(temp)
        packages = stage(staging)
        sources = [source for package in packages for source in
                   (staging / package / "skills").glob("*/SKILL.md")]
        pending = []
        for source in sources:
            name = source.parent.name
            folder = base / name
            target = folder / "SKILL.md"
            marker = folder / ".unreal-sdk-sha256"
            for path in (folder, target, marker):
                check_path(root, path)
            if folder.exists():
                if not folder.is_dir() or set(folder.iterdir()) != {target, marker}:
                    raise ValueError(f"Existing skill is not managed by the SDK: {name}")
                if digest(target.read_bytes()) != marker.read_text(encoding="ascii").strip():
                    raise ValueError(f"Local skill was edited: {name}")
                if command == "install" and target.read_bytes() != source.read_bytes():
                    raise ValueError(f"Uninstall the previous release before installing: {name}")
            pending.append((folder, target, marker, source))
        for folder, target, marker, source in pending:
            if command == "install" and not folder.exists():
                folder.mkdir(parents=True)
                try:
                    shutil.copyfile(source, target)
                    marker.write_text(digest(source.read_bytes()) + "\n", encoding="ascii")
                except OSError:
                    target.unlink(missing_ok=True)
                    marker.unlink(missing_ok=True)
                    folder.rmdir()
                    raise
            elif command == "uninstall" and folder.exists():
                target.unlink()
                marker.unlink()
                folder.rmdir()
            print(folder.name, "installed" if folder.exists() else "absent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install", "uninstall", "status"])
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    try:
        manage(args.workspace, args.command)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
