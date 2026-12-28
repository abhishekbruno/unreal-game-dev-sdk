"""Unreal import planning and artifact generation.

This module never talks to Unreal. Given a manifest it produces

* an :class:`UnrealImportPlan` describing destination folders, mesh, texture
  and material tasks, LOD policy, collision policy, Nanite eligibility and the
  idempotency fingerprint;
* the machine-readable import request (``*.unreal_import.json``) that an
  allowed Unreal MCP import tool would receive;
* a self-contained Unreal Python script (``*.unreal_import.py``) that performs
  the import inside the editor, refuses dirty/unrelated destinations, saves
  only the assets it created, and writes a verification report JSON.

The script is executed inside Unreal Engine only through existing approved
channels (existing Unreal MCP or operator review). The pipeline itself does
not launch the editor.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import PipelineConfig
from .directories import AssetPaths, sanitize_filename
from .manifest import read_json, utc_now
from .naming import COLLISION_PREFIXES, is_collision_name, unreal_mesh_name
from .profiles import QualityProfile, get_profile, nanite_eligibility

IMPORT_REQUEST_SCHEMA = "blender_asset_unreal_import_request/1"
IMPORT_REPORT_SCHEMA = "blender_asset_unreal_import_report/1"
_CONTENT_PATH_RE = re.compile(r"^/Game/[A-Za-z0-9_\-]+(/[A-Za-z0-9_\-]+)*$")


class ImportPlanError(ValueError):
    """The asset is not ready to plan an Unreal import."""


def validate_content_asset_path(value: str, field_name: str = "path") -> str:
    if not isinstance(value, str) or not _CONTENT_PATH_RE.fullmatch(value.strip()):
        raise ImportPlanError(
            f"{field_name} must be a /Game/... content path without dots, "
            f"backslashes or spaces; got {value!r}.")
    return value.strip()


def _texture_object_name(name: str) -> str:
    stem = sanitize_filename(name, "T_Texture")
    if stem.startswith("T_"):
        return stem
    return f"T_{stem}"


def _material_object_name(name: str) -> str:
    stem = sanitize_filename(name, "M_Material")
    if stem.startswith(("M_", "MI_")):
        base = stem
    else:
        base = f"M_{stem}"
    if base.startswith("M_"):
        return "MI_" + base[2:]
    return base


def _lod_policy(profile: QualityProfile, asset_type: str, build_lods: bool) -> dict:
    if not build_lods or asset_type == "character" or profile.max_lods <= 1:
        return {"enabled": False, "count": 1, "levels": [
            {"percent_triangles": 1.0, "screen_size": 1.0}],
            "source": "unreal_static_mesh_editor_subsystem",
            "note": ("skeletal mesh LODs are not synthesized by this pipeline"
                     if asset_type == "character" else
                     "LOD generation disabled for this request")}
    levels = [{"percent_triangles": 1.0, "screen_size": 1.0}]
    for level in range(1, profile.max_lods):
        levels.append({
            "percent_triangles": round(max(0.1, 0.6 ** level), 3),
            "screen_size": round(max(0.02, 1.0 / (2.5 ** level)), 3),
        })
    return {"enabled": True, "count": len(levels), "levels": levels,
            "source": "unreal_static_mesh_editor_subsystem",
            "note": (f"LOD1..LOD{len(levels) - 1} are generated with "
                     "StaticMeshEditorSubsystem.set_lods using the profile's "
                     "LOD budget.")}


def _collision_policy(manifest: dict, asset_type: str, profile: QualityProfile) -> dict:
    analysis = (manifest.get("source") or {}).get("analysis") or {}
    ucx_objects = [
        str(obj.get("name")) for obj in (analysis.get("objects") or [])
        if is_collision_name(str(obj.get("name") or ""))
    ]
    if asset_type == "character":
        return {
            "mode": "not_configured", "ucx_objects": ucx_objects,
            "expected": False, "auto_generate_collision": False,
            "fallback": None,
            "note": "Skeletal mesh collision is not configured by this pipeline.",
        }
    if ucx_objects:
        return {
            "mode": "from_ucx_in_fbx", "ucx_objects": ucx_objects,
            "expected": True, "auto_generate_collision": False,
            "fallback": "convex_decomposition",
            "note": ("Collision comes from UCX_/UBX_/... objects exported in the "
                     "mesh; auto_generate_collision stays off."),
        }
    if profile.require_collision:
        return {
            "mode": "convex_fallback", "ucx_objects": [],
            "expected": True, "auto_generate_collision": False,
            "fallback": "convex_decomposition",
            "note": ("No UCX_ collision objects were found in the Blender "
                     "analysis; the Unreal script falls back to "
                     "set_convex_decomposition_collisions when available."),
        }
    return {
        "mode": "none", "ucx_objects": [], "expected": False,
        "auto_generate_collision": False, "fallback": None,
        "note": "Profile does not require collision.",
    }


@dataclass
class UnrealImportPlan:
    asset_name: str
    asset_type: str
    category: str
    quality_profile: str
    fingerprint: str
    request_path: Path
    script_path: Path
    report_path: Path
    request: dict = field(default_factory=dict)

    # -- convenience accessors ------------------------------------------------
    @property
    def destination_root(self) -> str:
        return self.request["folders"]["root"]

    @property
    def destination_path(self) -> str:
        return self.request["folders"]["root"]

    @property
    def mesh_object_path(self) -> str | None:
        mesh = self.request.get("mesh")
        return mesh.get("object_path") if mesh else None

    def to_request(self) -> dict:
        return dict(self.request)

    def summary(self) -> dict:
        request = self.request
        return {
            "asset_name": self.asset_name,
            "asset_type": self.asset_type,
            "category": self.category,
            "quality_profile": self.quality_profile,
            "fingerprint": self.fingerprint,
            "destination": self.destination_root,
            "folders": request.get("folders"),
            "mesh": request.get("mesh"),
            "textures": [
                {"name": t["name"], "role": t["role"],
                 "object_path": t["object_path"], "source_path": t["source_path"]}
                for t in request.get("textures") or []
            ],
            "materials": request.get("materials") or [],
            "lods": request.get("lods"),
            "collision": request.get("collision"),
            "nanite": request.get("nanite"),
            "request_path": str(self.request_path),
            "script_path": str(self.script_path),
            "report_path": str(self.report_path),
            "allow_overwrite": request.get("allow_overwrite", False),
        }


def plan_import(
    manifest: dict,
    paths: AssetPaths,
    config: PipelineConfig,
    *,
    profile: QualityProfile | None = None,
    ue_version: str | None = None,
    rendering_api: str | None = None,
    nanite_requested: bool = False,
    parent_materials: dict[str, str] | None = None,
    allow_overwrite: bool = False,
    force_reimport: bool = False,
    build_lods: bool = True,
) -> UnrealImportPlan:
    """Build a deterministic import plan from a validated manifest."""
    asset_name = manifest.get("asset_name") or paths.asset_name
    asset_type = manifest.get("asset_type") or paths.asset_type
    if asset_name != paths.asset_name:
        raise ImportPlanError(
            f"Manifest asset_name {asset_name!r} does not match its folder "
            f"{paths.asset_name!r}.")
    profile_obj = profile or get_profile(
        manifest.get("quality_profile") or config.default_profile)

    files = manifest.get("files") or {}
    mesh_rel = files.get("mesh")
    if not mesh_rel:
        raise ImportPlanError(
            "The manifest has no exported mesh. Run pipeline_export_asset first.")
    fingerprint = manifest.get("fingerprint")
    if not fingerprint:
        raise ImportPlanError(
            "The manifest has no fingerprint; re-run pipeline_export_asset.")
    mesh_source = paths.absolute(mesh_rel)
    if not mesh_source.is_file():
        raise ImportPlanError(
            f"Exported mesh file is missing: {mesh_source}. Re-export the asset.")
    mesh_format = mesh_source.suffix.lower().lstrip(".")
    if mesh_format not in ("fbx", "glb", "gltf"):
        raise ImportPlanError(f"Unsupported mesh format: {mesh_format!r}")

    root = f"{config.unreal_content_root}/{paths.category}/{asset_name}"
    folders = {
        "root": root,
        "meshes": f"{root}/Meshes",
        "textures": f"{root}/Textures",
        "materials": f"{root}/Materials",
    }
    for value in folders.values():
        validate_content_asset_path(value, "destination folder")

    mesh_object_name = unreal_mesh_name(asset_name, asset_type)
    mesh = {
        "format": mesh_format,
        "source_path": str(mesh_source),
        "destination_path": folders["meshes"],
        "object_name": mesh_object_name,
        "object_path": f"{folders['meshes']}/{mesh_object_name}",
        "import_pipeline": "fbx" if mesh_format == "fbx" else "interchange",
        "import_as_skeletal": asset_type == "character",
        "import_animations": asset_type == "character",
        "options": {
            "combine_meshes": asset_type != "character",
            "auto_generate_collision": False,
            "import_materials": False,
            "import_textures": False,
            "one_convex_hull_per_ucx": True,
        },
    }

    textures = []
    for entry in files.get("textures") or []:
        rel = entry.get("path")
        if not rel:
            raise ImportPlanError("Texture entry is missing its path.")
        source = paths.absolute(rel)
        if not source.is_file():
            raise ImportPlanError(
                f"Packaged texture file is missing: {source}. Re-export the asset.")
        object_name = _texture_object_name(str(entry.get("name") or source.stem))
        textures.append({
            "name": str(entry.get("name") or source.stem),
            "role": entry.get("role") or "unknown",
            "format": entry.get("format") or source.suffix.lower().lstrip("."),
            "source_path": str(source),
            "destination_path": folders["textures"],
            "object_name": object_name,
            "object_path": f"{folders['textures']}/{object_name}",
        })

    parents = dict(parent_materials or {})
    materials = []
    for entry in files.get("materials") or []:
        rel = entry.get("path")
        if not rel:
            raise ImportPlanError("Material entry is missing its descriptor path.")
        descriptor_path = paths.absolute(rel)
        if not descriptor_path.is_file():
            raise ImportPlanError(
                f"Material descriptor is missing: {descriptor_path}. Re-export the asset.")
        try:
            read_json(descriptor_path)
        except Exception as exc:
            raise ImportPlanError(
                f"Material descriptor {descriptor_path} is unreadable: {exc}") from exc
        name = str(entry.get("name") or descriptor_path.stem)
        parent = parents.get(name)
        if parent is not None:
            validate_content_asset_path(parent, f"parent_material[{name}]")
        unreal_name = str(entry.get("unreal_name") or name)
        material_object_name = _material_object_name(unreal_name)
        materials.append({
            "name": name,
            "unreal_name": unreal_name,
            "descriptor_path": str(descriptor_path),
            "destination_path": folders["materials"],
            "object_name": material_object_name,
            "object_path": f"{folders['materials']}/{material_object_name}",
            "parent_material": parent,
        })

    eligible, reason = nanite_eligibility(
        asset_type, profile_obj, ue_version=ue_version, rendering_api=rendering_api)
    nanite = {
        "requested": bool(nanite_requested),
        "eligible": eligible,
        "enabled": bool(nanite_requested and eligible),
        "reason": reason,
    }

    request = {
        "schema": IMPORT_REQUEST_SCHEMA,
        "generated_at": utc_now(),
        "generator": "blender-asset-mcp pipeline",
        "asset_name": asset_name,
        "asset_type": asset_type,
        "category": paths.category,
        "quality_profile": profile_obj.name,
        "fingerprint": fingerprint,
        "imported_fingerprint": (manifest.get("unreal") or {}).get("imported_fingerprint"),
        "allow_overwrite": bool(allow_overwrite),
        "force_reimport": bool(force_reimport),
        "report_path": str(paths.import_report_path),
        "folders": folders,
        "mesh": mesh,
        "textures": textures,
        "materials": materials,
        "lods": _lod_policy(profile_obj, asset_type, build_lods),
        "collision": _collision_policy(manifest, asset_type, profile_obj),
        "nanite": nanite,
    }
    return UnrealImportPlan(
        asset_name=asset_name,
        asset_type=asset_type,
        category=paths.category,
        quality_profile=profile_obj.name,
        fingerprint=fingerprint,
        request_path=paths.import_request_path,
        script_path=paths.import_script_path,
        report_path=paths.import_report_path,
        request=request,
    )


def validate_import_request(data: Any) -> list[str]:
    """Structural checks for an import request JSON payload."""
    problems: list[str] = []
    if not isinstance(data, dict):
        return ["import request is not a JSON object"]
    if data.get("schema") != IMPORT_REQUEST_SCHEMA:
        problems.append(f"schema must be {IMPORT_REQUEST_SCHEMA!r}")
    for key in ("asset_name", "asset_type", "fingerprint", "folders", "mesh",
                "textures", "materials", "lods", "collision", "nanite"):
        if key not in data:
            problems.append(f"missing key: {key}")
    folders = data.get("folders")
    if not isinstance(folders, dict):
        problems.append("folders must be an object")
    else:
        for key in ("root", "meshes", "textures", "materials"):
            try:
                validate_content_asset_path(str(folders.get(key) or ""), f"folders.{key}")
            except ImportPlanError as exc:
                problems.append(str(exc))
    mesh = data.get("mesh")
    if isinstance(mesh, dict):
        if mesh.get("format") not in ("fbx", "glb", "gltf"):
            problems.append("mesh.format must be fbx, glb or gltf")
        for key in ("source_path", "destination_path", "object_name", "object_path"):
            if not mesh.get(key):
                problems.append(f"mesh.{key} is required")
    elif "mesh" in data:
        problems.append("mesh must be an object")
    return problems


def render_unreal_script(plan: UnrealImportPlan) -> str:
    """Render the self-contained Unreal Python import + verification script."""
    return (
        _GENERATED_SCRIPT_TEMPLATE
        .replace("__ASSET_NAME__", plan.asset_name.replace('"""', "'''"))
        .replace("__FINGERPRINT__", plan.fingerprint)
        .replace("__REQUEST_PATH__", repr(str(plan.request_path)))
        .replace("__REPORT_PATH__", repr(str(plan.report_path)))
    )


_GENERATED_SCRIPT_TEMPLATE = r'''"""Unreal Engine import + verification script generated by blender-asset-mcp.

Asset: __ASSET_NAME__
Fingerprint: __FINGERPRINT__

Run this script INSIDE the Unreal Editor Python environment only (for example
through the approved operator-review flow or `py "<this file>"` in the editor
console). It requires the sibling import request JSON produced by the same
pipeline run.

What it does:
  * refuses to touch a destination that already holds unrelated assets or
    unsaved dirty packages in that folder;
  * skips the import when the manifest fingerprint matches the already
    imported fingerprint (idempotent, no duplicate imports);
  * imports textures and the mesh with unreal.AssetImportTask / FbxImportUI;
  * builds static-mesh LODs with StaticMeshEditorSubsystem.set_lods when the
    request enables them, applies the convex-decomposition collision fallback
    when requested, enables Nanite only when the request explicitly allows it;
  * creates MaterialInstanceConstant assets only for materials that have a
    configured parent material, then assigns them to matching mesh slots;
  * saves only assets it created or modified inside the destination folder;
  * writes a verification report JSON that the pipeline ingests with
    pipeline_record_import_result.

Exit codes: 0 verified/warning/skipped_unchanged, 1 failed or blocked,
2 blocked because the Unreal Python module is unavailable.
"""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
from pathlib import Path

DEFAULT_REQUEST_PATH = __REQUEST_PATH__
DEFAULT_REPORT_PATH = __REPORT_PATH__
EXPECTED_SCHEMA = "blender_asset_unreal_import_request/1"


def _utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _resolve_request_path(argv):
    if len(argv) > 1 and str(argv[1]).strip():
        return Path(argv[1]).expanduser()
    sibling = Path(__file__).with_suffix(".json")
    if sibling.is_file():
        return sibling
    return Path(DEFAULT_REQUEST_PATH)


def _write_report(report, request):
    path = Path((request or {}).get("report_path") or DEFAULT_REPORT_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return path


def _issue(report, code, message, owner, severity="error", details=None):
    report["issues"].append({
        "code": code,
        "message": message,
        "owner": owner,
        "severity": severity,
        "details": details or {},
    })


def _has_errors(report):
    return any(issue.get("severity") == "error" for issue in report["issues"])


def _load_request(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != EXPECTED_SCHEMA:
        raise ValueError("import request has an unexpected schema")
    return data


def _set(obj, prop, value):
    """Set an editor property defensively (set_editor_property first)."""
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception:
        try:
            setattr(obj, prop, value)
            return True
        except Exception:
            return False


def _list_destination_assets(unreal, folder):
    try:
        return [str(p) for p in unreal.EditorAssetLibrary.list_assets(
            folder, recursive=True, include_folder=False)]
    except Exception:
        return []


def _dirty_packages_in(unreal, folder):
    try:
        getter = getattr(unreal.EditorLoadingAndSavingUtils, "get_dirty_content_packages", None)
        if getter is None:
            return []
        dirty = getter()
        names = list(dirty.keys()) if hasattr(dirty, "keys") else list(dirty)
        prefix = folder.rstrip("/") + "/"
        return [str(n) for n in names if str(n).startswith(prefix)]
    except Exception:
        return []


def _asset_exists(unreal, object_path):
    try:
        return bool(unreal.EditorAssetLibrary.does_asset_exist(object_path))
    except Exception:
        return False


def _load(unreal, object_path):
    try:
        return unreal.load_asset(object_path)
    except Exception:
        return None


def _import_task(unreal, filename, destination_path, destination_name, options=None):
    task = unreal.AssetImportTask()
    _set(task, "filename", str(filename))
    _set(task, "destination_path", destination_path)
    _set(task, "destination_name", destination_name)
    _set(task, "automated", True)
    _set(task, "replace_existing", True)
    _set(task, "replace_existing_settings", True)
    _set(task, "save", False)
    if options is not None:
        _set(task, "options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return task


def _import_textures(unreal, request, report, owned):
    results = []
    folder = request["folders"]["textures"]
    for tex in request.get("textures") or []:
        entry = {"name": tex["name"], "object_path": tex["object_path"], "imported": False}
        source = Path(tex["source_path"])
        if not source.is_file():
            _issue(report, "source_texture_missing",
                   "Texture file is missing on disk: %s" % source, "blender")
            results.append(entry)
            continue
        try:
            _import_task(unreal, source, folder, tex["object_name"])
        except Exception as exc:
            _issue(report, "texture_import_failed",
                   "AssetImportTask failed for %s: %s" % (tex["name"], exc), "unreal")
            results.append(entry)
            continue
        asset = _load(unreal, tex["object_path"])
        if asset is None:
            _issue(report, "texture_import_failed",
                   "Importer reported success but %s does not exist" % tex["object_path"], "unreal")
            results.append(entry)
            continue
        entry["imported"] = True
        role = tex.get("role")
        try:
            cs = unreal.TextureCompressionSettings
            if role == "normal":
                asset.set_editor_property("compression_settings", cs.TC_NORMALMAP)
                asset.set_editor_property("srgb", False)
            elif role in ("basecolor", "emissive"):
                asset.set_editor_property("srgb", True)
            elif role in ("roughness", "metallic", "ao", "orm"):
                asset.set_editor_property("srgb", False)
        except Exception as exc:
            _issue(report, "texture_settings_warning",
                   "Could not adjust compression/sRGB for %s: %s" % (tex["name"], exc),
                   "unreal", "warning")
        try:
            if hasattr(asset, "blueprint_get_size_x"):
                entry["width"] = int(asset.blueprint_get_size_x())
                entry["height"] = int(asset.blueprint_get_size_y())
        except Exception:
            pass
        owned.add(tex["object_path"])
        results.append(entry)
    return results


def _fbx_options(unreal, request):
    mesh = request["mesh"]
    ui = unreal.FbxImportUI()
    skeletal = bool(mesh.get("import_as_skeletal"))
    _set(ui, "import_mesh", True)
    _set(ui, "import_as_skeletal", skeletal)
    _set(ui, "import_materials", False)
    _set(ui, "import_textures", False)
    _set(ui, "import_animations", bool(mesh.get("import_animations")))
    _set(ui, "reset_to_fbx_on_material_conflict", False)
    try:
        if skeletal:
            ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
            sk = ui.skeletal_mesh_import_data
            _set(sk, "import_morph_targets", False)
            _set(sk, "update_skeleton_reference_pose", False)
        else:
            ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    except Exception:
        pass
    if not skeletal:
        sm = ui.static_mesh_import_data
        _set(sm, "combine_meshes", True)
        _set(sm, "auto_generate_collision", False)
        _set(sm, "remove_degenerates", True)
        _set(sm, "build_reversed_index_buffer", True)
        _set(sm, "generate_lightmap_u_vs", True)
        _set(sm, "one_convex_hull_per_ucx", True)
        _set(sm, "transform_vertex_to_absolute", True)
    return ui


def _import_mesh(unreal, request, report, owned):
    mesh = request["mesh"]
    fmt = str(mesh.get("format", "")).lower()
    source = Path(mesh["source_path"])
    if not source.is_file():
        _issue(report, "source_mesh_missing",
               "Mesh file is missing on disk: %s" % source, "blender")
        return None
    options = None
    if fmt == "fbx":
        try:
            options = _fbx_options(unreal, request)
        except Exception as exc:
            _issue(report, "fbx_options_failed",
                   "Could not build FbxImportUI: %s" % exc, "unreal")
            return None
    elif fmt not in ("glb", "gltf"):
        _issue(report, "unsupported_mesh_format",
               "Unsupported mesh format: %s" % fmt, "environment")
        return None
    try:
        task = _import_task(unreal, source, mesh["destination_path"],
                            mesh["object_name"], options)
    except Exception as exc:
        _issue(report, "mesh_import_failed",
               "AssetImportTask raised for %s: %s" % (source.name, exc), "unreal")
        return None
    asset = _load(unreal, mesh["object_path"])
    if asset is None:
        produced = []
        try:
            produced = [str(o.get_path_name()) for o in (task.get_objects() or []) if o is not None]
        except Exception:
            produced = []
        report["mesh"]["produced_objects"] = produced
        if produced:
            candidate = produced[0].split(".")[0]
            asset = _load(unreal, candidate)
            if asset is not None:
                mesh["object_path"] = candidate
        if asset is None:
            _issue(report, "mesh_import_failed",
                   "Importer did not create %s (produced: %s)" % (
                       mesh["object_path"], produced or "nothing"), "unreal")
            return None
    owned.add(mesh["object_path"])
    report["mesh"]["resolved_object_path"] = mesh["object_path"]
    return asset


def _collision_counts(mesh_asset):
    convex = box = 0
    try:
        body = mesh_asset.get_editor_property("body_setup")
        agg = body.get_editor_property("agg_geom") if body else None
        if agg is not None:
            convex = len(agg.get_editor_property("convex_elems") or [])
            box = len(agg.get_editor_property("box_elems") or [])
    except Exception:
        pass
    return {"convex": convex, "box": box, "total": convex + box}


def _mesh_stats(unreal, request, mesh_asset, report):
    stats = report["mesh"]
    try:
        stats["class"] = mesh_asset.get_class().get_name()
    except Exception:
        pass
    try:
        bounds = mesh_asset.get_bounding_box()
        size = bounds.max - bounds.min
        dimensions = [round(float(size.x), 3), round(float(size.y), 3), round(float(size.z), 3)]
        stats["bounds_size_cm"] = dimensions
        if max(dimensions) <= 0.001:
            _issue(report, "mesh_empty_geometry",
                   "Imported mesh has zero bounds; nothing renderable was imported.", "blender")
    except Exception:
        pass
    try:
        stats["triangles_lod0"] = int(mesh_asset.get_num_triangles(0))
    except Exception:
        pass
    slots = None
    for prop in ("static_materials", "materials"):
        try:
            slots = list(mesh_asset.get_editor_property(prop))
            break
        except Exception:
            slots = None
    if slots is not None:
        names = []
        for slot in slots:
            try:
                names.append(str(slot.material_slot_name))
            except Exception:
                names.append("<unnamed>")
        stats["material_slots"] = names


def _configure_skeletal_mesh(unreal, request, report, mesh_asset):
    report["mesh"]["skeletal"] = True
    if (request.get("nanite") or {}).get("enabled"):
        _issue(report, "nanite_not_supported_for_skeletal",
               "Nanite is not enabled for skeletal meshes by this pipeline",
               "unreal", "warning")


def _configure_static_mesh(unreal, request, report, mesh_asset):
    details = report["mesh"]
    try:
        subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    except Exception as exc:
        _issue(report, "static_mesh_subsystem_unavailable",
               "StaticMeshEditorSubsystem unavailable: %s" % exc, "unreal")
        return

    lods = request.get("lods") or {}
    if lods.get("enabled") and int(lods.get("count", 1)) > 1:
        try:
            options = unreal.StaticMeshReductionOptions()
            settings = []
            for level in lods.get("levels", []):
                entry = unreal.StaticMeshReductionSettings()
                _set(entry, "percent_triangles", float(level["percent_triangles"]))
                _set(entry, "screen_size", float(level["screen_size"]))
                settings.append(entry)
            _set(options, "reduction_settings", settings)
            _set(options, "auto_compute_lod_screen_size", False)
            subsystem.set_lods(mesh_asset, options)
        except Exception as exc:
            _issue(report, "lod_setup_failed", "set_lods failed: %s" % exc, "unreal")
        try:
            count = int(subsystem.get_lod_count(mesh_asset))
            details["lods"] = count
            if count < int(lods.get("count", 1)):
                _issue(report, "lod_count_mismatch",
                       "Expected %s LODs, found %s" % (lods.get("count"), count),
                       "unreal", "warning")
        except Exception:
            pass

    collision = request.get("collision") or {}
    mode = collision.get("mode", "none")
    if mode == "convex_fallback":
        try:
            if hasattr(subsystem, "set_convex_decomposition_collisions"):
                subsystem.set_convex_decomposition_collisions(mesh_asset, 4, 16, 100000)
            else:
                _issue(report, "collision_fallback_unavailable",
                       "set_convex_decomposition_collisions is not available in this engine build",
                       "unreal")
        except Exception as exc:
            _issue(report, "collision_fallback_failed",
                   "Convex decomposition fallback failed: %s" % exc, "unreal")
    counts = _collision_counts(mesh_asset)
    details["collision"] = counts
    if collision.get("expected", False) and counts["total"] == 0 and mode != "none":
        if mode == "from_ucx_in_fbx":
            _issue(report, "collision_missing_after_import",
                   "Expected UCX collision (%s), but the imported mesh has no simple collision"
                   % ", ".join(collision.get("ucx_objects") or []), "blender")
        else:
            _issue(report, "collision_missing_after_import",
                   "Collision fallback did not produce simple collision", "unreal")

    nanite = request.get("nanite") or {}
    if nanite.get("enabled"):
        enabled_set = False
        try:
            settings = unreal.MeshNaniteSettings()
            _set(settings, "enabled", True)
            try:
                subsystem.set_nanite_settings(mesh_asset, settings, apply_changes=True)
            except TypeError:
                subsystem.set_nanite_settings(mesh_asset, settings)
            enabled_set = True
        except Exception as exc:
            _issue(report, "nanite_enable_failed",
                   "Nanite was requested but could not be enabled: %s" % exc, "unreal")
        try:
            details["nanite_enabled"] = bool(
                mesh_asset.get_editor_property("nanite_settings").get_editor_property("enabled"))
        except Exception:
            details["nanite_enabled"] = enabled_set


def _apply_materials(unreal, request, report, mesh_asset, owned):
    out = report["materials"]
    folder = request["folders"]["materials"]
    created = {}
    for mat in request.get("materials") or []:
        entry = {
            "name": mat["name"], "object_path": mat.get("object_path"),
            "instance_created": False, "assigned_slots": [],
        }
        parent_path = mat.get("parent_material")
        if not parent_path:
            entry["note"] = "no parent material configured; importer default material left in place"
            out.append(entry)
            continue
        parent = _load(unreal, parent_path)
        if parent is None:
            _issue(report, "material_parent_missing",
                   "Parent material %s for %s does not exist" % (parent_path, mat["name"]),
                   "environment")
            out.append(entry)
            continue
        try:
            tools = unreal.AssetToolsHelpers.get_asset_tools()
            mi = None
            if _asset_exists(unreal, mat["object_path"]):
                mi = _load(unreal, mat["object_path"])
            if mi is None:
                mi = tools.create_asset(
                    mat["object_name"], folder, unreal.MaterialInstanceConstant,
                    unreal.MaterialInstanceConstantFactoryNew())
            if mi is None:
                raise RuntimeError("create_asset returned None")
            _set(mi, "parent", parent)
            created[mat["name"]] = mi
            entry["instance_created"] = True
            owned.add(mat["object_path"])
        except Exception as exc:
            _issue(report, "material_instance_failed",
                   "Could not create material instance for %s: %s" % (mat["name"], exc),
                   "unreal")
            out.append(entry)
            continue
        out.append(entry)

    if not created or mesh_asset is None:
        return
    slots = []
    for prop in ("static_materials", "materials"):
        try:
            slots = list(mesh_asset.get_editor_property(prop))
            break
        except Exception:
            slots = []
    for index, slot in enumerate(slots):
        try:
            slot_name = str(slot.material_slot_name)
        except Exception:
            continue
        for mat_name, mi in created.items():
            short = mat_name[2:] if mat_name.startswith(("M_", "MI_")) else mat_name
            if (slot_name == mat_name or slot_name.startswith(mat_name)
                    or (short and short.lower() in slot_name.lower())):
                try:
                    mesh_asset.set_material(index, mi)
                    for item in out:
                        if item["name"] == mat_name:
                            item["assigned_slots"].append(slot_name)
                except Exception as exc:
                    _issue(report, "material_assign_failed",
                           "Could not assign %s to slot %s: %s" % (mat_name, slot_name, exc),
                           "unreal")
                break


def _build_if_supported(mesh_asset):
    """Ask the mesh to rebuild its render/collision data when supported."""
    try:
        build = getattr(mesh_asset, "build", None)
        if callable(build):
            build()
    except Exception:
        pass


def _save_owned(unreal, owned, report):
    saved = []
    failed = []
    for path in sorted(owned):
        ok = False
        try:
            ok = bool(unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False))
        except TypeError:
            try:
                ok = bool(unreal.EditorAssetLibrary.save_asset(path))
            except Exception:
                ok = False
        except Exception:
            ok = False
        if ok:
            saved.append(path)
        else:
            failed.append(path)
            _issue(report, "asset_save_failed", "Could not save %s" % path, "unreal")
    report["saved_assets"] = saved
    report["save_failures"] = failed


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    report = {
        "schema": "blender_asset_unreal_import_report/1",
        "generated_by": "blender-asset-mcp pipeline",
        "executed_at": _utc_now(),
        "status": "failed",
        "asset_name": None,
        "fingerprint": None,
        "request_path": None,
        "issues": [],
        "mesh": {"imported": False},
        "textures": [],
        "materials": [],
        "saved_assets": [],
        "save_failures": [],
    }
    request = None
    request_path = _resolve_request_path(argv)
    report["request_path"] = str(request_path)
    try:
        try:
            import unreal  # type: ignore  # noqa: F401
        except Exception as exc:
            report["status"] = "blocked"
            _issue(report, "unreal_python_unavailable",
                   "This script must run inside the Unreal Editor Python environment: %s" % exc,
                   "environment")
            _write_report(report, request)
            return 2
        request = _load_request(request_path)
        report["asset_name"] = request["asset_name"]
        report["fingerprint"] = request.get("fingerprint")

        dest_root = request["folders"]["root"]
        existing = _list_destination_assets(unreal, dest_root)
        unchanged = (bool(request.get("imported_fingerprint"))
                     and request.get("imported_fingerprint") == request.get("fingerprint"))
        if existing and unchanged and not request.get("force_reimport", False):
            report["status"] = "skipped_unchanged"
            report["existing_assets"] = existing
            _write_report(report, request)
            return 0
        if existing and not request.get("allow_overwrite", False):
            report["status"] = "blocked"
            _issue(report, "destination_not_clean",
                   "Destination %s already contains %d asset(s) and the import request does not allow overwriting them."
                   % (dest_root, len(existing)), "environment", "error",
                   {"existing_assets": existing[:50]})
            _write_report(report, request)
            return 1
        dirty = _dirty_packages_in(unreal, dest_root)
        if dirty:
            report["status"] = "blocked"
            _issue(report, "destination_has_dirty_packages",
                   "Destination contains unsaved dirty packages; save or discard them before importing: %s"
                   % ", ".join(dirty[:20]), "environment", "error",
                   {"dirty_packages": dirty[:50]})
            _write_report(report, request)
            return 1

        owned = set()
        report["textures"] = _import_textures(unreal, request, report, owned)
        mesh_asset = _import_mesh(unreal, request, report, owned)
        report["mesh"]["imported"] = mesh_asset is not None
        if mesh_asset is not None:
            try:
                _mesh_stats(unreal, request, mesh_asset, report)
            except Exception as exc:
                _issue(report, "mesh_verification_failed",
                       "Could not read mesh stats: %s" % exc, "unreal")
            if request.get("asset_type") == "character":
                _configure_skeletal_mesh(unreal, request, report, mesh_asset)
            else:
                _configure_static_mesh(unreal, request, report, mesh_asset)
            _apply_materials(unreal, request, report, mesh_asset, owned)
            _build_if_supported(mesh_asset)
        _save_owned(unreal, owned, report)

        if _has_errors(report):
            report["status"] = "failed"
        elif any(issue.get("severity") == "warning" for issue in report["issues"]):
            report["status"] = "warning"
        else:
            report["status"] = "verified"
        _write_report(report, request)
        return 0 if report["status"] in ("verified", "warning") else 1
    except Exception as exc:
        report["status"] = "failed"
        _issue(report, "unhandled_exception",
               "%s: %s" % (type(exc).__name__, exc), "unreal", "error",
               {"traceback": traceback.format_exc()})
        try:
            _write_report(report, request)
        except Exception:
            print(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
'''

__all__ = [
    "IMPORT_REQUEST_SCHEMA",
    "IMPORT_REPORT_SCHEMA",
    "ImportPlanError",
    "UnrealImportPlan",
    "plan_import",
    "render_unreal_script",
    "validate_content_asset_path",
    "validate_import_request",
]
