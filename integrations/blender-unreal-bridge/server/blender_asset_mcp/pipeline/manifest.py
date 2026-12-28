"""Machine-readable manifest for one asset.

The manifest is the single source of truth that travels through the pipeline
and is updated at every stage. Schema version 1::

    {
      "schema_version": 1,
      "asset_name": "wooden_crate_01",
      "asset_type": "prop",
      "category": "Props",
      "source_application": "blender",
      "export_format": "fbx",
      "quality_profile": "standard",
      "created_at": "...", "updated_at": "...",
      "source": {
        "application": "blender",
        "blender_version": "5.2.2" | null,
        "objects": ["SM_wooden_crate_01"],
        "analysis": {...} | null,
        "blender_validation": {...} | null
      },
      "files": {
        "mesh": "Meshes/wooden_crate_01.fbx" | null,
        "textures": [
          {"name": "T_wooden_crate_01_BaseColor", "source_name": "wood_base",
           "role": "basecolor", "path": "Textures/T_wooden_crate_01_BaseColor.png",
           "format": "png", "width": 2048, "height": 2048, "bytes": 1234,
           "sha256": "..."}
        ],
        "materials": [
          {"name": "M_wood", "path": "Materials/M_wood.json"}
        ]
      },
      "validation": {
        "geometry": {"status": "...", "rules": [...]},
        "uv": {...}, "materials": {...}, "textures": {...},
        "naming": {...} | absent, "export": {...},
        "overall": "passed|warning|failed|blocked|skipped"
      },
      "unreal": {
        "import_status": "not_requested|planned|import_requested|blocked_by_gateway|
                          not_configured|verified|failed|blocked|skipped_unchanged",
        "destination": "/Game/GeneratedAssets/Props/wooden_crate_01",
        "mesh_object_path": "/Game/.../Meshes/SM_wooden_crate_01",
        "import_request": "Manifests/wooden_crate_01.unreal_import.json" | null,
        "import_script": "Manifests/wooden_crate_01.unreal_import.py" | null,
        "fingerprint": null | "<sha256>",
        "imported_fingerprint": null | "<sha256>",
        "nanite": {"requested": false, "enabled": false, "reason": "..."},
        "last_attempt_at": null | "...",
        "result": null | {...},
        "issues": [...]
      },
      "fingerprint": null | "<sha256 of mesh+textures+materials>",
      "history": [{"at": "...", "event": "...", ...}]
    }
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Iterable

from .rules import RuleResult, group_by_stage, overall_status, aggregate_status

SCHEMA_VERSION = 1
DEFAULT_VALIDATION_STAGES = ("geometry", "uv", "materials", "textures")
MANIFEST_SUFFIX = ".manifest.json"


class ManifestError(ValueError):
    """Malformed or missing manifest."""


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute_fingerprint(asset_root: Path, relative_paths: Iterable[str]) -> str:
    """Deterministic digest of the delivered files.

    Inputs are sorted relative POSIX paths; each contributes its path and the
    SHA-256 of its bytes. Missing files contribute a ``missing`` marker so a
    fingerprint never silently ignores a missing deliverable.
    """
    digest = hashlib.sha256()
    root = Path(asset_root).resolve()
    for rel in sorted(set(relative_paths)):
        normalized = rel.replace("\\", "/")
        digest.update(normalized.encode("utf-8"))
        digest.update(b"\0")
        candidate = (root / normalized).resolve()
        if root not in candidate.parents or not candidate.is_file():
            digest.update(b"missing\0")
            continue
        digest.update(sha256_file(candidate).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


def atomic_write_text(path: Path, text: str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return path


def atomic_write_json(path: Path, payload) -> Path:
    return atomic_write_text(
        path, json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n")


def read_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ManifestError(f"Could not read {path}: {exc}") from exc
    except ValueError as exc:
        raise ManifestError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"{path} must contain a JSON object.")
    return data


def new_manifest(
    asset_name: str,
    asset_type: str,
    category: str,
    *,
    quality_profile: str,
    export_format: str,
    source_application: str = "blender",
) -> dict:
    now = utc_now()
    validation = {
        stage: {"status": "skipped", "rules": []}
        for stage in ("geometry", "uv", "materials", "textures", "naming", "export")
    }
    validation["overall"] = "skipped"
    return {
        "schema_version": SCHEMA_VERSION,
        "asset_name": asset_name,
        "asset_type": asset_type,
        "category": category,
        "source_application": source_application,
        "export_format": export_format,
        "quality_profile": quality_profile,
        "created_at": now,
        "updated_at": now,
        "source": {
            "application": source_application,
            "blender_version": None,
            "objects": [],
            "analysis": None,
            "blender_validation": None,
        },
        "files": {"mesh": None, "textures": [], "materials": []},
        "validation": validation,
        "unreal": {
            "import_status": "not_requested",
            "destination": None,
            "mesh_object_path": None,
            "import_request": None,
            "import_script": None,
            "fingerprint": None,
            "imported_fingerprint": None,
            "nanite": {"requested": False, "enabled": False, "reason": "not evaluated"},
            "last_attempt_at": None,
            "result": None,
            "issues": [],
        },
        "fingerprint": None,
        "history": [],
    }


def validate_manifest(manifest: dict) -> list[str]:
    """Return structural problems; an empty list means the manifest is usable."""
    problems: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest is not a JSON object"]
    for key in ("asset_name", "asset_type", "category", "source_application",
                "export_format", "files", "validation", "unreal"):
        if key not in manifest:
            problems.append(f"missing required key: {key}")
    if not isinstance(manifest.get("files"), dict):
        problems.append("files must be an object")
    else:
        for key in ("mesh", "textures", "materials"):
            if key not in manifest["files"]:
                problems.append(f"files.{key} missing")
    if not isinstance(manifest.get("validation"), dict):
        problems.append("validation must be an object")
    else:
        for key in ("geometry", "uv", "materials", "textures"):
            if key not in manifest["validation"]:
                problems.append(f"validation.{key} missing")
    if not isinstance(manifest.get("unreal"), dict):
        problems.append("unreal must be an object")
    else:
        for key in ("import_status", "destination"):
            if key not in manifest["unreal"]:
                problems.append(f"unreal.{key} missing")
    return problems


def load_manifest(path: Path) -> dict:
    data = read_json(path)
    problems = validate_manifest(data)
    if problems:
        raise ManifestError(
            f"Manifest {path} is incomplete: {'; '.join(problems)}")
    return data


def save_manifest(path: Path, manifest: dict) -> dict:
    manifest["updated_at"] = utc_now()
    atomic_write_json(path, manifest)
    return manifest


def add_history(manifest: dict, event: str, **fields) -> dict:
    entry = {"at": utc_now(), "event": event}
    entry.update(fields)
    manifest.setdefault("history", []).append(entry)
    return entry


def apply_rule_results(manifest: dict, results: Iterable[RuleResult]) -> dict:
    """Write rule results into ``manifest['validation']`` and recompute overall.

    Always keeps ``geometry``, ``uv``, ``materials``, ``textures`` and ``export``
    present. Extra stages (``naming``, ``asset``) are added when they produce
    results. ``overall`` is computed across every stage stored.
    """
    results = list(results)
    grouped = group_by_stage(results)
    validation = manifest.setdefault("validation", {})
    every_stage = [
        "geometry", "uv", "materials", "textures", "naming", "export", "asset",
    ]
    seen = set(every_stage)
    for stage in grouped:
        if stage not in seen:
            every_stage.append(stage)
            seen.add(stage)
    for stage in every_stage:
        rules = grouped.get(stage)
        if rules:
            validation[stage] = {
                "status": aggregate_status(rules),
                "rules": rules,
            }
        elif stage in ("geometry", "uv", "materials", "textures", "export"):
            validation.setdefault(stage, {"status": "skipped", "rules": []})
        elif stage in validation:
            # Optional stages (naming, asset) belong to the latest complete
            # rule set; drop stale results once a run no longer reports them.
            validation.pop(stage, None)
    stage_statuses = [
        value.get("status", "skipped")
        for key, value in validation.items()
        if key != "overall" and isinstance(value, dict)
    ]
    validation["overall"] = overall_status(stage_statuses)
    return manifest


def failing_rules(manifest: dict) -> list[dict]:
    """All failed/blocked rules in the manifest validation section."""
    out = []
    for stage, value in (manifest.get("validation") or {}).items():
        if stage == "overall" or not isinstance(value, dict):
            continue
        for rule in value.get("rules", []):
            if rule.get("status") in ("failed", "blocked"):
                out.append(rule)
    return out
