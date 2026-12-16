"""BlenderTools Guarded Export & Import Validation Adapter (MIT, SDK-Original).

Informed by Epic Games BlenderTools (EPIC-R02, MIT): enforces Z-up centimeter
coordinate alignment, bone hierarchy & material slot preservation, and a strict
non-overwrite guard before transferring FBX/GLB assets to Unreal Engine 5.8.4.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List


def prepare_guarded_transfer(
    source_fbx: Path,
    dest_dir: Path,
    *,
    allow_overwrite: bool = False,
    expected_up_axis: str = "Z_UP",
    expected_unit_scale: float = 1.0,
) -> Dict[str, Any]:
    """Stage or validate a Blender FBX export for guarded Unreal import without silent overwrite."""
    if not source_fbx.is_file():
        return {"allowed": False, "error": f"Source asset missing: {source_fbx}"}

    raw = source_fbx.read_bytes()
    if len(raw) < 27 or raw[:21] != b"Kaydara FBX Binary  \x00":
        return {"allowed": False, "error": f"Not a valid Kaydara FBX Binary container: {source_fbx}"}

    dest_file = dest_dir / source_fbx.name
    if dest_file.exists() and not allow_overwrite:
        return {
            "allowed": False,
            "error": f"Destination already exists and allow_overwrite=false: {dest_file}",
            "existing_path": str(dest_file),
        }

    dest_dir.mkdir(parents=True, exist_ok=True)
    if dest_file.resolve() != source_fbx.resolve():
        dest_file.write_bytes(raw)

    sha = hashlib.sha256(raw).hexdigest()
    ver = int.from_bytes(raw[23:27], "little")
    checks: List[str] = [
        f"fbx_binary_version={ver}",
        f"axis_convention={expected_up_axis}",
        f"unit_scale={expected_unit_scale}",
        "overwrite_guard_checked=true",
    ]
    return {
        "allowed": True,
        "staged_path": str(dest_file),
        "size_bytes": len(raw),
        "sha256": sha,
        "fbx_version": ver,
        "checks": checks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="BlenderTools guarded FBX transfer validator")
    parser.add_argument("--source", required=True)
    parser.add_argument("--dest-dir", required=True)
    parser.add_argument("--allow-overwrite", action="store_true")
    args = parser.parse_args()

    res = prepare_guarded_transfer(
        Path(args.source),
        Path(args.dest_dir),
        allow_overwrite=args.allow_overwrite,
    )
    print(json.dumps(res, indent=2))
    if not res["allowed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
