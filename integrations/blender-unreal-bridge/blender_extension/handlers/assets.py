"""Game asset analysis, validation, collision hulls and LODs.

analyze_game_asset and validate_game_asset are strictly read-only: they report
what they find and never repair anything. Fixing is always an explicit, separate
call so the agent stays in control.
"""

import bmesh
import bpy

from ..dispatch import action, BridgeError
from . import common

COLLISION_PREFIX = "UCX_"
SCALE_TOLERANCE = 1e-4
ROTATION_TOLERANCE = 1e-4


def _target_objects(params, include_children=True):
    names = params.get("objects") or params.get("names") or params.get("name")
    if names:
        objects = common.get_objects(names)
    else:
        objects = list(bpy.context.selected_objects)
        if not objects:
            objects = [o for o in bpy.context.scene.objects]
        if not objects:
            raise BridgeError("The scene is empty.", "no_target_objects")

    if include_children and common.as_bool(params.get("include_children"), True):
        expanded = {}
        for obj in objects:
            expanded[obj.name] = obj
            for child in obj.children_recursive:
                expanded[child.name] = child
        objects = list(expanded.values())
    return objects


def _mesh_topology(obj):
    """Non-manifold and boundary indicators, computed with bmesh."""
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        non_manifold_edges = 0
        boundary_edges = 0
        for edge in bm.edges:
            faces = len(edge.link_faces)
            if faces == 0:
                continue
            if faces == 1:
                boundary_edges += 1
            elif faces > 2:
                non_manifold_edges += 1
        loose_vertices = sum(1 for v in bm.verts if not v.link_edges)
        wire_edges = sum(1 for e in bm.edges if not e.link_faces)
        ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
        tris = sum(1 for f in bm.faces if len(f.verts) == 3)
        quads = sum(1 for f in bm.faces if len(f.verts) == 4)
        zero_area = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
        return {
            "non_manifold_edges": non_manifold_edges,
            "boundary_edges": boundary_edges,
            "loose_vertices": loose_vertices,
            "wire_edges": wire_edges,
            "ngons": ngons,
            "triangles": tris,
            "quads": quads,
            "degenerate_faces": zero_area,
            "is_closed": non_manifold_edges == 0 and boundary_edges == 0,
        }
    finally:
        bm.free()


def _transform_state(obj):
    scale_applied = all(abs(s - 1.0) <= SCALE_TOLERANCE for s in obj.scale)
    rotation_applied = all(abs(a) <= ROTATION_TOLERANCE
                           for a in obj.rotation_euler)
    negative_scale = any(s < 0 for s in obj.scale)
    non_uniform = (max(obj.scale) - min(obj.scale)) > 1e-4
    return {
        "scale": common.rvec(obj.scale, 5),
        "rotation_degrees": common.rad_to_deg(obj.rotation_euler),
        "scale_applied": scale_applied,
        "rotation_applied": rotation_applied,
        "transforms_applied": scale_applied and rotation_applied,
        "negative_scale": negative_scale,
        "non_uniform_scale": non_uniform,
    }


def _image_references(objects):
    images = {}
    for obj in objects:
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            for node in mat.node_tree.nodes:
                if node.bl_idname == "ShaderNodeTexImage" and node.image:
                    entry = images.setdefault(node.image.name, {
                        "name": node.image.name,
                        "filepath": node.image.filepath or None,
                        "size": list(node.image.size),
                        "colorspace": node.image.colorspace_settings.name,
                        "is_packed": bool(node.image.packed_file),
                        "has_data": bool(node.image.has_data),
                        "materials": [],
                    })
                    if mat.name not in entry["materials"]:
                        entry["materials"].append(mat.name)
    return list(images.values())


@action("analyze_game_asset")
def analyze_game_asset(params):
    """Read-only report on the geometry, materials and hygiene of an asset.

    Pass 'objects' to scope it; otherwise the current selection, or the whole
    scene, is analysed. Nothing is modified.
    """
    objects = _target_objects(params)
    meshes = [o for o in objects if o.type == "MESH"]
    check_topology = common.as_bool(params.get("check_topology"), True)

    per_object = []
    totals = {"vertices": 0, "edges": 0, "faces": 0, "triangles": 0,
              "evaluated_triangles": 0}
    materials = set()
    missing_uvs = []
    unapplied_transforms = []
    non_manifold_objects = []
    no_material = []

    for obj in meshes:
        mesh = obj.data
        tris = common.triangle_count(mesh)
        evaluated = common.evaluated_stats(obj)

        totals["vertices"] += len(mesh.vertices)
        totals["edges"] += len(mesh.edges)
        totals["faces"] += len(mesh.polygons)
        totals["triangles"] += tris
        totals["evaluated_triangles"] += (evaluated or {}).get("triangle_count", tris)

        object_materials = [s.material.name for s in obj.material_slots
                            if s.material]
        materials.update(object_materials)
        if not object_materials:
            no_material.append(obj.name)

        uv_layers = [layer.name for layer in mesh.uv_layers]
        if not uv_layers:
            missing_uvs.append(obj.name)

        transform = _transform_state(obj)
        if not transform["transforms_applied"]:
            unapplied_transforms.append(obj.name)

        record = {
            "name": obj.name,
            "vertex_count": len(mesh.vertices),
            "edge_count": len(mesh.edges),
            "face_count": len(mesh.polygons),
            "triangle_count": tris,
            "evaluated_triangle_count": (evaluated or {}).get("triangle_count"),
            "uv_layers": uv_layers,
            "materials": object_materials,
            "modifiers": [m.type for m in obj.modifiers],
            "transform": transform,
            "dimensions": common.rvec(obj.dimensions, 4),
        }

        if check_topology and mesh.polygons:
            topology = _mesh_topology(obj)
            record["topology"] = topology
            if topology["non_manifold_edges"] > 0:
                non_manifold_objects.append(obj.name)

        per_object.append(record)

    bounds = common.world_bounds(objects)
    images = _image_references(objects)

    return {
        "scope": [o.name for o in objects],
        "object_count": len(objects),
        "mesh_count": len(meshes),
        "vertex_count": totals["vertices"],
        "edge_count": totals["edges"],
        "face_count": totals["faces"],
        "triangle_count": totals["triangles"],
        "evaluated_triangle_count": totals["evaluated_triangles"],
        "material_count": len(materials),
        "materials": sorted(materials),
        "images": images,
        "image_count": len(images),
        "bounding_dimensions": bounds["dimensions"] if bounds else None,
        "bounds": bounds,
        "issues": {
            "missing_uvs": missing_uvs,
            "unapplied_transforms": unapplied_transforms,
            "non_manifold": non_manifold_objects,
            "no_material": no_material,
        },
        "objects": per_object,
        "note": "Read-only analysis; nothing was modified.",
    }


@action("validate_game_asset")
def validate_game_asset(params):
    """Check an asset against explicit budgets and conventions.

    Constraints (all optional): max_triangles, max_vertices, max_materials,
    max_objects, max_dimension, require_uvs, require_applied_transforms,
    require_materials, forbid_ngons, forbid_non_manifold, require_manifold.
    Returns passed/errors/warnings and never modifies anything.
    """
    analysis = analyze_game_asset(params)

    constraints = dict(params.get("constraints") or {})
    for key in ("max_triangles", "max_vertices", "max_materials", "max_objects",
                "max_dimension", "require_uvs", "require_applied_transforms",
                "require_materials", "forbid_ngons", "forbid_non_manifold",
                "require_manifold"):
        if key in params and key not in constraints:
            constraints[key] = params[key]

    errors = []
    warnings = []

    def _limit(key, actual, label):
        if constraints.get(key) is None:
            return
        limit = float(constraints[key])
        if actual > limit:
            errors.append({
                "rule": key, "limit": limit, "actual": actual,
                "message": f"{label}: {actual:g} exceeds the limit of {limit:g}.",
            })

    _limit("max_triangles", analysis["evaluated_triangle_count"], "Triangle budget")
    _limit("max_vertices", analysis["vertex_count"], "Vertex budget")
    _limit("max_materials", analysis["material_count"], "Material budget")
    _limit("max_objects", analysis["mesh_count"], "Mesh object budget")

    if constraints.get("max_dimension") is not None and analysis["bounds"]:
        limit = float(constraints["max_dimension"])
        largest = max(analysis["bounds"]["dimensions"])
        if largest > limit:
            errors.append({
                "rule": "max_dimension", "limit": limit, "actual": largest,
                "message": f"Largest dimension {largest:g} exceeds {limit:g}.",
            })

    issues = analysis["issues"]

    if common.as_bool(constraints.get("require_uvs"), False) and issues["missing_uvs"]:
        errors.append({
            "rule": "require_uvs", "objects": issues["missing_uvs"],
            "message": f"No UV map on: {', '.join(issues['missing_uvs'])}.",
        })
    elif issues["missing_uvs"]:
        warnings.append({
            "rule": "uvs", "objects": issues["missing_uvs"],
            "message": f"No UV map on: {', '.join(issues['missing_uvs'])}.",
        })

    if common.as_bool(constraints.get("require_applied_transforms"), False) \
            and issues["unapplied_transforms"]:
        errors.append({
            "rule": "require_applied_transforms",
            "objects": issues["unapplied_transforms"],
            "message": ("Unapplied rotation/scale on: "
                        f"{', '.join(issues['unapplied_transforms'])}."),
        })
    elif issues["unapplied_transforms"]:
        warnings.append({
            "rule": "transforms", "objects": issues["unapplied_transforms"],
            "message": ("Unapplied rotation/scale on: "
                        f"{', '.join(issues['unapplied_transforms'])}. Most "
                        "engines expect applied transforms."),
        })

    if common.as_bool(constraints.get("require_materials"), False) and issues["no_material"]:
        errors.append({
            "rule": "require_materials", "objects": issues["no_material"],
            "message": f"No material on: {', '.join(issues['no_material'])}.",
        })
    elif issues["no_material"]:
        warnings.append({
            "rule": "materials", "objects": issues["no_material"],
            "message": f"No material on: {', '.join(issues['no_material'])}.",
        })

    manifold_required = (common.as_bool(constraints.get("forbid_non_manifold"), False)
                         or common.as_bool(constraints.get("require_manifold"), False))
    if issues["non_manifold"]:
        entry = {
            "rule": "non_manifold", "objects": issues["non_manifold"],
            "message": ("Non-manifold geometry (edges shared by more than two "
                        f"faces) on: {', '.join(issues['non_manifold'])}."),
        }
        (errors if manifold_required else warnings).append(entry)

    if common.as_bool(constraints.get("forbid_ngons"), False):
        ngon_objects = [o["name"] for o in analysis["objects"]
                        if o.get("topology", {}).get("ngons")]
        if ngon_objects:
            errors.append({
                "rule": "forbid_ngons", "objects": ngon_objects,
                "message": f"N-gons present on: {', '.join(ngon_objects)}.",
            })

    for record in analysis["objects"]:
        transform = record["transform"]
        if transform["negative_scale"]:
            warnings.append({
                "rule": "negative_scale", "objects": [record["name"]],
                "message": (f"'{record['name']}' has negative scale, which "
                            "flips normals in most engines."),
            })
        topology = record.get("topology") or {}
        if topology.get("degenerate_faces"):
            warnings.append({
                "rule": "degenerate_faces", "objects": [record["name"]],
                "message": (f"'{record['name']}' has "
                            f"{topology['degenerate_faces']} zero-area faces."),
            })
        if topology.get("loose_vertices"):
            warnings.append({
                "rule": "loose_vertices", "objects": [record["name"]],
                "message": (f"'{record['name']}' has "
                            f"{topology['loose_vertices']} loose vertices."),
            })

    return {
        "passed": not errors,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "constraints": constraints,
        "summary": {
            "object_count": analysis["object_count"],
            "mesh_count": analysis["mesh_count"],
            "vertex_count": analysis["vertex_count"],
            "triangle_count": analysis["triangle_count"],
            "evaluated_triangle_count": analysis["evaluated_triangle_count"],
            "material_count": analysis["material_count"],
            "image_count": analysis["image_count"],
            "bounding_dimensions": analysis["bounding_dimensions"],
        },
        "note": "Validation is read-only; nothing was modified.",
    }


# --------------------------------------------------------------------------
# Collision
# --------------------------------------------------------------------------

def _collision_name(source_name, index=1):
    base = f"{COLLISION_PREFIX}{source_name}_{index:02d}"
    while base in bpy.data.objects:
        index += 1
        base = f"{COLLISION_PREFIX}{source_name}_{index:02d}"
    return base


def _finish_collision(obj, source, params):
    obj.display_type = "WIRE"
    obj.show_wire = True
    obj.hide_render = True

    collection_name = params.get("collection")
    if collection_name:
        common.get_collection(collection_name, create=True).objects.link(obj)
    else:
        for coll in source.users_collection:
            coll.objects.link(obj)
        if not obj.users_collection:
            bpy.context.scene.collection.objects.link(obj)

    if common.as_bool(params.get("parent_to_source"), False):
        obj.parent = source
        obj.matrix_parent_inverse = source.matrix_world.inverted()


@action("create_box_collision")
def create_box_collision(params):
    """Create a UCX_ box collider matching an object's bounding box.

    The box is built in the source object's local space, so a rotated asset gets
    a tight oriented box rather than a loose world-aligned one.
    """
    source = common.get_mesh_object(params.get("name") or params.get("object"))
    padding = float(params.get("padding", 0.0))

    corners = [tuple(c) for c in source.bound_box]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    zs = [c[2] for c in corners]
    min_local = (min(xs) - padding, min(ys) - padding, min(zs) - padding)
    max_local = (max(xs) + padding, max(ys) + padding, max(zs) + padding)

    vertices = [
        (min_local[0], min_local[1], min_local[2]),
        (max_local[0], min_local[1], min_local[2]),
        (max_local[0], max_local[1], min_local[2]),
        (min_local[0], max_local[1], min_local[2]),
        (min_local[0], min_local[1], max_local[2]),
        (max_local[0], min_local[1], max_local[2]),
        (max_local[0], max_local[1], max_local[2]),
        (min_local[0], max_local[1], max_local[2]),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

    name = params.get("collision_name") or _collision_name(source.name)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.validate()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = source.matrix_world.copy()
    _finish_collision(obj, source, params)

    bpy.context.view_layer.update()
    return {
        "created": obj.name,
        "source": source.name,
        "kind": "box",
        "vertex_count": len(mesh.vertices),
        "face_count": len(mesh.polygons),
        "dimensions": common.rvec(obj.dimensions, 4),
        "convention": "UCX_<source>_<nn> (Unreal-style collision naming)",
    }


@action("create_convex_collision")
def create_convex_collision(params):
    """Create a UCX_ convex hull collider.

    The hull is decimated toward max_vertices so the result stays inside typical
    engine limits (Unreal's convex hulls prefer well under 32 vertices).
    """
    source = common.get_mesh_object(params.get("name") or params.get("object"))
    max_vertices = common.clamp(int(params.get("max_vertices", 32)), 4, 256)

    if not source.data.vertices:
        raise BridgeError(f"'{source.name}' has no geometry.", "empty_mesh")

    name = params.get("collision_name") or _collision_name(source.name)
    mesh = bpy.data.meshes.new(name)

    bm = bmesh.new()
    try:
        bm.from_mesh(source.data)
        result = bmesh.ops.convex_hull(bm, input=bm.verts[:],
                                       use_existing_faces=False)
        # Drop everything the hull did not use.
        unused = [g for g in result.get("geom_interior", [])]
        unused += [g for g in result.get("geom_unused", [])]
        unused += [g for g in result.get("geom_holes", [])]
        if unused:
            bmesh.ops.delete(bm, geom=list({g for g in unused}), context="VERTS")

        bmesh.ops.dissolve_limit(bm, angle_limit=common.deg_to_rad([1.0])[0],
                                 verts=bm.verts[:], edges=bm.edges[:])
        bm.to_mesh(mesh)
        mesh.update()
        hull_vertices = len(mesh.vertices)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = source.matrix_world.copy()
    _finish_collision(obj, source, params)

    decimated = False
    if hull_vertices > max_vertices:
        ratio = max(float(max_vertices) / float(hull_vertices), 0.02)
        modifier = obj.modifiers.new(name="HullDecimate", type="DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = ratio
        common.select_only([obj], active=obj)
        try:
            with common.view3d_context():
                bpy.ops.object.modifier_apply(modifier=modifier.name)
            decimated = True
        except RuntimeError:
            obj.modifiers.remove(modifier)

        # Decimation can make the hull slightly concave; rebuild it.
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False)
            bm.to_mesh(obj.data)
            obj.data.update()
        finally:
            bm.free()

    bpy.context.view_layer.update()
    return {
        "created": obj.name,
        "source": source.name,
        "kind": "convex_hull",
        "vertex_count": len(obj.data.vertices),
        "face_count": len(obj.data.polygons),
        "hull_vertices_before_decimation": hull_vertices,
        "decimated": decimated,
        "max_vertices": max_vertices,
        "convention": "UCX_<source>_<nn> (Unreal-style collision naming)",
    }


@action("list_collision_objects")
def list_collision_objects(params):
    collisions = [o for o in bpy.context.scene.objects
                  if o.name.startswith(COLLISION_PREFIX)]
    return {
        "count": len(collisions),
        "objects": [
            {
                "name": o.name,
                "vertex_count": len(o.data.vertices) if o.type == "MESH" else 0,
                "face_count": len(o.data.polygons) if o.type == "MESH" else 0,
                "dimensions": common.rvec(o.dimensions, 4),
            }
            for o in collisions
        ],
    }


# --------------------------------------------------------------------------
# LODs
# --------------------------------------------------------------------------

@action("create_lod")
def create_lod(params):
    """Generate LOD copies by duplicating and decimating.

    The source object is never modified. Copies are named <base>_LOD0,
    <base>_LOD1, ... where LOD0 is the full-resolution duplicate (ratio 1.0).
    """
    source = common.get_mesh_object(params.get("name") or params.get("object"))
    ratios = params.get("ratios") or [1.0, 0.5, 0.25]
    if not isinstance(ratios, list) or not ratios:
        raise BridgeError("'ratios' must be a non-empty list, e.g. "
                          "[1.0, 0.5, 0.25].", "invalid_parameter")
    if len(ratios) > 8:
        raise BridgeError("At most 8 LOD levels.", "invalid_parameter")

    try:
        ratios = [float(v) for v in ratios]
    except (TypeError, ValueError) as exc:
        raise BridgeError("'ratios' must contain numbers.",
                          "invalid_parameter") from exc
    for ratio in ratios:
        if not 0.0 < ratio <= 1.0:
            raise BridgeError("Each ratio must be in (0, 1].",
                              "invalid_parameter")

    base_name = str(params.get("base_name") or source.name)
    if "_LOD" in base_name:
        base_name = base_name.split("_LOD")[0]

    collection_name = params.get("collection")
    x_offset = float(params.get("x_offset", 0.0))
    apply_decimation = common.as_bool(params.get("apply"), True)

    source_triangles = common.triangle_count(source.data)
    created = []

    for level, ratio in enumerate(ratios):
        lod_name = f"{base_name}_LOD{level}"
        if lod_name in bpy.data.objects:
            raise BridgeError(
                f"'{lod_name}' already exists. Delete the old LOD chain or "
                "pass a different base_name.", "object_exists")

        copy = source.copy()
        copy.data = source.data.copy()
        copy.name = lod_name
        copy.data.name = lod_name

        # Start from the source's own modifier stack but drop any old decimate.
        for modifier in [m for m in copy.modifiers if m.type == "DECIMATE"]:
            copy.modifiers.remove(modifier)

        if collection_name:
            common.get_collection(collection_name, create=True).objects.link(copy)
        else:
            for coll in source.users_collection:
                coll.objects.link(copy)
        if not copy.users_collection:
            bpy.context.scene.collection.objects.link(copy)

        if x_offset:
            copy.location = (copy.location[0] + x_offset * level,
                             copy.location[1], copy.location[2])

        decimated = False
        if ratio < 1.0:
            modifier = copy.modifiers.new(name=f"LOD{level}_Decimate",
                                          type="DECIMATE")
            modifier.decimate_type = "COLLAPSE"
            modifier.ratio = ratio
            modifier.use_collapse_triangulate = common.as_bool(
                params.get("triangulate"), False)
            if apply_decimation:
                common.select_only([copy], active=copy)
                try:
                    with common.view3d_context():
                        bpy.ops.object.modifier_apply(modifier=modifier.name)
                    decimated = True
                except RuntimeError as exc:
                    raise BridgeError(
                        f"Could not apply decimation for {lod_name}: {exc}",
                        "operator_failed") from exc
            else:
                decimated = True

        triangles = common.triangle_count(copy.data)
        evaluated = common.evaluated_stats(copy)
        created.append({
            "name": copy.name,
            "level": level,
            "ratio": ratio,
            "triangle_count": triangles,
            "evaluated_triangle_count": (evaluated or {}).get("triangle_count",
                                                              triangles),
            "vertex_count": len(copy.data.vertices),
            "decimation_applied": decimated and apply_decimation,
        })

    bpy.context.view_layer.update()
    return {
        "source": source.name,
        "source_triangle_count": source_triangles,
        "base_name": base_name,
        "lods": created,
        "count": len(created),
        "note": "The source object was not modified.",
    }
