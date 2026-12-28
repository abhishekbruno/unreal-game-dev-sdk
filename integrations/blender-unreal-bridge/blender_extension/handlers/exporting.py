"""Export actions.

All exports land inside workspace/exports. Operator keyword names were verified
against Blender 5.2.2's bpy.ops.export_scene.gltf / .fbx signatures.
"""

import bpy

from .. import workspace
from ..dispatch import action, BridgeError
from . import common


def _select_for_export(params):
    """Resolve what to export. Returns (objects, use_selection)."""
    names = params.get("objects") or params.get("names") or params.get("name")
    if names:
        objects = common.get_objects(names)
        common.select_only(objects, active=objects[0])
        return objects, True

    if common.as_bool(params.get("selected_only"), True):
        selected = list(bpy.context.selected_objects)
        if selected:
            return selected, True
        raise BridgeError(
            "Nothing selected and no 'objects' given. Pass objects=[...] or "
            "selected_only=false to export the whole scene.",
            "no_target_objects")

    return list(bpy.context.scene.objects), False


def _result(path, objects, fmt, extra=None):
    result = {
        "path": str(path),
        "relative_path": workspace.relative_to_root(path),
        "file_size_bytes": workspace.file_size(path),
        "format": fmt,
        "object_count": len(objects),
        "objects": [o.name for o in objects][:100],
    }
    meshes = [o for o in objects if o.type == "MESH"]
    if meshes:
        result["triangle_count"] = sum(
            common.triangle_count(o.data) for o in meshes)
        result["material_count"] = len({
            slot.material.name for o in meshes for slot in o.material_slots
            if slot.material})
    if extra:
        result.update(extra)
    return result


def _export_gltf(params, export_format, extension):
    filename = params.get("filename") or params.get("name")
    if not filename:
        raise BridgeError("'filename' is required.", "invalid_parameter")
    stem = workspace.sanitize_name(str(filename).rsplit(".", 1)[0], "asset")

    try:
        path = workspace.resolve_output(stem + extension, "exports")
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    if path.exists() and not common.as_bool(params.get("overwrite"), True):
        raise BridgeError(f"{path.name} already exists.", "file_exists")

    common.ensure_object_mode()
    objects, use_selection = _select_for_export(params)

    kwargs = {
        "filepath": str(path),
        "export_format": export_format,
        "use_selection": use_selection,
        "export_apply": common.as_bool(params.get("apply_modifiers"), True),
        "export_materials": "EXPORT" if common.as_bool(
            params.get("export_materials"), True) else "NONE",
        "export_texcoords": common.as_bool(params.get("export_uvs"), True),
        "export_normals": common.as_bool(params.get("export_normals"), True),
        "export_tangents": common.as_bool(params.get("export_tangents"), False),
        "export_animations": common.as_bool(params.get("export_animations"), False),
        "export_cameras": common.as_bool(params.get("export_cameras"), False),
        "export_lights": common.as_bool(params.get("export_lights"), False),
        "export_yup": common.as_bool(params.get("y_up"), True),
        "export_extras": common.as_bool(params.get("export_custom_props"), False),
    }
    if params.get("draco") is not None:
        kwargs["export_draco_mesh_compression_enable"] = common.as_bool(
            params["draco"])

    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except (RuntimeError, TypeError) as exc:
        raise BridgeError(f"glTF export failed: {exc}", "export_failed") from exc

    if not path.exists():
        raise BridgeError(
            f"Export reported success but {path.name} was not written.",
            "export_failed")

    return _result(path, objects, export_format, {
        "applied_modifiers": kwargs["export_apply"],
        "selection_only": use_selection,
        "y_up": kwargs["export_yup"],
    })


@action("export_glb")
def export_glb(params):
    """Export to a single self-contained .glb -- the usual choice for engines."""
    return _export_gltf(params, "GLB", ".glb")


@action("export_gltf")
def export_gltf(params):
    """Export to .gltf with separate texture/bin files."""
    return _export_gltf(params, "GLTF_SEPARATE", ".gltf")


@action("export_fbx")
def export_fbx(params):
    """Export to .fbx (Unreal/Unity pipelines).

    Defaults: selected objects only, modifiers applied, mesh + empty + armature
    object types, textures left as file paths rather than embedded.
    """
    filename = params.get("filename") or params.get("name")
    if not filename:
        raise BridgeError("'filename' is required.", "invalid_parameter")
    stem = workspace.sanitize_name(str(filename).rsplit(".", 1)[0], "asset")

    try:
        path = workspace.resolve_output(stem + ".fbx", "exports")
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    if path.exists() and not common.as_bool(params.get("overwrite"), True):
        raise BridgeError(f"{path.name} already exists.", "file_exists")

    common.ensure_object_mode()
    objects, use_selection = _select_for_export(params)

    object_types = params.get("object_types") or ["MESH", "EMPTY", "ARMATURE"]
    allowed = {"EMPTY", "CAMERA", "LIGHT", "ARMATURE", "MESH", "OTHER"}
    object_types = {str(t).upper() for t in object_types}
    invalid = object_types - allowed
    if invalid:
        raise BridgeError(f"Unknown object_types: {sorted(invalid)}. Allowed: "
                          f"{sorted(allowed)}.", "invalid_parameter")

    smooth_type = str(params.get("mesh_smooth_type", "FACE")).upper()
    if smooth_type not in ("OFF", "FACE", "EDGE", "SMOOTH_GROUP"):
        raise BridgeError(
            "mesh_smooth_type must be OFF, FACE, EDGE or SMOOTH_GROUP.",
            "invalid_parameter")

    path_mode = str(params.get("path_mode", "COPY")).upper()
    if path_mode not in ("AUTO", "ABSOLUTE", "RELATIVE", "MATCH", "STRIP", "COPY"):
        raise BridgeError("Invalid path_mode.", "invalid_parameter")

    kwargs = {
        "filepath": str(path),
        "use_selection": use_selection,
        "use_mesh_modifiers": common.as_bool(params.get("apply_modifiers"), True),
        "object_types": object_types,
        "mesh_smooth_type": smooth_type,
        "use_triangles": common.as_bool(params.get("triangulate"), False),
        "bake_anim": common.as_bool(params.get("export_animations"), False),
        "path_mode": path_mode,
        "embed_textures": common.as_bool(params.get("embed_textures"), False),
        "global_scale": float(params.get("scale", 1.0)),
        "apply_unit_scale": common.as_bool(params.get("apply_unit_scale"), True),
        "axis_forward": str(params.get("axis_forward", "-Z")),
        "axis_up": str(params.get("axis_up", "Y")),
        "use_tspace": common.as_bool(params.get("export_tangents"), False),
    }

    try:
        bpy.ops.export_scene.fbx(**kwargs)
    except (RuntimeError, TypeError) as exc:
        raise BridgeError(f"FBX export failed: {exc}", "export_failed") from exc

    if not path.exists():
        raise BridgeError(
            f"Export reported success but {path.name} was not written.",
            "export_failed")

    return _result(path, objects, "FBX", {
        "applied_modifiers": kwargs["use_mesh_modifiers"],
        "selection_only": use_selection,
        "object_types": sorted(object_types),
        "axis_forward": kwargs["axis_forward"],
        "axis_up": kwargs["axis_up"],
    })


@action("export_obj")
def export_obj(params):
    """Export to .obj (simple static geometry interchange)."""
    filename = params.get("filename") or params.get("name")
    if not filename:
        raise BridgeError("'filename' is required.", "invalid_parameter")
    stem = workspace.sanitize_name(str(filename).rsplit(".", 1)[0], "asset")

    try:
        path = workspace.resolve_output(stem + ".obj", "exports")
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    common.ensure_object_mode()
    objects, use_selection = _select_for_export(params)

    try:
        bpy.ops.wm.obj_export(
            filepath=str(path),
            export_selected_objects=use_selection,
            apply_modifiers=common.as_bool(params.get("apply_modifiers"), True),
            export_materials=common.as_bool(params.get("export_materials"), True),
            export_uv=common.as_bool(params.get("export_uvs"), True),
            export_normals=common.as_bool(params.get("export_normals"), True),
            export_triangulated_mesh=common.as_bool(params.get("triangulate"), False),
        )
    except (RuntimeError, TypeError) as exc:
        raise BridgeError(f"OBJ export failed: {exc}", "export_failed") from exc

    return _result(path, objects, "OBJ")


@action("list_exports")
def list_exports(params):
    import datetime

    directory = workspace.subdir("exports")
    entries = []
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        entries.append({
            "name": path.name,
            "path": str(path),
            "size_bytes": stat.st_size,
            "modified": datetime.datetime.fromtimestamp(
                stat.st_mtime).isoformat(timespec="seconds"),
        })
    entries.sort(key=lambda e: e["modified"], reverse=True)
    return {"directory": str(directory), "count": len(entries),
            "exports": entries[:50]}
