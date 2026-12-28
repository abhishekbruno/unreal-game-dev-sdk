"""Export orchestrator for Blender-to-Unreal 5.8 asset pipeline.

Exports FBX/glTF/USD per export profile. Run inside Blender Python;
bpy is imported lazily so the module is importable outside Blender.
"""
import json
import os
from pathlib import Path


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def load_export_profile(path):
    """Load an export profile JSON file. Returns dict."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def export_asset(objects, export_profile, output_path):
    """Export selected objects per export profile.

    `objects`: list of Blender objects to export.
    `export_profile`: dict with format-specific settings.
    `output_path`: absolute export file path.
    Returns JSON-safe report dict.
    """
    bpy = _get_bpy()
    if bpy is None:
        raise RuntimeError("bpy unavailable; run inside Blender")
    errors = []
    report = {
        "format": export_profile.get("format"),
        "output_path": str(output_path),
        "object_count": len(objects),
        "object_names": [o.name for o in objects],
        "passed": False,
        "errors": errors,
        "file_size_bytes": 0,
    }
    output_path = Path(output_path)
    if not output_path.is_absolute():
        errors.append("output_path must be absolute")
        report["passed"] = False
        return report
    if output_path.parent and not output_path.parent.is_dir():
        errors.append(f"Export directory does not exist: {output_path.parent}")
        report["passed"] = False
        return report
    if output_path.exists():
        errors.append(f"Output file already exists; choose a new path: {output_path}")
        report["passed"] = False
        return report
    fmt = export_profile.get("format", "fbx").lower()
    selected = list(bpy.context.selected_objects)
    active = bpy.context.view_layer.objects.active
    mode = active.mode if active else "OBJECT"
    try:
        if mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            if obj.name not in bpy.context.view_layer.objects or obj.hide_get() or obj.hide_select:
                errors.append(f"Export object not selectable: {obj.name}")
                continue
            obj.select_set(True)
        if errors:
            report["passed"] = False
            return report
        bpy.context.view_layer.objects.active = objects[0]
        if fmt == "fbx":
            _export_fbx(objects, output_path, export_profile, report)
        elif fmt in ("glb", "gltf"):
            _export_gltf(objects, output_path, export_profile, report)
        elif fmt == "usd":
            _export_usd(objects, output_path, export_profile, report)
        else:
            errors.append(f"Unsupported export format: {fmt}")
            report["passed"] = False
            return report
        if output_path.is_file():
            report["file_size_bytes"] = output_path.stat().st_size
        report["passed"] = len(errors) == 0 and output_path.is_file() and output_path.stat().st_size > 0
    finally:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in selected:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = active
        if mode != "OBJECT":
            bpy.ops.object.mode_set(mode=mode)
    return report


def _export_fbx(objects, output_path, profile, report):
    bpy = _get_bpy()
    defaults = dict(
        apply_unit_scale=profile.get("apply_unit_scale", True),
        apply_scale_options=profile.get("apply_scale_options", "FBX_SCALE_ALL"),
        bake_space_transform=profile.get("bake_space_transform", True),
        use_mesh_modifiers=profile.get("use_mesh_modifiers", True),
        mesh_smooth_type=profile.get("mesh_smooth_type", "FACE"),
        use_armature_deform_only=profile.get("use_armature_deform_only", True),
        bake_anim=profile.get("bake_anim", False),
        bake_anim_use_all_bones=profile.get("bake_anim_use_all_bones", True),
        bake_anim_use_nla_strips=profile.get("bake_anim_use_nla_strips", True),
        bake_anim_use_all_actions=profile.get("bake_anim_use_all_actions", True),
        bake_anim_force_startend_keying=profile.get("bake_anim_force_startend_keying", True),
        embed_textures=profile.get("embed_textures", True),
        path_mode=profile.get("path_mode", "COPY"),
        axis_forward=profile.get("axis_forward", "-Z"),
        axis_up=profile.get("axis_up", "Y"),
    )
    protected = {"filepath", "use_selection", "object_types"}
    if protected & set(profile.keys()):
        report["errors"].append("Export profile must not override filepath/use_selection/object_types")
        return
    defaults.update({k: v for k, v in profile.items() if k not in protected})
    result = bpy.ops.export_scene.fbx(
        filepath=str(output_path), use_selection=True, object_types={"MESH"}, **defaults
    )
    if "FINISHED" not in result:
        report["errors"].append("FBX export did not finish successfully")


def _export_gltf(objects, output_path, profile, report):
    bpy = _get_bpy()
    result = bpy.ops.export_scene.gltf(
        filepath=str(output_path),
        export_format=profile.get("export_format", "GLB"),
        export_apply=profile.get("export_apply", True),
        export_materials=profile.get("export_materials", "EXPORT"),
        export_image_format=profile.get("export_image_format", "AUTO"),
        export_yup=profile.get("export_yup", True),
        export_animations=profile.get("export_animations", False),
        export_morph=profile.get("export_morph", True),
        export_skins=profile.get("export_skins", True),
        export_normals=profile.get("export_normals", True),
        export_tangents=profile.get("export_tangents", False),
    )
    if "FINISHED" not in result:
        report["errors"].append("glTF export did not finish successfully")


def _export_usd(objects, output_path, profile, report):
    bpy = _get_bpy()
    result = bpy.ops.wm.usd_export(
        filepath=str(output_path),
        export_animation=profile.get("export_animation", False),
        export_uvmaps=profile.get("export_uvmaps", True),
        export_normals=profile.get("export_normals", True),
        export_materials=profile.get("export_materials", True),
        use_instancing=profile.get("use_instancing", True),
        export_textures=profile.get("export_textures", True),
        overwrite_textures=profile.get("overwrite_textures", True),
    )
    if "FINISHED" not in result:
        report["errors"].append("USD export did not finish successfully")


def preflight_export(objects, export_profile, output_path):
    """Pre-export validation without exporting. Returns JSON-safe report."""
    errors = []
    report = {
        "format": export_profile.get("format"),
        "output_path": str(output_path),
        "object_count": len(objects),
        "passed": False,
        "errors": errors,
    }
    output_path = Path(output_path)
    if not output_path.is_absolute():
        errors.append("output_path must be absolute")
    if output_path.exists():
        errors.append(f"Output file already exists: {output_path}")
    fmt = export_profile.get("format", "fbx").lower()
    if fmt not in ("fbx", "glb", "gltf", "usd"):
        errors.append(f"Unsupported format: {fmt}")
    if any(o.type != "MESH" for o in objects):
        errors.append("All export objects must be meshes")
    report["passed"] = len(errors) == 0
    return report
