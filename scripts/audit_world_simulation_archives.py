"""Verify and optionally extract the ten authorized simulation ZIPs into the local vault."""

import argparse
import hashlib
import json
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PureWindowsPath


EXPECTED = {
    "MassSample-main.zip": 242552,
    "Unreal-Flecs-main.zip": 30940243,
    "flecs-master.zip": 32059208,
    "entt-main.zip": 1114672,
    "SPUD-master.zip": 598242,
    "redb-master.zip": 631070,
    "rkyv-main.zip": 350332,
    "flatbuffers-master.zip": 3473221,
    "zstd-dev.zip": 3120520,
    "lz4-dev.zip": 738590,
}
MAX_ENTRIES = 50_000
MAX_EXPANDED = 512 * 1024 * 1024


def inspect_members(zipped):
    members = zipped.infolist()
    if len(members) > MAX_ENTRIES or sum(m.file_size for m in members) > MAX_EXPANDED:
        raise ValueError("ZIP exceeds expansion budget")
    seen = set()
    files = set()
    roots = set()
    for member in members:
        name = member.orig_filename
        parts = name.removesuffix("/").split("/")
        if any(
            p in {"", ".", ".."}
            or p.endswith((".", " "))
            or re.search(r'[\\:<>"|?*\x00-\x1f]', p)
            or PureWindowsPath(p).is_reserved()
            for p in parts
        ):
            raise ValueError(f"Unsafe archive member {name!r}")
        mode = stat.S_IFMT(member.external_attr >> 16)
        expected_mode = stat.S_IFDIR if member.is_dir() else stat.S_IFREG
        if mode not in {0, expected_mode, stat.S_IFLNK} or member.external_attr & 0x400:
            raise ValueError(f"Unsafe ZIP member type {name!r}")
        canonical = name.removesuffix("/").casefold()
        if canonical in seen:
            raise ValueError(f"Duplicate ZIP member {name!r}")
        seen.add(canonical)
        if not member.is_dir():
            files.add(canonical)
        roots.add(parts[0])
    for path in seen:
        parts = path.split("/")
        if any("/".join(parts[:i]) in files for i in range(1, len(parts))):
            raise ValueError(f"ZIP member descends from a file: {path!r}")
    if len(roots) != 1 or not any("/" in m.filename.rstrip("/") for m in members):
        raise ValueError("Expected a single archive root")
    if zipped.testzip() is not None:
        raise ValueError("ZIP CRC check failed")
    return roots.pop(), members


def audit(path, expected_size, destination):
    if path.stat().st_size != expected_size:
        raise ValueError(f"Wrong archive size for {path.name}")
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    with zipfile.ZipFile(path) as zipped:
        root, members = inspect_members(zipped)
        comment = zipped.comment.decode("ascii", errors="replace").strip()
        if destination is not None:
            destination.mkdir(parents=True, exist_ok=True)
            target = destination / path.stem
            if not target.exists():
                extract(zipped, members, destination, target)
        files = [member.filename for member in members if not member.is_dir()]
        return {
            "archive_name": path.name,
            "size_bytes": expected_size,
            "sha256": checksum,
            "commit_sha": comment if re.fullmatch("[0-9a-f]{40}", comment) else None,
            "archive_root": root,
            "entry_count": len(members),
            "has_uassets": any(name.lower().endswith(".uasset") for name in files),
            "root_metadata": [name for name in files if name.count("/") == 1],
            "omitted_symlinks": [m.filename for m in members if stat.S_ISLNK(m.external_attr >> 16)],
        }


def extract(zipped, members, destination, target):
    with tempfile.TemporaryDirectory(dir=destination) as staging:
        stage = Path(staging) / "source"
        for member in members:
            if stat.S_ISLNK(member.external_attr >> 16):
                continue
            entry = stage.joinpath(*member.filename.rstrip("/").split("/"))
            if member.is_dir():
                entry.mkdir(parents=True, exist_ok=True)
            else:
                entry.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(member) as source, entry.open("xb") as output:
                    shutil.copyfileobj(source, output)
        stage.rename(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    vault = root / ".local" / "resource-vault"
    if vault.resolve() != vault:
        raise ValueError("Resource vault must resolve inside the SDK workspace")
    source = vault / "archives" / "world-simulation"
    destination = vault / "extracted" / "world-simulation" if args.extract else None
    for folder in (source, destination):
        if folder is not None and folder.resolve() != folder:
            raise ValueError(f"Vault subdirectory is redirected: {folder}")
    rows = [
        audit(source / name, size, destination)
        for name, size in EXPECTED.items()
    ]
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
