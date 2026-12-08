"""Install validated SDK skills into an explicitly selected workspace."""

import argparse
import base64
import json
import os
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


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
        except OSError:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def change_release(root, pending, command):
    backup = root / ".agents" / ".unreal-sdk-rollback.json"
    check_path(root, backup)
    if any(not target.is_file() for _, target, _, _ in pending):
        raise ValueError("All SDK skills must be installed before changing releases")
    current = {folder.name: target.read_bytes() for folder, target, _, _ in pending}
    if command == "update":
        desired = {folder.name: source.read_bytes() for folder, _, _, source in pending}
        if current == desired:
            return
        snapshot = {
            "schema": 1,
            "skills": {
                name: {"previous": base64.b64encode(data).decode("ascii"),
                       "current_sha256": digest(desired[name])}
                for name, data in current.items()
            },
        }
        atomic_write(backup, (json.dumps(snapshot, indent=2) + "\n").encode("utf-8"))
    else:
        if not backup.is_file():
            raise ValueError("No installed SDK rollback snapshot")
        snapshot = json.loads(backup.read_text(encoding="utf-8"))
        if snapshot.get("schema") != 1 or set(snapshot.get("skills", {})) != set(current):
            raise ValueError("Rollback snapshot does not match the installed skills")
        desired = {}
        for name, record in snapshot["skills"].items():
            previous = base64.b64decode(record["previous"], validate=True)
            if digest(current[name]) not in {record["current_sha256"], digest(previous)}:
                raise ValueError(f"Installed skill differs from the rollback snapshot: {name}")
            desired[name] = previous

    touched = []
    try:
        for folder, target, marker, _ in pending:
            value = desired[folder.name]
            if current[folder.name] != value:
                touched.append((folder.name, target, marker))
                atomic_write(target, value)
                atomic_write(marker, (digest(value) + "\n").encode("ascii"))
    except OSError:
        for name, target, marker in reversed(touched):
            atomic_write(target, current[name])
            atomic_write(marker, (digest(current[name]) + "\n").encode("ascii"))
        raise
    if command == "rollback":
        backup.unlink()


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
        if command in {"update", "rollback"}:
            change_release(root, pending, command)
            return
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
    parser.add_argument("command", choices=["install", "uninstall", "status", "update", "rollback"])
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    try:
        manage(args.workspace, args.command)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
