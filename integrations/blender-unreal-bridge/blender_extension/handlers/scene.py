"""Scene inspection actions."""

import bpy

from ..dispatch import action, BridgeError
from . import common


def _collection_tree(collection, depth=0, max_depth=6):
    node = {
        "name": collection.name,
        "object_count": len(collection.objects),
        "objects": [o.name for o in collection.objects],
        "hide_viewport": bool(collection.hide_viewport),
        "hide_render": bool(collection.hide_render),
    }
    if depth < max_depth:
        node["children"] = [
            _collection_tree(child, depth + 1, max_depth)
            for child in collection.children
        ]
    return node


@action("scene_info")
def scene_info(params):
    """Overview of the current scene.

    Keeps the 0.1 response keys ("scene", "objects" with name/type/location) so
    older clients keep working, and adds counts and render settings.
    """
    sc = bpy.context.scene
    objects = list(sc.objects)

    by_type = {}
    for obj in objects:
        by_type[obj.type] = by_type.get(obj.type, 0) + 1

    meshes = [o for o in objects if o.type == "MESH"]
    total_tris = 0
    total_verts = 0
    for obj in meshes:
        total_verts += len(obj.data.vertices)
        total_tris += common.triangle_count(obj.data)

    return {
        "scene": sc.name,
        "objects": [
            {
                "name": obj.name,
                "type": obj.type,
                "location": common.rvec(obj.location, 4),
            }
            for obj in objects
        ],
        "object_count": len(objects),
        "objects_by_type": by_type,
        "mesh_totals": {
            "mesh_count": len(meshes),
            "vertex_count": total_verts,
            "triangle_count": total_tris,
        },
        "active_object": (bpy.context.view_layer.objects.active.name
                          if bpy.context.view_layer.objects.active else None),
        "selected_objects": [o.name for o in bpy.context.selected_objects],
        "active_camera": sc.camera.name if sc.camera else None,
        "collections": [c.name for c in bpy.data.collections],
        "materials": [m.name for m in bpy.data.materials],
        "frame_current": sc.frame_current,
        "unit_system": sc.unit_settings.system,
        "unit_scale": common.r(sc.unit_settings.scale_length, 6),
        "render": {
            "engine": sc.render.engine,
            "resolution_x": sc.render.resolution_x,
            "resolution_y": sc.render.resolution_y,
            "resolution_percentage": sc.render.resolution_percentage,
        },
        "blend_filepath": bpy.data.filepath or None,
        "world_bounds": common.world_bounds(objects),
    }


@action("list_objects")
def list_objects(params):
    """List scene objects, optionally filtered by type or name substring."""
    type_filter = params.get("type")
    name_contains = (params.get("name_contains") or "").lower()
    collection_name = params.get("collection")

    if collection_name:
        source = common.get_collection(collection_name).objects
    else:
        source = bpy.context.scene.objects

    objects = []
    for obj in source:
        if type_filter and obj.type != str(type_filter).upper():
            continue
        if name_contains and name_contains not in obj.name.lower():
            continue
        objects.append(common.object_summary(obj))

    objects.sort(key=lambda o: o["name"])
    return {"count": len(objects), "objects": objects}


@action("get_object")
def get_object(params):
    """Detailed information about one object."""
    obj = common.get_object(params.get("name"))
    return {"object": common.object_detail(
        obj, include_mesh_stats=common.as_bool(params.get("include_mesh_stats"), True))}


@action("get_selected_objects")
def get_selected_objects(params):
    selected = list(bpy.context.selected_objects)
    return {
        "count": len(selected),
        "objects": [common.object_summary(o) for o in selected],
        "active": (bpy.context.view_layer.objects.active.name
                   if bpy.context.view_layer.objects.active else None),
    }


@action("get_active_object")
def get_active_object(params):
    obj = bpy.context.view_layer.objects.active
    if obj is None:
        return {"object": None, "message": "No active object."}
    return {"object": common.object_detail(obj)}


@action("list_collections")
def list_collections(params):
    scene_collection = bpy.context.scene.collection
    return {
        "scene_collection": _collection_tree(scene_collection),
        "collections": [
            {
                "name": c.name,
                "object_count": len(c.objects),
                "hide_viewport": bool(c.hide_viewport),
                "hide_render": bool(c.hide_render),
                "users": c.users,
            }
            for c in bpy.data.collections
        ],
    }


@action("list_materials")
def list_materials(params):
    materials = []
    for mat in bpy.data.materials:
        users = [o.name for o in bpy.data.objects
                 if any(s.material is mat for s in o.material_slots)]
        materials.append({
            "name": mat.name,
            "use_nodes": bool(mat.use_nodes),
            "users": mat.users,
            "objects": users[:20],
            "blend_method": getattr(mat, "blend_method", None),
            "surface_render_method": getattr(mat, "surface_render_method", None),
            "use_backface_culling": bool(getattr(mat, "use_backface_culling", False)),
        })
    return {"count": len(materials), "materials": materials}


@action("list_cameras")
def list_cameras(params):
    cameras = [o for o in bpy.context.scene.objects if o.type == "CAMERA"]
    return {
        "count": len(cameras),
        "active_camera": (bpy.context.scene.camera.name
                          if bpy.context.scene.camera else None),
        "cameras": [
            {
                "name": obj.name,
                "location": common.rvec(obj.location, 4),
                "rotation_euler_degrees": common.rad_to_deg(obj.rotation_euler),
                **common.camera_info(obj),
            }
            for obj in cameras
        ],
    }


@action("list_lights")
def list_lights(params):
    lights = [o for o in bpy.context.scene.objects if o.type == "LIGHT"]
    return {
        "count": len(lights),
        "lights": [
            {
                "name": obj.name,
                "location": common.rvec(obj.location, 4),
                "rotation_euler_degrees": common.rad_to_deg(obj.rotation_euler),
                "visible": common._visible(obj),
                **common.light_info(obj),
            }
            for obj in lights
        ],
    }


@action("list_images")
def list_images(params):
    images = []
    for img in bpy.data.images:
        images.append({
            "name": img.name,
            "filepath": img.filepath or None,
            "abspath": bpy.path.abspath(img.filepath) if img.filepath else None,
            "size": list(img.size),
            "channels": img.channels,
            "depth": img.depth,
            "source": img.source,
            "colorspace": img.colorspace_settings.name,
            "has_data": bool(img.has_data),
            "users": img.users,
            "is_packed": bool(img.packed_file),
        })
    return {"count": len(images), "images": images}


@action("get_mesh_data")
def get_mesh_data(params):
    """Raw mesh arrays. Opt-in only and capped -- do not call for big meshes."""
    obj = common.get_mesh_object(params.get("name"))
    limit = int(params.get("limit", 2000))
    limit = common.clamp(limit, 1, 20000)
    mesh = obj.data

    if len(mesh.vertices) > limit:
        raise BridgeError(
            f"Mesh '{obj.name}' has {len(mesh.vertices)} vertices which exceeds "
            f"the requested limit of {limit}. Raise 'limit' deliberately or use "
            "get_object for statistics instead.",
            "payload_too_large",
            vertex_count=len(mesh.vertices))

    return {
        "name": obj.name,
        "vertices": [common.rvec(v.co, 5) for v in mesh.vertices],
        "edges": [list(e.vertices) for e in mesh.edges],
        "faces": [list(p.vertices) for p in mesh.polygons],
        "vertex_count": len(mesh.vertices),
        "face_count": len(mesh.polygons),
    }
