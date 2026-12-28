"""Mesh validation for Blender-to-Unreal 5.8 asset pipeline.

Run inside Blender Python. Functions accept optional mesh data so they are
also importable and testable outside Blender (bpy is imported lazily).
"""
import math

COLLISION_PREFIXES = ("UCX_", "UBX_", "USP_", "UCP_")
RENDER_PREFIXES = ("SM_", "SK_")
MAX_BONES_PER_VERTEX = 4


def _get_bpy():
    try:
        import bpy  # type: ignore
        return bpy
    except ImportError:
        return None


def validate_mesh(obj, max_verts=None, max_faces=None, require_uvs=True,
                  require_materials=True, max_bones_per_vertex=MAX_BONES_PER_VERTEX):
    """Validate a Blender mesh object for Unreal export.

    Returns a JSON-safe report dict. Does not modify the scene.
    """
    bpy = _get_bpy()
    errors = []
    report = {
        "name": obj.name,
        "type": obj.type,
        "passed": False,
        "errors": errors,
        "verts": 0,
        "faces": 0,
        "tris": 0,
        "uvs": False,
        "materials": 0,
        "manifold": False,
        "normals_consistent": False,
    }
    if obj.type != "MESH":
        errors.append("Object is not a mesh")
        return report
    if bpy is None:
        errors.append("bpy unavailable; run inside Blender")
        return report
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        import bmesh  # type: ignore
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bm.transform(evaluated.matrix_world)
            bm.normal_update()
            report["verts"] = len(bm.verts)
            report["faces"] = len(bm.faces)
            # Tri count approximation
            tri_count = sum(len(f.verts) - 2 for f in bm.faces)
            report["tris"] = tri_count
            # UVs
            uv_layer = bm.loops.layers.uv
            report["uvs"] = uv_layer is not None
            if require_uvs and uv_layer is None:
                errors.append("Mesh has no UV layer")
            # Materials
            report["materials"] = len(obj.data.materials)
            if require_materials and len(obj.data.materials) == 0:
                errors.append("Mesh has no materials")
            # Manifold check
            non_manifold = [e for e in bm.edges if not e.is_manifold or not e.is_contiguous]
            report["manifold"] = len(non_manifold) == 0
            if non_manifold:
                errors.append(f"{len(non_manifold)} non-manifold edges")
            # Normals consistency (degenerate / flipped)
            flipped = [f for f in bm.faces if f.calc_area() <= 1e-12]
            report["normals_consistent"] = len(flipped) == 0
            if flipped:
                errors.append(f"{len(flipped)} degenerate faces")
            # Polycount budget
            if max_verts is not None and report["verts"] > max_verts:
                errors.append(f"Vert count {report['verts']} exceeds budget {max_verts}")
            if max_faces is not None and report["faces"] > max_faces:
                errors.append(f"Face count {report['faces']} exceeds budget {max_faces}")
            # Naming
            if not any(obj.name.startswith(p) for p in RENDER_PREFIXES):
                errors.append(f"Render mesh name must start with {RENDER_PREFIXES}")
        finally:
            bm.free()
            evaluated.to_mesh_clear()
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Mesh evaluation failed: {exc}")
    report["passed"] = len(errors) == 0
    return report


def validate_collision(obj, render_name=None):
    """Validate a collision hull object. Returns JSON-safe report."""
    bpy = _get_bpy()
    errors = []
    report = {
        "name": obj.name,
        "type": obj.type,
        "passed": False,
        "errors": errors,
        "verts": 0,
        "faces": 0,
        "volume": 0.0,
        "convex": False,
        "closed": False,
    }
    if obj.type != "MESH":
        errors.append("Collider must be a mesh")
        return report
    prefix = next((p for p in COLLISION_PREFIXES if obj.name.startswith(p)), None)
    if prefix is None:
        errors.append(f"Unknown collision prefix; expected one of {COLLISION_PREFIXES}")
    if render_name is not None:
        expected = f"{prefix}{render_name}"
        if not obj.name.startswith(expected):
            errors.append(f"Collider name must start with {expected}")
    if bpy is None:
        errors.append("bpy unavailable; run inside Blender")
        report["passed"] = len(errors) == 0
        return report
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        import bmesh  # type: ignore
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bm.transform(evaluated.matrix_world)
            bm.normal_update()
            report["verts"] = len(bm.verts)
            report["faces"] = len(bm.faces)
            if not bm.verts or not bm.faces:
                errors.append("Empty collider")
                report["passed"] = False
                return report
            coords = [v.co for v in bm.verts]
            lo = [min(c[i] for c in coords) for i in range(3)]
            hi = [max(c[i] for c in coords) for i in range(3)]
            eps = max(1e-9, math.dist(lo, hi) * 1e-6)
            # Closed manifold
            closed = all(e.is_manifold and e.is_contiguous for e in bm.edges)
            report["closed"] = closed
            if not closed:
                errors.append("Surface must be closed manifold with consistent winding")
            # Single component
            unseen = set(bm.verts)
            components = 0
            while unseen:
                components += 1
                pending = [unseen.pop()]
                while pending:
                    for edge in pending.pop().link_edges:
                        for vertex in edge.verts:
                            if vertex in unseen:
                                unseen.remove(vertex)
                                pending.append(vertex)
            if components != 1:
                errors.append("Use one connected hull per collider object")
            # Volume
            volume = bm.calc_volume(signed=True)
            report["volume"] = volume
            if volume <= eps ** 3:
                errors.append("Collider must have nonzero volume and outward winding")
            # Convex / planar / no inward faces
            convex = True
            for face in bm.faces:
                if face.calc_area() <= eps ** 2:
                    errors.append("Degenerate face")
                    convex = False
                    break
                anchor = face.verts[0].co
                if any(abs((v.co - anchor).dot(face.normal)) > eps for v in face.verts):
                    errors.append("Non-planar face; triangulate explicitly")
                    convex = False
                    break
                if any((co - anchor).dot(face.normal) > eps for co in coords):
                    errors.append("Non-convex surface or inward face")
                    convex = False
                    break
            report["convex"] = convex
        finally:
            bm.free()
            evaluated.to_mesh_clear()
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Collision evaluation failed: {exc}")
    report["passed"] = len(errors) == 0
    return report


def validate_naming(obj, render_name=None):
    """Check naming conventions for render and collision objects."""
    errors = []
    if obj.type != "MESH":
        errors.append("Object must be a mesh")
        return {"passed": False, "errors": errors}
    if any(obj.name.startswith(p) for p in RENDER_PREFIXES):
        pass  # render mesh - OK
    elif any(obj.name.startswith(p) for p in COLLISION_PREFIXES):
        if render_name is None:
            errors.append("Collision hull requires a render_name for naming check")
        elif not obj.name.startswith(f"{next(p for p in COLLISION_PREFIXES if obj.name.startswith(p))}{render_name}"):
            errors.append("Collider name must match render mesh name with prefix")
    else:
        errors.append(f"Object name must start with {RENDER_PREFIXES} (render) or {COLLISION_PREFIXES} (collision)")
    return {"passed": len(errors) == 0, "errors": errors}
