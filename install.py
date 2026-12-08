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
                touched.append((folder.name, target, marker, marker.read_bytes()))
                atomic_write(target, value)
                atomic_write(marker, (digest(value) + "\n").encode("ascii"))
    except OSError:
        for name, target, marker, marker_before in reversed(touched):
            atomic_write(target, current[name])
            atomic_write(marker, marker_before)
        raise
    if command == "rollback":
        backup.unlink()


def toggle_release(root, base, names, command):
    inactive = root / ".agents" / ".unreal-sdk-disabled"
    check_path(root, inactive)
    source, target = (base, inactive) if command == "disable" else (inactive, base)
    moves = []
    for name in names:
        src, dst = source / name, target / name
        for folder in (src, dst):
            for path in (folder, folder / "SKILL.md", folder / ".unreal-sdk-sha256"):
                check_path(root, path)
        if src.exists() and dst.exists():
            raise ValueError(f"Active and disabled copies conflict: {name}")
        folder = src if src.exists() else dst
        if not folder.is_dir():
            raise ValueError(f"SDK skill is not installed: {name}")
        skill, marker = folder / "SKILL.md", folder / ".unreal-sdk-sha256"
        if set(folder.iterdir()) != {skill, marker} or digest(skill.read_bytes()) != marker.read_text(encoding="ascii").strip():
            raise ValueError(f"SDK skill was changed: {name}")
        if src.exists():
            moves.append((src, dst))
    if moves:
        target.mkdir(parents=True, exist_ok=True)
    finished = []
    try:
        for src, dst in moves:
            src.rename(dst)
            finished.append((src, dst))
    except OSError:
        for src, dst in reversed(finished):
            dst.rename(src)
        raise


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
        if command in {"enable", "disable"}:
            toggle_release(root, base, [source.parent.name for source in sources], command)
            return
        inactive = root / ".agents" / ".unreal-sdk-disabled"
        check_path(root, inactive)
        pending = []
        for source in sources:
            name = source.parent.name
            folder = base / name
            disabled = inactive / name
            check_path(root, disabled)
            state = "active"
            if disabled.exists():
                if folder.exists():
                    raise ValueError(f"Active and disabled copies conflict: {name}")
                if command not in {"status", "uninstall"}:
                    raise ValueError(f"Enable the installed SDK skill first: {name}")
                folder = disabled
                state = "disabled"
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
            if command == "status":
                print(name, state if folder.exists() else "absent")
            pending.append((folder, target, marker, source))
        if command == "status":
            return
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
    parser.add_argument("command", choices=["install", "uninstall", "status", "update", "rollback", "enable", "disable"])
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    try:
        manage(args.workspace, args.command)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
