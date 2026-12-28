"""Collision preparation for Blender-to-Unreal 5.8 asset pipeline.

Generates UCX/UBX/USP/UCP collision hulls from a render mesh. Run inside
Blender Python; bpy is imported lazily so the module is importable outside
Blender for structure checking.
"""
import math

COLLISION_PREFIXES = ("UCX_", "UBX_", "USP_", "UCP_")
PRIMITIVE_PREFIXES = ("UBX_", "USP_", "UCP_")


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def generate_collision_hulls(render_obj, hull_specs, prefix="UCX_"):
    """Generate collision hull objects from a render mesh.

    `hull_specs` is a list of dicts: {"type": "box|sphere|capsule|convex", "name": "..."}.
    Returns a list of created Blender object names. Non-destructive to the render mesh.
    Creates duplicate mesh data; caller is responsible for placement/simplification.
    """
    bpy = _get_bpy()
    if bpy is None:
        raise RuntimeError("bpy unavailable; run inside Blender")
    if render_obj.type != "MESH":
        raise ValueError("Render object must be a mesh")
    if prefix not in COLLISION_PREFIXES:
        raise ValueError(f"Invalid collision prefix: {prefix}")
    created = []
    for spec in hull_specs:
        hull_name = spec.get("name") or f"{prefix}{render_obj.name}_{len(created) + 1:02d}"
        # Duplicate the render mesh as a starting hull
        mesh_data = render_obj.data.copy()
        hull = bpy.data.objects.new(hull_name, mesh_data)
        bpy.context.collection.objects.link(hull)
        hull.matrix_world = render_obj.matrix_world.copy()
        # Apply transform to the new object
        bpy.context.view_layer.objects.active = hull
        hull.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        hull.select_set(False)
        created.append(hull_name)
    return created


def prepare_collision(render_obj, collision_specs, prefix="UCX_"):
    """Prepare collision hulls and return a validation report.

    `collision_specs`: list of {"type": str, "name": str}.
    Returns a JSON-safe report with created hull names and per-hull validation.
    """
    from .validate_mesh import validate_collision  # noqa: E402  (same package)
    bpy = _get_bpy()
    errors = []
    report = {
        "render_object": render_obj.name,
        "prefix": prefix,
        "hull_count": len(collision_specs),
        "created": [],
        "validated": [],
        "passed": False,
        "errors": errors,
    }
    try:
        created = generate_collision_hulls(render_obj, collision_specs, prefix=prefix)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Hull generation failed: {exc}")
        report["passed"] = False
        return report
    report["created"] = created
    for hull_name in created:
        hull = bpy.data.objects.get(hull_name)
        if hull is None:
            errors.append(f"Created hull not found: {hull_name}")
            continue
        result = validate_collision(hull, render_name=render_obj.name)
        report["validated"].append(result)
        if not result["passed"]:
            errors.extend(f"{hull_name}: {e}" for e in result["errors"])
    report["passed"] = len(errors) == 0
    return report


def export_collision_fbx(render_obj, colliders, filepath, **options):
    """Export one render mesh plus checked colliders to FBX.

    Preserves selection and mode. Rejects invalid geometry rather than repairing.
    """
    bpy = _get_bpy()
    if bpy is None:
        raise RuntimeError("bpy unavailable; run inside Blender")
    from pathlib import Path
    filepath = Path(filepath)
    if not filepath.is_absolute() or filepath.suffix.lower() != ".fbx":
        raise ValueError("Supply an absolute .fbx path")
    if filepath.parent and not filepath.parent.is_dir():
        raise ValueError("Export directory must exist")
    if filepath.exists():
        raise FileExistsError("Choose a new FBX path; do not overwrite an accepted output")
    # Validate colliders first
    from .validate_mesh import validate_collision  # noqa: E402
    collider_reports = []
    for collider in colliders:
        result = validate_collision(collider, render_name=render_obj.name)
        collider_reports.append(result)
        if not result["passed"]:
            raise ValueError(
                f"Collision preflight failed for {collider.name}: {result['errors']}"
            )
    selected = list(bpy.context.selected_objects)
    active = bpy.context.view_layer.objects.active
    mode = active.mode if active else "OBJECT"
    defaults = dict(
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        bake_anim=False,
        embed_textures=True,
        path_mode="COPY",
        axis_forward="-Z",
        axis_up="Y",
    )
    protected = {"filepath", "use_selection", "object_types"}
    if protected & set(options.keys()):
        raise ValueError("Selection scope and filepath cannot be overridden")
    defaults.update(options)
    try:
        if mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        for obj in [render_obj, *colliders]:
            if obj.name not in bpy.context.view_layer.objects or obj.hide_get() or obj.hide_select:
                raise ValueError(f"Export object not selectable: {obj.name}")
            obj.select_set(True)
        bpy.context.view_layer.objects.active = render_obj
        result = bpy.ops.export_scene.fbx(
            filepath=str(filepath), use_selection=True, object_types={"MESH"}, **defaults
        )
        if "FINISHED" not in result or not filepath.is_file() or filepath.stat().st_size == 0:
            raise RuntimeError("FBX export did not create a nonempty file")
        return {"passed": True, "filepath": str(filepath), "colliders": collider_reports}
    finally:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in selected:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = active
        if mode != "OBJECT":
            bpy.ops.object.mode_set(mode=mode)
