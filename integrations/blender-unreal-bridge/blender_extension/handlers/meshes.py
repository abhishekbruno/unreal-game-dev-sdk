"""Mesh construction and mesh-level operations."""

import bmesh
import bpy

from ..dispatch import action, BridgeError
from . import common
from .objects import set_rotation_degrees

MAX_VERTS = 200000
MAX_FACES = 200000


@action("create_mesh")
def create_mesh(params):
    """Build a mesh from explicit vertices/edges/faces.

    vertices: [[x, y, z], ...]           (required)
    edges:    [[i, j], ...]              (optional)
    faces:    [[i, j, k, ...], ...]      (optional, indices into vertices)

    Indices are validated before anything is created, so a bad index is a clean
    error instead of a corrupted mesh.
    """
    name = str(params.get("name") or "AI_Mesh")
    raw_vertices = params.get("vertices")
    if not raw_vertices:
        raise BridgeError("'vertices' is required and must be non-empty.",
                          "invalid_parameter")
    if len(raw_vertices) > MAX_VERTS:
        raise BridgeError(f"Too many vertices ({len(raw_vertices)}); the limit "
                          f"is {MAX_VERTS}. Build large meshes with modifiers "
                          "or execute_blender_python instead.",
                          "payload_too_large")

    vertices = []
    for index, vertex in enumerate(raw_vertices):
        try:
            x, y, z = (float(vertex[0]), float(vertex[1]), float(vertex[2]))
        except (TypeError, ValueError, IndexError) as exc:
            raise BridgeError(
                f"vertices[{index}] must be [x, y, z] numbers: {exc}",
                "invalid_parameter") from exc
        vertices.append((x, y, z))

    count = len(vertices)

    def _validate(indices, label, minimum):
        out = []
        for i, item in enumerate(indices):
            try:
                values = [int(v) for v in item]
            except (TypeError, ValueError) as exc:
                raise BridgeError(f"{label}[{i}] must be a list of integers.",
                                  "invalid_parameter") from exc
            if len(values) < minimum:
                raise BridgeError(
                    f"{label}[{i}] needs at least {minimum} indices.",
                    "invalid_parameter")
            for v in values:
                if v < 0 or v >= count:
                    raise BridgeError(
                        f"{label}[{i}] references vertex {v}, but only "
                        f"{count} vertices were given.", "invalid_parameter")
            if len(set(values)) != len(values):
                raise BridgeError(f"{label}[{i}] repeats a vertex index.",
                                  "invalid_parameter")
            out.append(tuple(values))
        return out

    edges = _validate(params.get("edges") or [], "edges", 2)
    faces = _validate(params.get("faces") or [], "faces", 3)
    if len(faces) > MAX_FACES:
        raise BridgeError(f"Too many faces ({len(faces)}).", "payload_too_large")

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, edges, faces)
    problems = mesh.validate(verbose=False)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = common.as_vector(params.get("location"), field="location")
    if params.get("rotation") is not None:
        set_rotation_degrees(obj, common.as_vector(params["rotation"],
                                                    field="rotation"))
    if params.get("scale") is not None:
        obj.scale = common.as_vector(params["scale"], (1, 1, 1), "scale")

    common.link_object(obj, params.get("collection"))

    if common.as_bool(params.get("shade_smooth"), False):
        mesh.shade_smooth()
    if common.as_bool(params.get("recalculate_normals"), True) and faces:
        _recalc_normals(obj, inside=False)

    bpy.context.view_layer.update()
    return {
        "created": obj.name,
        "object": common.object_detail(obj),
        "mesh_had_problems": bool(problems),
    }


@action("join_objects")
def join_objects(params):
    """Join mesh objects into the target. The others are consumed."""
    names = params.get("names") or params.get("objects")
    if not names or len(names) < 2:
        raise BridgeError("Provide at least two object names in 'names'.",
                          "invalid_parameter")
    objects = common.get_objects(names, expected_type="MESH")

    target_name = params.get("target") or objects[0].name
    target = common.get_object(target_name, expected_type="MESH")
    if target not in objects:
        objects.insert(0, target)

    common.select_only(objects, active=target)
    absorbed = [o.name for o in objects if o is not target]

    try:
        with common.view3d_context():
            bpy.ops.object.join()
    except RuntimeError as exc:
        raise BridgeError(f"Join failed: {exc}", "operator_failed") from exc

    bpy.context.view_layer.update()
    return {"target": target.name, "joined": absorbed,
            "mesh": common.mesh_stats(target, include_modifiers=False)}


@action("separate_object")
def separate_object(params):
    """Split a mesh into multiple objects.

    mode: LOOSE (default) | MATERIAL
    """
    obj = common.get_mesh_object(params.get("name"))
    mode = str(params.get("mode", "LOOSE")).upper()
    if mode not in ("LOOSE", "MATERIAL"):
        raise BridgeError("mode must be LOOSE or MATERIAL.", "invalid_parameter")

    before = {o.name for o in bpy.data.objects}
    with common.edit_mode(obj):
        bpy.ops.mesh.select_all(action="SELECT")
        try:
            bpy.ops.mesh.separate(type=mode)
        except RuntimeError as exc:
            raise BridgeError(f"Separate failed: {exc}", "operator_failed") from exc

    created = sorted({o.name for o in bpy.data.objects} - before)
    bpy.context.view_layer.update()
    return {"source": obj.name, "created": created,
            "parts": len(created) + 1, "mode": mode}


def _recalc_normals(obj, inside=False):
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if inside:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()


@action("recalculate_normals")
def recalculate_normals(params):
    """Make face normals consistent. Uses bmesh, so no mode switching."""
    objects = common.resolve_target_objects(
        {"objects": params.get("names") or params.get("name")}, "objects")
    inside = common.as_bool(params.get("inside"), False)

    done = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        _recalc_normals(obj, inside=inside)
        done.append(obj.name)

    if not done:
        raise BridgeError("No mesh objects in the target list.",
                          "wrong_object_type")
    return {"objects": done, "inside": inside}


@action("shade_smooth")
def shade_smooth(params):
    """Smooth shading. Optionally with an auto-smooth angle in degrees, which
    adds Blender 4.1+'s Smooth by Angle modifier."""
    objects = common.resolve_target_objects(
        {"objects": params.get("names") or params.get("name")}, "objects")
    angle = params.get("auto_smooth_angle")

    done = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        obj.data.shade_smooth()
        done.append(obj.name)

    if not done:
        raise BridgeError("No mesh objects in the target list.",
                          "wrong_object_type")

    auto_smooth_applied = False
    if angle is not None:
        targets = [common.get_object(n) for n in done]
        common.select_only(targets, active=targets[0])
        try:
            with common.view3d_context():
                bpy.ops.object.shade_auto_smooth(
                    use_auto_smooth=True,
                    angle=common.deg_to_rad([float(angle)])[0])
            auto_smooth_applied = True
        except RuntimeError as exc:
            raise BridgeError(
                f"Smooth shading applied, but auto-smooth failed: {exc}",
                "operator_failed") from exc

    return {"objects": done, "auto_smooth": auto_smooth_applied,
            "auto_smooth_angle_degrees": angle}


@action("shade_flat")
def shade_flat(params):
    objects = common.resolve_target_objects(
        {"objects": params.get("names") or params.get("name")}, "objects")
    done = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        obj.data.shade_flat()
        done.append(obj.name)
    if not done:
        raise BridgeError("No mesh objects in the target list.",
                          "wrong_object_type")
    return {"objects": done}


@action("mesh_cleanup")
def mesh_cleanup(params):
    """Conservative cleanup: merge doubles, delete loose geometry.

    Both steps are opt-outable; nothing else is touched.
    """
    obj = common.get_mesh_object(params.get("name"))
    merge_distance = float(params.get("merge_distance", 0.0001))
    do_merge = common.as_bool(params.get("merge_by_distance"), True)
    do_loose = common.as_bool(params.get("delete_loose"), True)

    mesh = obj.data
    before = {"vertices": len(mesh.vertices), "faces": len(mesh.polygons)}

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if do_merge:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_distance)
        if do_loose:
            loose_verts = [v for v in bm.verts if not v.link_edges]
            if loose_verts:
                bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
            loose_edges = [e for e in bm.edges if not e.link_faces]
            if loose_edges and mesh.polygons:
                bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()

    after = {"vertices": len(mesh.vertices), "faces": len(mesh.polygons)}
    return {
        "name": obj.name,
        "before": before,
        "after": after,
        "removed_vertices": before["vertices"] - after["vertices"],
    }


@action("triangulate_mesh")
def triangulate_mesh(params):
    """Destructively triangulate a mesh (engine-ready geometry)."""
    obj = common.get_mesh_object(params.get("name"))
    mesh = obj.data
    before = common.triangle_count(mesh)

    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()

    return {"name": obj.name, "triangle_count": len(mesh.polygons),
            "previous_triangle_estimate": before}
