"""LOD generation for Blender-to-Unreal 5.8 asset pipeline.

Generates decimate-based LODs from a base mesh. Run inside Blender Python;
bpy is imported lazily so the module is importable outside Blender.
"""
import math


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def generate_lods(base_obj, lod_policy):
    """Generate LOD levels from a base mesh object.

    `lod_policy`: {"count": int, "screen_sizes": [float, ...], "deviation": float}.
    Returns list of created LOD object names (LOD 1 .. LOD N-1).
    Non-destructive to the base mesh.
    """
    bpy = _get_bpy()
    if bpy is None:
        raise RuntimeError("bpy unavailable; run inside Blender")
    count = lod_policy.get("count", 1)
    screen_sizes = lod_policy.get("screen_sizes", [])
    deviation = lod_policy.get("deviation", 0.01)
    if count < 1:
        raise ValueError("LOD count must be >= 1")
    if len(screen_sizes) != count:
        raise ValueError("screen_sizes length must equal LOD count")
    created = []
    for lod_index in range(1, count):
        lod_name = f"{base_obj.name}_LOD{lod_index}"
        mesh_data = base_obj.data.copy()
        lod = bpy.data.objects.new(lod_name, mesh_data)
        bpy.context.collection.objects.link(lod)
        lod.matrix_world = base_obj.matrix_world.copy()
        # Add decimate modifier
        mod = lod.modifiers.new(name=f"Decimate_LOD{lod_index}", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        # Ratio derived from screen size tier (lower screen size = more reduction)
        tier = lod_index / max(count - 1, 1)
        ratio = max(0.1, 1.0 - tier * 0.7)
        mod.ratio = ratio
        bpy.context.view_layer.objects.active = lod
        lod.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        lod.select_set(False)
        created.append(lod_name)
    return created


def prepare_lods(base_obj, lod_policy):
    """Generate LODs and return a validation report.

    Returns JSON-safe report with created LOD names and per-LOD validation.
    """
    from .validate_mesh import validate_mesh  # noqa: E402
    bpy = _get_bpy()
    errors = []
    report = {
        "base_object": base_obj.name,
        "lod_count": lod_policy.get("count", 1),
        "screen_sizes": lod_policy.get("screen_sizes", []),
        "created": [],
        "validated": [],
        "passed": False,
        "errors": errors,
    }
    count = lod_policy.get("count", 1)
    screen_sizes = lod_policy.get("screen_sizes", [])
    if len(screen_sizes) != count:
        errors.append("screen_sizes length must equal LOD count")
        report["passed"] = False
        return report
    # Verify screen sizes are decreasing
    for i in range(1, len(screen_sizes)):
        if screen_sizes[i] >= screen_sizes[i - 1]:
            errors.append(f"Screen sizes must decrease: index {i-1}={screen_sizes[i-1]} >= index {i}={screen_sizes[i]}")
    try:
        created = generate_lods(base_obj, lod_policy)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"LOD generation failed: {exc}")
        report["passed"] = False
        return report
    report["created"] = created
    for lod_name in created:
        lod = bpy.data.objects.get(lod_name)
        if lod is None:
            errors.append(f"Created LOD not found: {lod_name}")
            continue
        result = validate_mesh(lod)
        report["validated"].append(result)
        if not result["passed"]:
            errors.extend(f"{lod_name}: {e}" for e in result["errors"])
    report["passed"] = len(errors) == 0
    return report
