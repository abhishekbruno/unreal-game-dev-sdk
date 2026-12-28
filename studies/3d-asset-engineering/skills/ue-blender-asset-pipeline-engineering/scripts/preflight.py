"""Pre-export validation orchestrator for Blender-to-Unreal 5.8 asset pipeline.

Runs mesh validation, material validation, collision checks, and export
preflight in sequence. Run inside Blender Python; importable outside Blender
for structure checking (bpy is imported lazily by submodules).
"""
import json


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def run_preflight(render_obj, colliders=None, lod_objects=None,
                  max_verts=None, max_faces=None, max_slots=8):
    """Run the full preflight validation sequence.

    Returns a JSON-safe aggregated report dict.
    """
    bpy = _get_bpy()
    errors = []
    report = {
        "render_object": render_obj.name,
        "collider_count": len(colliders or []),
        "lod_count": len(lod_objects or []),
        "stages": {},
        "passed": False,
        "errors": errors,
    }
    # Stage 1: mesh validation
    from .validate_mesh import validate_mesh, validate_naming  # noqa: E402
    from .validate_materials import validate_materials  # noqa: E402
    mesh_result = validate_mesh(render_obj, max_verts=max_verts, max_faces=max_faces)
    report["stages"]["mesh_validation"] = mesh_result
    if not mesh_result["passed"]:
        errors.extend(f"mesh: {e}" for e in mesh_result["errors"])
    # Stage 2: naming
    naming_result = validate_naming(render_obj)
    report["stages"]["naming"] = naming_result
    if not naming_result["passed"]:
        errors.extend(f"naming: {e}" for e in naming_result["errors"])
    # Stage 3: materials
    material_result = validate_materials(render_obj, max_slots=max_slots)
    report["stages"]["material_validation"] = material_result
    if not material_result["passed"]:
        errors.extend(f"materials: {e}" for e in material_result["errors"])
    # Stage 4: collision
    collider_results = []
    for collider in (colliders or []):
        result = validate_mesh(collider)  # reuse mesh validation for collider shape
        collider_results.append(result)
        if not result["passed"]:
            errors.extend(f"collider {collider.name}: {e}" for e in result["errors"])
    report["stages"]["collision_validation"] = collider_results
    # Stage 5: LODs
    lod_results = []
    for lod in (lod_objects or []):
        result = validate_mesh(lod)
        lod_results.append(result)
        if not result["passed"]:
            errors.extend(f"LOD {lod.name}: {e}" for e in result["errors"])
    report["stages"]["lod_validation"] = lod_results
    report["passed"] = len(errors) == 0
    return report


def run_preflight_from_scene(object_names=None, max_verts=None, max_faces=None,
                              max_slots=8):
    """Run preflight on objects in the current Blender scene.

    `object_names`: optional list of object names; defaults to all mesh objects.
    """
    bpy = _get_bpy()
    if bpy is None:
        raise RuntimeError("bpy unavailable; run inside Blender")
    if object_names is None:
        objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    else:
        objects = [bpy.data.objects.get(n) for n in object_names]
        objects = [o for o in objects if o is not None]
    if not objects:
        return {"passed": False, "errors": ["No mesh objects found"], "stages": {}}
    render_obj = objects[0]
    colliders = [o for o in objects[1:] if o.name.startswith(("UCX_", "UBX_", "USP_", "UCP_"))]
    lods = [o for o in objects[1:] if "LOD" in o.name]
    return run_preflight(render_obj, colliders=colliders, lod_objects=lods,
                         max_verts=max_verts, max_faces=max_faces, max_slots=max_slots)


def write_report(report, path):
    """Write the preflight report as JSON to `path`."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return path
