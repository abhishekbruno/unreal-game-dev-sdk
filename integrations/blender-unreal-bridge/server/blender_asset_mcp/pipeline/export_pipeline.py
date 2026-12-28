"""Validate -> export -> package -> manifest.

The export pipeline:

1. calls the existing ``analyze_game_asset`` and ``validate_game_asset`` tools
   and evaluates the payload against the selected quality profile;
2. refuses to export when Blender-side validation has failures or is blocked;
3. exports through the existing ``export_fbx`` / ``export_glb`` / ``export_gltf``
   tools with Unreal-friendly options;
4. verifies the exported file by header and packages it into
   ``Assets/<Category>/<asset>/Meshes``;
5. copies referenced textures into ``Textures`` (header-checked, resolution
   checked, role-classified) and writes material descriptors into ``Materials``;
6. writes the manifest, validation report and export record atomically.

Whenever Blender is unreachable or returns an error, the outcome is
``blocked``/``failed`` and nothing is reported as exported.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .blender_gateway import BlenderGateway
from .config import PipelineConfig
from .directories import AssetLibrary, AssetPaths, normalize_asset_type, sanitize_filename
from .logging_utils import NullLogger
from .manifest import (
    ManifestError,
    add_history,
    apply_rule_results,
    atomic_write_json,
    compute_fingerprint,
    load_manifest,
    new_manifest,
    save_manifest,
    sha256_file,
    utc_now,
)
from .naming import classify_texture_role, suggested_texture_name
from .profiles import QualityProfile, get_profile
from .rules import RuleResult
from .validators import (
    check_image_header,
    check_mesh_file,
    classify_referenced_image,
    evaluate_blender_analysis,
    evaluate_export_result,
    evaluate_texture_files,
)

EXPORT_FORMATS = ("fbx", "glb", "gltf")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg")


class ExportFormatError(ValueError):
    """Unsupported export format."""


def normalize_export_format(value: str) -> str:
    fmt = (value or "").strip().lower().lstrip(".")
    if fmt not in EXPORT_FORMATS:
        raise ExportFormatError(
            f"Unsupported export format {value!r}. Use one of: "
            f"{', '.join(EXPORT_FORMATS)}.")
    return fmt


@dataclass
class ExportOutcome:
    ok: bool
    status: str
    manifest: dict
    manifest_path: Path
    rules: list[RuleResult]
    export_response: dict | None = None
    message: str = ""

    def to_summary(self) -> dict:
        manifest = self.manifest
        validation = manifest.get("validation") or {}
        return {
            "ok": self.ok,
            "status": self.status,
            "message": self.message,
            "asset_name": manifest.get("asset_name"),
            "asset_type": manifest.get("asset_type"),
            "category": manifest.get("category"),
            "quality_profile": manifest.get("quality_profile"),
            "export_format": manifest.get("export_format"),
            "manifest_path": str(self.manifest_path),
            "files": manifest.get("files"),
            "fingerprint": manifest.get("fingerprint"),
            "validation": {
                key: (value.get("status") if isinstance(value, dict) else value)
                for key, value in validation.items()
            },
            "failing_rules": [
                rule.to_dict() for rule in self.rules if rule.failing
            ],
            "warning_rules": [
                rule.to_dict() for rule in self.rules if rule.status == "warning"
            ],
            "unreal": manifest.get("unreal"),
        }


# ---------------------------------------------------------------------------
# Blender calls shared with validation-only runs
# ---------------------------------------------------------------------------

def safe_blender_call(blender: BlenderGateway, tool: str, **params) -> dict:
    """Call a gateway tool and always get a Blender-shaped dict back.

    The bundled ``ExistingMcpBlenderGateway`` already does this; the wrapper
    here also protects the pipeline from custom gateways that raise or return
    a non-object, so a misbehaving tool can never crash an export.
    """
    try:
        response = blender.call(tool, **params)
    except Exception as exc:  # noqa: BLE001 - tools must never crash the pipeline
        return {"ok": False, "error": f"{tool} raised {type(exc).__name__}: {exc}",
                "error_type": "tool_exception"}
    if not isinstance(response, dict):
        return {"ok": False,
                "error": f"{tool} returned {type(response).__name__}, expected an object",
                "error_type": "protocol_error"}
    return response


def call_blender_analysis(
    blender: BlenderGateway,
    objects: list[str] | None,
    profile: QualityProfile,
) -> dict:
    """Run analyze + validate + version lookup through the existing tools."""
    analysis_resp = safe_blender_call(
        blender, "analyze_game_asset", objects=objects, include_children=True,
        check_topology=True)
    analysis_ok = analysis_resp.get("ok") is not False
    validation_resp = None
    version = None
    if analysis_ok:
        validation_resp = safe_blender_call(
            blender, "validate_game_asset", objects=objects, check_topology=True,
            **profile.blender_constraints())
        version_resp = safe_blender_call(blender, "get_blender_version")
        if version_resp.get("ok") is not False:
            version = version_resp.get("version_string")
    return {
        "analysis": analysis_resp,
        "analysis_ok": analysis_ok,
        "validation": validation_resp,
        "blender_version": version,
    }


def _validation_summary(validation: dict | None) -> dict | None:
    if not validation:
        return None
    if validation.get("ok") is False:
        return {"ok": False, "error": validation.get("error"),
                "error_type": validation.get("error_type")}
    return {
        "passed": validation.get("passed"),
        "error_count": validation.get("error_count"),
        "warning_count": validation.get("warning_count"),
        "errors": validation.get("errors") or [],
        "warnings": validation.get("warnings") or [],
        "constraints": validation.get("constraints") or {},
        "summary": validation.get("summary") or {},
    }


def evaluate_blender_calls(
    asset_name: str,
    asset_type: str,
    profile: QualityProfile,
    calls: dict,
) -> list[RuleResult]:
    analysis = calls["analysis"] if calls.get("analysis_ok") else None
    blender_error = None
    if not calls.get("analysis_ok"):
        blender_error = {"tool": "analyze_game_asset", **calls["analysis"]}
    validation = calls.get("validation")
    validation_payload = None
    if validation is not None and validation.get("ok") is not False:
        validation_payload = validation
    rules = evaluate_blender_analysis(
        asset_name, asset_type, analysis, validation_payload, profile,
        blender_error=blender_error)
    if calls.get("analysis_ok") and validation is not None and validation.get("ok") is False:
        rules.append(RuleResult(
            rule="validation.tool_unavailable",
            stage="asset",
            status="warning",
            message=(
                "validate_game_asset did not complete "
                f"({validation.get('error_type')}: {validation.get('error')}); "
                "budgets were evaluated from the analyze_game_asset payload."),
            details={"error": validation.get("error"),
                     "error_type": validation.get("error_type")},
            owner="blender",
            remediation="Check the Blender bridge; analysis succeeded so export can proceed if analysis rules pass.",
            suggested_tools=["ping_blender", "validate_game_asset"]))
    return rules


# ---------------------------------------------------------------------------
# Texture / material packaging
# ---------------------------------------------------------------------------

def _unique_texture_target(
    source_name: str,
    role: str,
    suffix: str,
    asset_name: str,
    used: set[str],
) -> str:
    suffix = suffix.lower()
    if suffix == ".jpeg":
        suffix = ".jpg"
    stem = source_name.rsplit(".", 1)[0] if "." in source_name else source_name
    if stem.startswith("T_"):
        target_stem = sanitize_filename(stem, "T_Texture")
    else:
        target_stem = sanitize_filename(
            suggested_texture_name(stem, role, asset_name), "T_Texture")
    candidate = f"{target_stem}{suffix}"
    counter = 2
    while candidate.lower() in used:
        candidate = f"{target_stem}_{counter}{suffix}"
        counter += 1
    return candidate


def _copy_texture_entry(
    paths: AssetPaths,
    src: Path,
    source_name: str,
    role: str,
    asset_name: str,
    used: set[str],
    copied_digests: set[str],
    *,
    materials: list[str],
    origin: str,
) -> tuple[dict | None, RuleResult | None]:
    try:
        digest = sha256_file(src)
    except OSError as exc:
        return None, RuleResult(
            rule="textures.package_failed", stage="textures", status="failed",
            message=f"Could not read texture {src}: {exc}",
            details={"source": str(src)}, owner="blender",
            remediation="Ensure the texture file is readable and try again.")
    if digest in copied_digests:
        return None, None
    suffix = src.suffix.lower()
    target = _unique_texture_target(source_name, role, suffix, asset_name, used)
    dest = paths.textures / target
    try:
        if src.resolve() != dest.resolve():
            shutil.copyfile(src, dest)
        header = check_image_header(dest)
        size = dest.stat().st_size
    except OSError as exc:
        return None, RuleResult(
            rule="textures.package_failed", stage="textures", status="failed",
            message=f"Could not package texture {src.name}: {exc}",
            details={"source": str(src)}, owner="environment",
            remediation="Check free disk space and permissions on the asset library.")
    used.add(target.lower())
    copied_digests.add(digest)
    entry = {
        "name": dest.stem,
        "source_name": source_name,
        "role": role,
        "path": paths.relative(dest),
        "copied_path": str(dest),
        "format": header.get("format") if header.get("ok") else suffix.lstrip("."),
        "width": header.get("width") if header.get("ok") else None,
        "height": header.get("height") if header.get("ok") else None,
        "bytes": size,
        "sha256": digest,
        "materials": list(materials),
        "origin": origin,
    }
    return entry, None


def package_textures(
    paths: AssetPaths,
    asset_name: str,
    analysis: dict,
    profile: QualityProfile,
    exports_dir: Path,
    exports_before: set[str],
) -> tuple[list[RuleResult], list[dict]]:
    """Copy referenced and sidecar textures into the asset package."""
    rules: list[RuleResult] = []
    entries: list[dict] = []
    used: set[str] = set()
    digests: set[str] = set()
    not_packaged: list[dict] = []

    for image in analysis.get("images") or []:
        state = classify_referenced_image(image, profile.max_texture_size)
        if state["state"] != "ok":
            not_packaged.append({
                "name": state["name"], "reason": state["state"],
                "error": state.get("error"),
            })
            continue
        entry, failure = _copy_texture_entry(
            paths, Path(state["resolved_path"]), state["name"], state["role"],
            asset_name, used, digests, materials=state.get("materials") or [],
            origin="referenced_image")
        if failure:
            rules.append(failure)
        if entry:
            entries.append(entry)

    # Images that Blender itself copied next to the exported mesh (path_mode=COPY).
    if exports_dir.is_dir():
        try:
            candidates = sorted(exports_dir.iterdir())
        except OSError:
            candidates = []
        for candidate in candidates:
            if not candidate.is_file() or candidate.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            if candidate.name in exports_before:
                continue
            entry, failure = _copy_texture_entry(
                paths, candidate, candidate.stem,
                classify_texture_role(candidate.name), asset_name, used, digests,
                materials=[], origin="export_sidecar")
            if failure:
                rules.append(failure)
            if entry:
                entries.append(entry)

    if not_packaged:
        rules.append(RuleResult(
            rule="textures.not_packaged", stage="textures", status="warning",
            message=(
                f"{len(not_packaged)} referenced image(s) were not packaged as "
                "files: " + ", ".join(
                    f"{item['name']} ({item['reason']})" for item in not_packaged)),
            details={"images": not_packaged},
            owner="blender",
            remediation=(
                "Save packed or relative-path images as real PNG/JPEG files in "
                "the workspace and re-export, or export GLB which embeds them."),
            suggested_tools=["execute_blender_python"]))

    rules.extend(evaluate_texture_files(entries, profile))
    return rules, entries


def write_material_descriptors(
    paths: AssetPaths, asset_name: str, analysis: dict, texture_entries: list[dict]
) -> tuple[list[dict], list[RuleResult]]:
    """Write one JSON descriptor per material; never invents texture links."""
    entries: list[dict] = []
    rules: list[RuleResult] = []
    materials = [str(m) for m in (analysis.get("materials") or [])]
    for material_name in materials:
        safe = sanitize_filename(material_name, "material")
        filename = f"{safe}.json"
        referenced = [
            {"texture": tex["name"], "role": tex["role"], "path": tex["path"]}
            for tex in texture_entries
            if material_name in (tex.get("materials") or [])
        ]
        unreal_name = (
            material_name if material_name.startswith(("M_", "MI_"))
            else f"M_{safe}")
        payload = {
            "schema_version": 1,
            "name": material_name,
            "asset_name": asset_name,
            "source": "blender",
            "referenced_textures": referenced,
            "note": (
                "Texture links are the image nodes Blender reported for this "
                "material; slot wiring is not inferred."),
            "unreal": {
                "suggested_asset_name": unreal_name,
                "parent_material": None,
            },
        }
        try:
            atomic_write_json(paths.materials / filename, payload)
        except OSError as exc:
            rules.append(RuleResult(
                rule="materials.descriptor_write", stage="materials",
                status="failed",
                message=f"Could not write descriptor for material {material_name}: {exc}",
                owner="environment",
                remediation="Check permissions and disk space on the asset library."))
            continue
        entries.append({
            "name": material_name,
            "path": paths.relative(paths.materials / filename),
            "unreal_name": unreal_name,
        })
    if entries:
        rules.append(RuleResult(
            rule="materials.descriptors", stage="materials", status="passed",
            message=f"{len(entries)} material descriptor(s) written.",
            details={"materials": [e["name"] for e in entries]}))
    return entries, rules


def _public_texture_entry(entry: dict) -> dict:
    return {key: value for key, value in entry.items() if key != "copied_path"}


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def _snapshot_exports_dir(exports_dir: Path) -> set[str]:
    try:
        return {p.name for p in exports_dir.iterdir() if p.is_file()}
    except OSError:
        return set()


def _locate_exported_mesh(
    response: dict, exports_dir: Path, asset_name: str, fmt: str
) -> Path | None:
    candidates: list[Path] = []
    reported = response.get("path")
    if reported:
        candidates.append(Path(str(reported)))
    candidates.append(exports_dir / f"{asset_name}.{fmt}")
    try:
        root = exports_dir.resolve()
    except OSError:
        root = exports_dir
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.is_file() and (resolved == root or root in resolved.parents):
            return resolved
    return None


def _invalidate_stale_import_state(
    manifest: dict, paths: AssetPaths, logger
) -> None:
    """Drop planned/imported Unreal state when the deliverable fingerprint moved."""
    unreal = manifest.setdefault("unreal", {})
    fingerprint = manifest.get("fingerprint")
    same_deliverable = (
        bool(fingerprint)
        and bool(unreal.get("imported_fingerprint"))
        and unreal.get("imported_fingerprint") == fingerprint)
    if same_deliverable:
        # Re-exporting byte-identical deliverables does not invalidate the
        # verified import state; artifacts on disk still describe them.
        unreal["import_status"] = "verified"
        unreal["fingerprint"] = fingerprint
        return
    stale = unreal.get("import_status") in (
        "planned", "import_requested", "imported", "verified", "failed",
        "blocked", "skipped_unchanged")
    if stale:
        unreal["import_status"] = "not_requested"
        unreal["issues"] = []
        unreal["result"] = None
        unreal["gateway"] = None
        unreal["plan"] = None
        unreal["planned_at"] = None
        for stale_file in (
            paths.import_request_path, paths.import_script_path,
            paths.import_report_path,
        ):
            try:
                if stale_file.is_file():
                    stale_file.unlink()
            except OSError:
                pass
        add_history(manifest, "unreal_state_invalidated",
                    reason="deliverable fingerprint changed",
                    fingerprint=fingerprint)
        logger.event("unreal_state_invalidated",
                     asset=manifest.get("asset_name"),
                     fingerprint=fingerprint)
    unreal["import_request"] = None
    unreal["import_script"] = None
    unreal["fingerprint"] = None


def _export_params(
    fmt: str,
    asset_name: str,
    objects: list[str] | None,
    asset_type: str,
    has_normal_map: bool,
    export_animations: bool | None,
    export_tangents: bool | None,
    overwrite: bool,
) -> tuple[str, dict]:
    animations = (
        bool(export_animations) if export_animations is not None
        else asset_type == "character")
    tangents = (
        bool(export_tangents) if export_tangents is not None
        else has_normal_map)
    if fmt == "fbx":
        params = dict(
            filename=asset_name, objects=objects, apply_modifiers=True,
            mesh_smooth_type="FACE", triangulate=False,
            export_animations=animations, export_tangents=tangents,
            scale=1.0, axis_forward="-Z", axis_up="Y", path_mode="COPY",
            embed_textures=False, selected_only=True, overwrite=overwrite)
        return "export_fbx", params
    if fmt == "glb":
        params = dict(
            filename=asset_name, objects=objects, apply_modifiers=True,
            export_materials=True, export_uvs=True, export_normals=True,
            export_tangents=tangents, export_animations=animations, y_up=True,
            draco=False, selected_only=True, overwrite=overwrite)
        return "export_glb", params
    params = dict(
        filename=asset_name, objects=objects, apply_modifiers=True,
        export_materials=True, export_uvs=True, export_normals=True,
        export_tangents=tangents, export_animations=animations, y_up=True,
        selected_only=True, overwrite=overwrite)
    return "export_gltf", params


def _load_or_create_manifest(
    paths: AssetPaths, asset_name: str, asset_type: str, profile: QualityProfile,
    fmt: str,
) -> dict:
    if paths.manifest_path.is_file():
        try:
            manifest = load_manifest(paths.manifest_path)
        except ManifestError:
            manifest = None
        if manifest is not None:
            manifest["asset_type"] = asset_type
            manifest["category"] = paths.category
            manifest["quality_profile"] = profile.name
            manifest["export_format"] = fmt
            manifest["source_application"] = "blender"
            return manifest
    return new_manifest(
        asset_name, asset_type, paths.category, quality_profile=profile.name,
        export_format=fmt)


def _write_reports(
    paths: AssetPaths,
    manifest: dict,
    profile: QualityProfile,
    rules: list[RuleResult],
    export_tool: str | None = None,
    export_params: dict | None = None,
    export_response: dict | None = None,
    mesh_source: Path | None = None,
) -> None:
    validation_payload = {
        "asset_name": manifest["asset_name"],
        "asset_type": manifest["asset_type"],
        "category": manifest["category"],
        "quality_profile": profile.to_dict(),
        "generated_at": utc_now(),
        "overall": manifest["validation"].get("overall"),
        "stages": {
            key: value for key, value in manifest["validation"].items()
            if key != "overall"
        },
        "rules": [rule.to_dict() for rule in rules],
    }
    atomic_write_json(paths.validation_report_path("blender"), validation_payload)
    if export_tool is not None:
        record = {
            "asset_name": manifest["asset_name"],
            "format": manifest["export_format"],
            "tool": export_tool,
            "request": export_params or {},
            "response": export_response,
            "mesh_source": str(mesh_source) if mesh_source else None,
            "mesh": manifest["files"].get("mesh"),
            "textures": [
                {k: v for k, v in tex.items() if k != "copied_path"}
                for tex in manifest["files"].get("textures", [])
            ],
            "materials": manifest["files"].get("materials", []),
            "fingerprint": manifest.get("fingerprint"),
            "exported_at": utc_now(),
        }
        atomic_write_json(paths.exports / f"{manifest['asset_name']}.export.json", record)


def export_asset(
    asset_name: str,
    asset_type: str,
    *,
    blender: BlenderGateway,
    library: AssetLibrary,
    config: PipelineConfig,
    profile_name: str | None = None,
    asset_format: str = "fbx",
    objects: list[str] | None = None,
    export_animations: bool | None = None,
    export_tangents: bool | None = None,
    overwrite: bool = True,
    logger=None,
) -> ExportOutcome:
    """Run validation, export and packaging for one asset."""
    logger = logger or NullLogger()
    profile = get_profile(profile_name or config.default_profile)
    asset_type_n = normalize_asset_type(asset_type)
    fmt = normalize_export_format(asset_format)
    paths = library.paths(asset_name, asset_type_n).ensure()
    asset_name = paths.asset_name

    manifest = _load_or_create_manifest(paths, asset_name, asset_type_n, profile, fmt)
    add_history(manifest, "export_started", profile=profile.name, format=fmt)
    logger.event("export_started", asset=asset_name, asset_type=asset_type_n,
                 profile=profile.name, format=fmt)

    # A new export attempt supersedes any previous export-stage verdict; the
    # export stage is only filled again when this attempt actually exports.
    manifest.setdefault("validation", {})["export"] = {"status": "skipped", "rules": []}

    calls = call_blender_analysis(blender, objects, profile)
    rules = evaluate_blender_calls(asset_name, asset_type_n, profile, calls)
    apply_rule_results(manifest, rules)

    analysis = calls["analysis"]
    manifest["source"] = {
        "application": "blender",
        "blender_version": calls.get("blender_version") or manifest["source"].get("blender_version"),
        "objects": list(analysis.get("scope") or []) if calls["analysis_ok"] else [],
        "analysis": analysis if calls["analysis_ok"] else None,
        "blender_validation": _validation_summary(calls.get("validation")),
    }

    pre_status = manifest["validation"].get("overall", "skipped")
    if pre_status in ("failed", "blocked"):
        rule = RuleResult(
            rule="export.not_attempted",
            stage="asset",
            status="blocked" if pre_status == "blocked" else "failed",
            message=(
                "Export was not attempted because Blender-side validation "
                f"overall is '{pre_status}'."),
            details={"validation_overall": pre_status},
            owner="environment" if pre_status == "blocked" else "blender",
            remediation=(
                "Start Blender and retry." if pre_status == "blocked" else
                "Fix the failing validation rules in Blender, re-run "
                "pipeline_validate_asset, then export again."),
            suggested_tools=["pipeline_validate_asset", "pipeline_run_feedback_loop"])
        rules.append(rule)
        apply_rule_results(manifest, rules)
        _invalidate_stale_import_state(manifest, paths, logger)
        add_history(manifest, "export_blocked_by_validation",
                    overall=manifest["validation"].get("overall"))
        _write_reports(paths, manifest, profile, rules)
        save_manifest(paths.manifest_path, manifest)
        logger.event("export_blocked", asset=asset_name,
                     overall=manifest["validation"].get("overall"))
        return ExportOutcome(
            ok=False, status=manifest["validation"]["overall"], manifest=manifest,
            manifest_path=paths.manifest_path, rules=rules,
            message=(
                f"Export not attempted: Blender-side validation overall is "
                f"'{pre_status}'. See failing_rules for the corrections."))

    images = analysis.get("images") or [] if calls["analysis_ok"] else []
    has_normal_map = any(
        classify_texture_role(str(img.get("name") or "")) == "normal"
        for img in images)
    # Export exactly the scope that was just validated. Without explicit object
    # names the export tools would fall back to the current selection, which can
    # differ from the scope analyze_game_asset picked (selection, else scene).
    export_objects = objects
    if not export_objects and calls["analysis_ok"]:
        export_objects = [str(name) for name in (analysis.get("scope") or [])] or None
    export_tool, export_params = _export_params(
        fmt, asset_name, export_objects, asset_type_n, has_normal_map,
        export_animations, export_tangents, overwrite)

    exports_dir = (config.workspace_root / "exports")
    before = _snapshot_exports_dir(exports_dir)
    export_response = safe_blender_call(blender, export_tool, **export_params)

    mesh_source = None
    mesh_dest = None
    if export_response.get("ok") is not False:
        mesh_source = _locate_exported_mesh(export_response, exports_dir, asset_name, fmt)
        if mesh_source is not None and check_mesh_file(mesh_source, fmt).get("ok"):
            dest = paths.meshes / f"{asset_name}.{fmt}"
            try:
                if mesh_source != dest.resolve():
                    shutil.copyfile(mesh_source, dest)
                mesh_dest = dest
                if fmt == "gltf":
                    bin_source = mesh_source.with_suffix(".bin")
                    if bin_source.is_file():
                        shutil.copyfile(bin_source, paths.meshes / bin_source.name)
            except OSError as exc:
                mesh_dest = None
                rules.append(RuleResult(
                    rule="export.package_failed", stage="export", status="failed",
                    message=f"Exported mesh could not be copied into the asset library: {exc}",
                    details={"source": str(mesh_source)}, owner="environment",
                    remediation="Check permissions and free disk space on the asset library."))

    if export_response.get("ok") is False:
        evaluate_target = None
    else:
        evaluate_target = mesh_dest if mesh_dest is not None else mesh_source
    export_rules = evaluate_export_result(
        export_response, evaluate_target if export_response.get("ok") is not False else None, fmt)
    if mesh_dest is None and evaluate_target is not None and not any(
            r.rule == "export.mesh_file" and r.failing for r in export_rules):
        export_rules.append(RuleResult(
            rule="export.mesh_file", stage="export", status="failed",
            message="Exported mesh file was not found in the workspace exports directory.",
            details={"asset_name": asset_name, "format": fmt}, owner="environment",
            remediation="Check the Blender workspace exports directory and the export tool response."))
    rules.extend(export_rules)

    texture_entries: list[dict] = []
    material_entries: list[dict] = []
    if mesh_dest is not None:
        texture_rules, texture_entries = package_textures(
            paths, asset_name, analysis if calls["analysis_ok"] else {}, profile,
            exports_dir, before)
        rules.extend(texture_rules)
        material_entries, material_rules = write_material_descriptors(
            paths, asset_name, analysis if calls["analysis_ok"] else {}, texture_entries)
        rules.extend(material_rules)

        manifest["files"]["mesh"] = paths.relative(mesh_dest)
        manifest["files"]["textures"] = [_public_texture_entry(e) for e in texture_entries]
        manifest["files"]["materials"] = material_entries
    else:
        texture_rules = []
        manifest["files"]["mesh"] = None
        manifest["files"]["textures"] = []
        manifest["files"]["materials"] = []

    deliverable_paths = []
    if manifest["files"].get("mesh"):
        deliverable_paths.append(manifest["files"]["mesh"])
    deliverable_paths.extend(t["path"] for t in manifest["files"]["textures"])
    deliverable_paths.extend(m["path"] for m in manifest["files"]["materials"])
    manifest["fingerprint"] = (
        compute_fingerprint(paths.root, deliverable_paths) if mesh_dest is not None else None)

    apply_rule_results(manifest, rules)
    _invalidate_stale_import_state(manifest, paths, logger)
    status = manifest["validation"]["overall"]
    ok = mesh_dest is not None and status in ("passed", "warning")

    if ok:
        message = (
            f"Exported '{asset_name}' as {fmt.upper()} with validation '{status}'. "
            f"Mesh: {manifest['files']['mesh']}; textures: {len(manifest['files']['textures'])}; "
            f"materials: {len(manifest['files']['materials'])}.")
    elif status == "blocked":
        message = f"Export of '{asset_name}' is blocked; see failing_rules."
    else:
        message = (
            f"Export of '{asset_name}' did not pass validation "
            f"(overall '{status}'); see failing_rules.")
    add_history(manifest, "export_completed" if ok else "export_failed",
                overall=status, mesh=manifest["files"].get("mesh"),
                fingerprint=manifest.get("fingerprint"))
    _write_reports(paths, manifest, profile, rules, export_tool=export_tool,
                   export_params=export_params, export_response=export_response,
                   mesh_source=mesh_source)
    save_manifest(paths.manifest_path, manifest)
    logger.event("export_completed" if ok else "export_failed",
                 asset=asset_name, overall=status,
                 fingerprint=manifest.get("fingerprint"))
    return ExportOutcome(
        ok=ok, status=status, manifest=manifest,
        manifest_path=paths.manifest_path, rules=rules,
        export_response=export_response, message=message)
