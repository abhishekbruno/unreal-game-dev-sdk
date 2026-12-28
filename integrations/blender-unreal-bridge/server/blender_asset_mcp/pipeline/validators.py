"""Blender-side validation and deliverable file checks.

All functions here are pure with respect to Blender: they evaluate the payloads
returned by the existing ``analyze_game_asset`` / ``validate_game_asset`` tools
and inspect exported files on disk. No third-party libraries are used; image
dimensions are read from PNG/JPEG headers, mesh files are checked by magic
number.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

from .naming import check_naming, classify_texture_role
from .profiles import QualityProfile
from .rules import RuleResult, aggregate_status, overall_status

_BLENDER_UNREACHABLE_ERRORS = frozenset({"bridge_unreachable", "timeout"})

__all__ = [
    "check_fbx_header",
    "check_glb_header",
    "check_gltf_header",
    "check_png_header",
    "check_jpeg_header",
    "check_image_header",
    "check_mesh_file",
    "classify_referenced_image",
    "classify_texture_role",
    "evaluate_blender_analysis",
    "evaluate_export_result",
    "evaluate_texture_files",
    "stage_statuses",
]


# ---------------------------------------------------------------------------
# File header checks
# ---------------------------------------------------------------------------

def _fail_header(fmt: str, path: Path, error: str) -> dict:
    return {"ok": False, "format": fmt, "path": str(path), "error": error,
            "size_bytes": None, "header": None}


def check_fbx_header(path: Path) -> dict:
    """Binary FBX starts with ``Kaydara FBX Binary  \\x00``; ASCII has ``; FBX``."""
    path = Path(path)
    if not path.is_file():
        return _fail_header("fbx", path, "file does not exist")
    size = path.stat().st_size
    if size == 0:
        return _fail_header("fbx", path, "file is empty")
    try:
        with path.open("rb") as handle:
            head = handle.read(64)
    except OSError as exc:
        return _fail_header("fbx", path, f"could not read file: {exc}")
    if head.startswith(b"Kaydara FBX Binary  \x00"):
        return {"ok": True, "format": "fbx", "variant": "binary", "path": str(path),
                "size_bytes": size, "header": "Kaydara FBX Binary",
                "version": struct.unpack("<I", head[23:27])[0] if len(head) >= 27 else None}
    if head.lstrip().startswith(b"; FBX"):
        return {"ok": True, "format": "fbx", "variant": "ascii", "path": str(path),
                "size_bytes": size, "header": head.split(b"\n", 1)[0].decode("ascii", "replace").strip()}
    return _fail_header("fbx", path, "missing Kaydara FBX header")


def check_glb_header(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        return _fail_header("glb", path, "file does not exist")
    size = path.stat().st_size
    if size < 12:
        return _fail_header("glb", path, "file too small to be a GLB container")
    try:
        with path.open("rb") as handle:
            head = handle.read(12)
    except OSError as exc:
        return _fail_header("glb", path, f"could not read file: {exc}")
    magic, version, length = struct.unpack("<4sII", head)
    if magic != b"glTF":
        return _fail_header("glb", path, "missing glTF magic")
    if version != 2:
        return _fail_header("glb", path, f"unsupported glTF container version {version}")
    if length != size:
        return _fail_header("glb", path, f"declared length {length} != file size {size}")
    return {"ok": True, "format": "glb", "variant": "binary", "path": str(path),
            "size_bytes": size, "header": "glTF", "version": version}


def check_gltf_header(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        return _fail_header("gltf", path, "file does not exist")
    size = path.stat().st_size
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _fail_header("gltf", path, f"not valid glTF JSON: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("asset"), dict):
        return _fail_header("gltf", path, "missing 'asset' object")
    version = str(data["asset"].get("version", ""))
    if not version.startswith("2"):
        return _fail_header("gltf", path, f"unsupported glTF version {version!r}")
    return {"ok": True, "format": "gltf", "variant": "json", "path": str(path),
            "size_bytes": size, "header": "glTF", "version": version}


def check_mesh_file(path: Path, fmt: str) -> dict:
    """Dispatch to the header check for *fmt* (fbx, glb, gltf)."""
    normalized = (fmt or "").strip().lower()
    if normalized == "fbx":
        result = check_fbx_header(path)
    elif normalized == "glb":
        result = check_glb_header(path)
    elif normalized == "gltf":
        result = check_gltf_header(path)
    else:
        result = _fail_header(normalized or "unknown", Path(path),
                              f"unsupported mesh format: {fmt!r}")
    if result.get("ok"):
        result["extension"] = Path(path).suffix.lower()
    return result


def _fail_image(fmt: str, path: Path, error: str) -> dict:
    return {"ok": False, "format": fmt, "path": str(path), "error": error,
            "width": None, "height": None, "size_bytes": None}


def check_png_header(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        return _fail_image("png", path, "file does not exist")
    size = path.stat().st_size
    try:
        with path.open("rb") as handle:
            head = handle.read(24)
    except OSError as exc:
        return _fail_image("png", path, f"could not read file: {exc}")
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return _fail_image("png", path, "missing PNG signature or IHDR chunk")
    width, height = struct.unpack(">II", head[16:24])
    if width == 0 or height == 0:
        return _fail_image("png", path, "PNG header reports zero dimensions")
    return {"ok": True, "format": "png", "path": str(path), "width": width,
            "height": height, "size_bytes": size}


_JPEG_SOF_MARKERS = frozenset({
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
})


def check_jpeg_header(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        return _fail_image("jpeg", path, "file does not exist")
    size = path.stat().st_size
    try:
        data = path.read_bytes()
    except OSError as exc:
        return _fail_image("jpeg", path, f"could not read file: {exc}")
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return _fail_image("jpeg", path, "missing JPEG SOI marker")
    index = 2
    length = len(data)
    while index + 4 <= length:
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            index += 2
            continue
        segment_length = struct.unpack(">H", data[index + 2:index + 4])[0]
        if segment_length < 2:
            break
        if marker in _JPEG_SOF_MARKERS and index + 9 <= length:
            height, width = struct.unpack(">HH", data[index + 5:index + 9])
            if width and height:
                return {"ok": True, "format": "jpeg", "path": str(path),
                        "width": width, "height": height, "size_bytes": size}
            break
        index += 2 + segment_length
    return _fail_image("jpeg", path, "no SOF frame header with dimensions found")


def check_image_header(path: Path) -> dict:
    """Check a PNG or JPEG by extension and header."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".png":
        return check_png_header(path)
    if suffix in (".jpg", ".jpeg"):
        return check_jpeg_header(path)
    if suffix in (".tga", ".bmp", ".tif", ".tiff", ".exr", ".webp"):
        if not path.is_file():
            return _fail_image(suffix.lstrip("."), path, "file does not exist")
        if path.stat().st_size == 0:
            return _fail_image(suffix.lstrip("."), path, "file is empty")
        return {"ok": True, "format": suffix.lstrip("."), "path": str(path),
                "width": None, "height": None, "size_bytes": path.stat().st_size,
                "dimensions_checked": False}
    return _fail_image(suffix.lstrip(".") or "unknown", path,
                       "unsupported texture format (PNG/JPEG expected)")


# ---------------------------------------------------------------------------
# Blender payload evaluation
# ---------------------------------------------------------------------------

def _not_evaluated(stage: str, status: str, reason: str) -> RuleResult:
    return RuleResult(
        rule=f"{stage}.not_evaluated",
        stage=stage,
        status=status,
        message=f"{stage.capitalize()} not evaluated: {reason}",
        owner="environment" if status == "blocked" else "blender",
        remediation=(
            "Start Blender, enable the AI Bridge extension, then call ping_blender."
            if status == "blocked" else "Inspect the Blender error and retry."),
        suggested_tools=["ping_blender", "get_bridge_status"],
    )


def blender_error_results(tool: str, response: dict) -> list[RuleResult]:
    """Translate a failed Blender tool response into blocked/failed rules."""
    error_type = str(response.get("error_type") or "tool_error")
    error = str(response.get("error") or "Unknown Blender error.")
    blocked = error_type in _BLENDER_UNREACHABLE_ERRORS
    status = "blocked" if blocked else "failed"
    results = [
        RuleResult(
            rule="blender.connection" if blocked else f"{tool}.failed",
            stage="asset",
            status=status,
            message=f"{tool}: {error}",
            details={"tool": tool, "error_type": error_type, "error": error},
            owner="environment" if blocked else "blender",
            remediation=(
                "Open Blender with the AI Bridge extension enabled and start the "
                "bridge from the sidebar (press N) before retrying."
                if blocked else "Inspect the error returned by Blender and retry."),
            suggested_tools=["ping_blender", "get_bridge_status"],
        )
    ]
    reason = "Blender bridge unreachable." if blocked else f"{tool} failed."
    for stage in ("geometry", "uv", "materials", "textures"):
        results.append(_not_evaluated(stage, status, reason))
    return results


def _passed(rule: str, stage: str, message: str, **details) -> RuleResult:
    return RuleResult(rule=rule, stage=stage, status="passed",
                      message=message, details=details)


def classify_referenced_image(image: dict, max_texture_size: int) -> dict:
    """Classify one referenced image from the Blender analysis payload.

    Returns a dict with ``state`` in ``ok``, ``missing``, ``unreadable``,
    ``oversize``, ``packed`` or ``relative`` plus the resolved path/width/height
    when the file could be inspected.
    """
    name = str(image.get("name") or "")
    role = classify_texture_role(name)
    filepath = image.get("filepath") or ""
    entry = {
        "name": name,
        "source_name": name,
        "role": role,
        "filepath": filepath or None,
        "is_packed": bool(image.get("is_packed")),
        "materials": list(image.get("materials") or []),
        "state": "ok",
        "width": None,
        "height": None,
        "error": None,
    }
    if not filepath:
        if entry["is_packed"]:
            entry["state"] = "packed"
        else:
            entry["state"] = "missing"
            entry["error"] = "image has no file path and is not packed"
        return entry

    cleaned = str(filepath)
    if cleaned.startswith("//"):
        cleaned = cleaned[2:]
    candidate = Path(cleaned)
    if not candidate.is_absolute():
        entry["state"] = "relative"
        entry["error"] = f"relative texture path cannot be verified: {filepath}"
        return entry
    if not candidate.is_file():
        entry["state"] = "missing"
        entry["error"] = f"texture file not found: {candidate}"
        return entry
    header = check_image_header(candidate)
    if not header.get("ok"):
        entry["state"] = "unreadable"
        entry["error"] = header.get("error")
        return entry
    entry["width"] = header.get("width")
    entry["height"] = header.get("height")
    entry["size_bytes"] = header.get("size_bytes")
    entry["format"] = header.get("format")
    entry["resolved_path"] = str(candidate)
    width, height = header.get("width"), header.get("height")
    if width and height and max(width, height) > max_texture_size:
        entry["state"] = "oversize"
        entry["error"] = (
            f"{width}x{height} exceeds profile texture budget {max_texture_size}")
    return entry


def evaluate_blender_analysis(
    asset_name: str,
    asset_type: str,
    analysis: dict | None,
    validation: dict | None,
    profile: QualityProfile,
    *,
    blender_error: dict | None = None,
) -> list[RuleResult]:
    """Evaluate Blender analysis + validation payloads against a profile."""
    if blender_error:
        return blender_error_results(
            str(blender_error.get("tool") or "analyze_game_asset"), blender_error)
    if not analysis:
        return blender_error_results(
            "analyze_game_asset",
            {"error": "Blender returned no analysis payload.",
             "error_type": "empty_response"})

    results: list[RuleResult] = []
    objects = analysis.get("objects") or []
    issues = analysis.get("issues") or {}
    v_errors = (validation or {}).get("errors") or []
    v_warnings = (validation or {}).get("warnings") or []

    mesh_count = int(analysis.get("mesh_count") or 0)
    vertex_count = int(analysis.get("vertex_count") or 0)
    material_count = int(analysis.get("material_count") or 0)
    material_names = list(analysis.get("materials") or [])
    evaluated_tris = analysis.get("evaluated_triangle_count")
    if evaluated_tris is None:
        evaluated_tris = analysis.get("triangle_count") or 0
    evaluated_tris = int(evaluated_tris)
    base_tris = int(analysis.get("triangle_count") or 0)

    # -- geometry ---------------------------------------------------------
    if mesh_count == 0:
        results.append(RuleResult(
            rule="geometry.mesh_present", stage="geometry", status="failed",
            message="No mesh objects were found in the analysis scope.",
            details={"object_count": analysis.get("object_count"),
                     "scope": analysis.get("scope")},
            remediation="Create or select at least one mesh object before validating.",
            suggested_tools=["create_primitive", "get_scene_info"]))
    else:
        results.append(_passed(
            "geometry.mesh_present", "geometry",
            f"{mesh_count} mesh object(s), {base_tris} base triangles.",
            mesh_count=mesh_count, base_triangles=base_tris,
            bounding_dimensions=analysis.get("bounding_dimensions")))

    tri_ok = evaluated_tris <= profile.max_triangles
    results.append(RuleResult(
        rule="geometry.triangle_budget", stage="geometry",
        status="passed" if tri_ok else "failed",
        message=(
            f"Evaluated triangles {evaluated_tris} within {profile.name} budget "
            f"{profile.max_triangles}."
            if tri_ok else
            f"Evaluated triangles {evaluated_tris} exceed {profile.name} budget "
            f"{profile.max_triangles} by {evaluated_tris - profile.max_triangles}."),
        details={"actual": evaluated_tris, "limit": profile.max_triangles,
                 "profile": profile.name, "base_triangles": base_tris},
        remediation=("Reduce geometry with a Decimate modifier, then re-run "
                     "pipeline_validate_asset.") if not tri_ok else None,
        suggested_tools=["add_decimate", "apply_all_modifiers"] if not tri_ok else []))

    vert_ok = vertex_count <= profile.max_vertices
    results.append(RuleResult(
        rule="geometry.vertex_budget", stage="geometry",
        status="passed" if vert_ok else "failed",
        message=(
            f"Vertex count {vertex_count} within {profile.name} budget "
            f"{profile.max_vertices}."
            if vert_ok else
            f"Vertex count {vertex_count} exceeds {profile.name} budget "
            f"{profile.max_vertices} by {vertex_count - profile.max_vertices}."),
        details={"actual": vertex_count, "limit": profile.max_vertices,
                 "profile": profile.name},
        remediation="Reduce vertex count (decimate or rebuild lower-density)." if not vert_ok else None,
        suggested_tools=["add_decimate"] if not vert_ok else []))

    unapplied = list(issues.get("unapplied_transforms") or [])
    if unapplied:
        status = "failed" if profile.require_applied_transforms else "warning"
        results.append(RuleResult(
            rule="geometry.transforms_applied", stage="geometry", status=status,
            message=f"Unapplied rotation/scale on: {', '.join(unapplied)}.",
            details={"objects": unapplied},
            remediation="Apply rotation and scale so the mesh data is baked.",
            suggested_tools=["apply_transforms"]))
    else:
        results.append(_passed(
            "geometry.transforms_applied", "geometry",
            "Rotation and scale are applied on all mesh objects."))

    negative = [
        str(o.get("name")) for o in objects
        if (o.get("transform") or {}).get("negative_scale")
    ]
    results.append(RuleResult(
        rule="geometry.negative_scale", stage="geometry",
        status="failed" if negative else "passed",
        message=(
            f"Negative scale flips normals in Unreal: {', '.join(negative)}."
            if negative else "No negative object scale."),
        details={"objects": negative},
        remediation="Remove mirrored negative scale by applying transforms." if negative else None,
        suggested_tools=["apply_transforms"] if negative else []))

    non_manifold = list(issues.get("non_manifold") or [])
    if non_manifold:
        status = "failed" if profile.forbid_non_manifold else "warning"
        results.append(RuleResult(
            rule="geometry.non_manifold", stage="geometry", status=status,
            message=f"Non-manifold edges on: {', '.join(non_manifold)}.",
            details={"objects": non_manifold},
            remediation="Clean non-manifold geometry where it affects shading or collision.",
            suggested_tools=["mesh_cleanup", "execute_blender_python"]))
    else:
        results.append(_passed("geometry.non_manifold", "geometry",
                               "No non-manifold edges detected."))

    ngon_objects = [
        str(o.get("name")) for o in objects
        if (o.get("topology") or {}).get("ngons")
    ]
    if not ngon_objects:
        for error in v_errors:
            if error.get("rule") == "forbid_ngons":
                ngon_objects.extend(str(n) for n in error.get("objects") or [])
    if ngon_objects and profile.forbid_ngons:
        results.append(RuleResult(
            rule="geometry.ngons", stage="geometry", status="failed",
            message=f"N-gons present on: {', '.join(ngon_objects)} (forbidden by {profile.name}).",
            details={"objects": ngon_objects},
            remediation="Triangulate n-gons or rebuild those faces as quads/triangles.",
            suggested_tools=["triangulate_mesh", "execute_blender_python"]))
    elif ngon_objects:
        results.append(_passed(
            "geometry.ngons", "geometry",
            f"N-gons present on {', '.join(ngon_objects)}; allowed by profile {profile.name}.",
            objects=ngon_objects))
    else:
        results.append(_passed("geometry.ngons", "geometry", "No n-gons detected."))

    degenerate = [w for w in v_warnings if w.get("rule") == "degenerate_faces"]
    if degenerate:
        objects_with = sorted({n for w in degenerate for n in (w.get("objects") or [])})
        results.append(RuleResult(
            rule="geometry.degenerate_faces", stage="geometry", status="warning",
            message=f"Zero-area faces present on: {', '.join(objects_with)}.",
            details={"objects": objects_with},
            remediation="Remove degenerate faces before lightmap generation.",
            suggested_tools=["mesh_cleanup"]))
    loose = [w for w in v_warnings if w.get("rule") == "loose_vertices"]
    if loose:
        objects_with = sorted({n for w in loose for n in (w.get("objects") or [])})
        results.append(RuleResult(
            rule="geometry.loose_vertices", stage="geometry", status="warning",
            message=f"Loose vertices present on: {', '.join(objects_with)}.",
            details={"objects": objects_with},
            remediation="Delete loose vertices to keep the mesh clean.",
            suggested_tools=["mesh_cleanup"]))

    # -- UVs ----------------------------------------------------------------
    missing_uvs = list(issues.get("missing_uvs") or [])
    if missing_uvs:
        status = "failed" if profile.require_uvs else "warning"
        results.append(RuleResult(
            rule="uv.uv_maps", stage="uv", status=status,
            message=f"No UV map on: {', '.join(missing_uvs)}.",
            details={"objects": missing_uvs},
            remediation="Unwrap the mesh so it can be textured and lightmapped.",
            suggested_tools=["smart_uv_project", "unwrap_selected"]))
    else:
        results.append(_passed("uv.uv_maps", "uv",
                               "Every mesh object has at least one UV map."))

    # -- materials ------------------------------------------------------------
    no_material = list(issues.get("no_material") or [])
    if no_material:
        status = "failed" if profile.require_materials else "warning"
        results.append(RuleResult(
            rule="materials.assignment", stage="materials", status=status,
            message=f"No material on: {', '.join(no_material)}.",
            details={"objects": no_material},
            remediation="Create PBR materials and assign one to every mesh object.",
            suggested_tools=["create_material", "assign_material"]))
    else:
        results.append(_passed("materials.assignment", "materials",
                               "Every mesh object has a material assigned."))

    mat_ok = material_count <= profile.max_materials
    results.append(RuleResult(
        rule="materials.material_budget", stage="materials",
        status="passed" if mat_ok else "failed",
        message=(
            f"{material_count} material(s) within {profile.name} budget "
            f"{profile.max_materials}."
            if mat_ok else
            f"{material_count} materials exceed {profile.name} budget "
            f"{profile.max_materials} (draw-call cost)."),
        details={"actual": material_count, "limit": profile.max_materials,
                 "materials": material_names},
        remediation="Merge materials or bake to an atlas to cut draw calls." if not mat_ok else None,
        suggested_tools=["remove_material", "execute_blender_python"] if not mat_ok else []))

    # -- textures ------------------------------------------------------------
    images = list(analysis.get("images") or [])
    texture_entries = [classify_referenced_image(img, profile.max_texture_size) for img in images]
    if not texture_entries:
        results.append(RuleResult(
            rule="textures.referenced", stage="textures", status="skipped",
            message="No image textures referenced; asset uses material colours only.",
            details={"image_count": 0}))
    else:
        by_state: dict[str, list[dict]] = {}
        for entry in texture_entries:
            by_state.setdefault(entry["state"], []).append(entry)

        if "missing" in by_state:
            names = [e["name"] for e in by_state["missing"]]
            results.append(RuleResult(
                rule="textures.missing_file", stage="textures", status="failed",
                message=f"Texture files missing on disk: {', '.join(names)}.",
                details={"images": by_state["missing"]},
                remediation="Save/pack textures to real PNG/JPEG files inside the workspace, "
                            "or point the image nodes at existing files, then re-validate.",
                suggested_tools=["load_image", "execute_blender_python"]))
        if "unreadable" in by_state:
            names = [e["name"] for e in by_state["unreadable"]]
            results.append(RuleResult(
                rule="textures.unreadable", stage="textures", status="failed",
                message=f"Texture files are not readable PNG/JPEG: {', '.join(names)}.",
                details={"images": by_state["unreadable"]},
                remediation="Re-export the textures as PNG or JPEG.",
                suggested_tools=["execute_blender_python"]))
        if "oversize" in by_state:
            names = [f"{e['name']} ({e['width']}x{e['height']})" for e in by_state["oversize"]]
            results.append(RuleResult(
                rule="textures.resolution_budget", stage="textures", status="failed",
                message=(
                    f"Texture resolution exceeds {profile.max_texture_size}px "
                    f"allowed by {profile.name}: {', '.join(names)}."),
                details={"images": by_state["oversize"], "limit": profile.max_texture_size},
                remediation="Downscale textures to the profile budget before export.",
                suggested_tools=["execute_blender_python"]))
        if "packed" in by_state:
            names = [e["name"] for e in by_state["packed"]]
            results.append(RuleResult(
                rule="textures.packed_not_verified", stage="textures", status="warning",
                message=(
                    "Packed images have no file on disk, so their size cannot be "
                    f"verified: {', '.join(names)}. Only self-contained formats "
                    "(GLB) carry them; FBX/glTF separate need real files."),
                details={"images": by_state["packed"]},
                remediation="Unpack or save packed images to the workspace before FBX export.",
                suggested_tools=["execute_blender_python"]))
        if "relative" in by_state:
            names = [e["name"] for e in by_state["relative"]]
            results.append(RuleResult(
                rule="textures.unverified_relative_path", stage="textures", status="warning",
                message=(
                    "Relative texture paths cannot be verified from the MCP server: "
                    f"{', '.join(names)}. Check the files exist and use absolute paths "
                    "or re-save the images into the workspace."),
                details={"images": by_state["relative"]},
                remediation="Resolve image paths to absolute files inside the workspace.",
                suggested_tools=["execute_blender_python"]))
        if all(e["state"] == "ok" for e in texture_entries):
            results.append(_passed(
                "textures.references", "textures",
                f"{len(texture_entries)} texture reference(s) resolved and header-checked.",
                images=texture_entries))

    # -- naming -------------------------------------------------------------
    results.extend(check_naming(asset_name, asset_type, analysis, profile,
                                texture_entries=texture_entries))
    return results


def evaluate_texture_files(
    entries: list[dict], profile: QualityProfile
) -> list[RuleResult]:
    """Header-check textures after they were copied into the asset package."""
    results: list[RuleResult] = []
    if not entries:
        return [RuleResult(
            rule="textures.packaged", stage="textures", status="skipped",
            message="No texture files were packaged with this asset.")]

    invalid = []
    oversize = []
    for entry in entries:
        path = entry.get("copied_path") or entry.get("path")
        if not path:
            invalid.append({"name": entry.get("name"), "error": "no packaged path"})
            continue
        header = check_image_header(Path(path))
        if not header.get("ok"):
            invalid.append({"name": entry.get("name"), "error": header.get("error")})
            continue
        width, height = header.get("width"), header.get("height")
        if width and height and max(width, height) > profile.max_texture_size:
            oversize.append({"name": entry.get("name"), "width": width,
                             "height": height})
    if invalid:
        results.append(RuleResult(
            rule="textures.packaged_valid", stage="textures", status="failed",
            message="Packaged texture file(s) failed header validation: "
                    + ", ".join(str(i["name"]) for i in invalid),
            details={"entries": invalid},
            remediation="Re-export the texture files as valid PNG/JPEG.",
            suggested_tools=["execute_blender_python"]))
    if oversize:
        results.append(RuleResult(
            rule="textures.packaged_resolution", stage="textures", status="failed",
            message=(
                f"Packaged textures exceed {profile.max_texture_size}px budget: "
                + ", ".join(f"{i['name']} ({i['width']}x{i['height']})" for i in oversize)),
            details={"entries": oversize, "limit": profile.max_texture_size},
            remediation="Downscale textures before export.",
            suggested_tools=["execute_blender_python"]))
    if not invalid and not oversize:
        results.append(_passed(
            "textures.packaged_valid", "textures",
            f"{len(entries)} packaged texture file(s) passed header and resolution checks.",
            count=len(entries)))
    return results


def evaluate_export_result(
    export_response: dict | None,
    mesh_path: Path | None,
    fmt: str,
) -> list[RuleResult]:
    """Validate the export tool response and the exported mesh file."""
    results: list[RuleResult] = []
    fmt = (fmt or "").lower()
    if not export_response:
        results.append(RuleResult(
            rule="export.blender_export", stage="export", status="blocked",
            message="No export was attempted.", owner="environment"))
        return results
    if export_response.get("ok") is False:
        error_type = str(export_response.get("error_type") or "export_failed")
        blocked = error_type in _BLENDER_UNREACHABLE_ERRORS
        results.append(RuleResult(
            rule="export.blender_export", stage="export",
            status="blocked" if blocked else "failed",
            message=f"Blender export failed ({error_type}): {export_response.get('error', 'unknown error')}",
            details={"error_type": error_type, "format": fmt},
            owner="environment" if blocked else "blender",
            remediation=("Start Blender and retry the export." if blocked
                         else "Resolve the Blender export error and re-run pipeline_export_asset."),
            suggested_tools=["ping_blender"] if blocked else ["export_fbx", "export_glb"]))
        return results

    results.append(_passed(
        "export.tool_response", "export",
        f"Blender reported a successful {fmt.upper()} export.",
        format=fmt, reported_path=export_response.get("path"),
        reported_bytes=export_response.get("file_size_bytes")))

    if mesh_path is None:
        results.append(RuleResult(
            rule="export.mesh_file", stage="export", status="failed",
            message="Export succeeded but no mesh file was located in the workspace.",
            remediation="Check the Blender workspace exports directory.")
        )
        return results
    header = check_mesh_file(mesh_path, fmt)
    if not header.get("ok"):
        results.append(RuleResult(
            rule="export.mesh_file", stage="export", status="failed",
            message=f"Exported mesh file failed {fmt.upper()} header check: {header.get('error')}",
            details={"path": str(mesh_path), "header": header},
            remediation="Re-run the export; never ship a file that fails its format header check."))
    else:
        results.append(_passed(
            "export.mesh_file", "export",
            f"{Path(mesh_path).name} is a valid {fmt.upper()} file "
            f"({header.get('size_bytes')} bytes).",
            path=str(mesh_path), size_bytes=header.get("size_bytes"),
            variant=header.get("variant")))
    return results


def stage_statuses(results: list[RuleResult]) -> dict[str, str]:
    """Per-stage aggregate status map."""
    stages: dict[str, list[RuleResult]] = {}
    for result in results:
        stages.setdefault(result.stage, []).append(result)
    mapped = {stage: aggregate_status(items) for stage, items in stages.items()}
    mapped["overall"] = overall_status(mapped.values())
    return mapped
