"""Object creation, deletion and organisation."""

import bpy
import mathutils

from ..dispatch import action, BridgeError
from . import common

# Primitive name -> (bpy.ops function, extra kwargs the operator accepts)
PRIMITIVES = {
    "cube": ("primitive_cube_add", {"size": 2.0}),
    "plane": ("primitive_plane_add", {"size": 2.0}),
    "sphere": ("primitive_uv_sphere_add", {"radius": 1.0, "segments": 32,
                                           "ring_count": 16}),
    "uv_sphere": ("primitive_uv_sphere_add", {"radius": 1.0, "segments": 32,
                                              "ring_count": 16}),
    "ico_sphere": ("primitive_ico_sphere_add", {"radius": 1.0, "subdivisions": 2}),
    "cylinder": ("primitive_cylinder_add", {"radius": 1.0, "depth": 2.0,
                                            "vertices": 32}),
    "cone": ("primitive_cone_add", {"radius1": 1.0, "radius2": 0.0, "depth": 2.0,
                                    "vertices": 32}),
    "torus": ("primitive_torus_add", {"major_radius": 1.0, "minor_radius": 0.25,
                                      "major_segments": 48, "minor_segments": 12}),
    "monkey": ("primitive_monkey_add", {"size": 2.0}),
    "circle": ("primitive_circle_add", {"radius": 1.0, "vertices": 32}),
    "grid": ("primitive_grid_add", {"size": 2.0, "x_subdivisions": 10,
                                    "y_subdivisions": 10}),
}

# Parameters a caller may tune per primitive, mapped to operator keywords.
TUNABLE = {
    "radius", "size", "depth", "vertices", "segments", "ring_count",
    "subdivisions", "radius1", "radius2", "major_radius", "minor_radius",
    "major_segments", "minor_segments", "x_subdivisions", "y_subdivisions",
}


def set_rotation_degrees(obj, degrees):
    """Set rotation from degrees, honouring the object's rotation mode."""
    radians = common.deg_to_rad(degrees)
    if obj.rotation_mode == "QUATERNION":
        obj.rotation_quaternion = mathutils.Euler(radians, "XYZ").to_quaternion()
    elif obj.rotation_mode == "AXIS_ANGLE":
        quat = mathutils.Euler(radians, "XYZ").to_quaternion()
        axis, angle = quat.to_axis_angle()
        obj.rotation_axis_angle = (angle, axis.x, axis.y, axis.z)
    else:
        obj.rotation_euler = radians


@action("create_primitive")
def create_primitive(params):
    """Add a primitive mesh object.

    Location/rotation/scale are applied to the object transform; rotation is in
    degrees. Primitive specific options (radius, depth, segments, ...) are
    passed through when the operator supports them.
    """
    kind = str(params.get("primitive") or params.get("type") or "cube").lower()
    if kind not in PRIMITIVES:
        raise BridgeError(
            f"Unknown primitive '{kind}'. Supported: {sorted(PRIMITIVES)}",
            "invalid_parameter")

    op_name, defaults = PRIMITIVES[kind]
    kwargs = dict(defaults)
    for key in TUNABLE:
        if key in kwargs and params.get(key) is not None:
            value = params[key]
            kwargs[key] = int(value) if isinstance(kwargs[key], int) else float(value)

    common.ensure_object_mode()
    location = common.as_vector(params.get("location"), field="location")

    operator = getattr(bpy.ops.mesh, op_name)
    operator(location=location, **kwargs)

    obj = bpy.context.view_layer.objects.active
    if obj is None:
        raise BridgeError("Blender did not return a new object.", "creation_failed")

    requested_name = params.get("name")
    if requested_name:
        obj.name = str(requested_name)
        if obj.data:
            obj.data.name = obj.name

    if params.get("rotation") is not None:
        set_rotation_degrees(obj, common.as_vector(params["rotation"],
                                                   field="rotation"))
    if params.get("scale") is not None:
        obj.scale = common.as_vector(params["scale"], (1.0, 1.0, 1.0), "scale")

    if params.get("collection"):
        common.link_object(obj, params["collection"])

    if common.as_bool(params.get("shade_smooth"), False) and obj.type == "MESH":
        obj.data.shade_smooth()

    bpy.context.view_layer.update()
    return {"object": common.object_detail(obj), "created": obj.name}


@action("create_cube")
def create_cube(params):
    """Back-compatible cube creation (bridge 0.1 action).

    Returns the original {name, location} keys plus the full object record.
    """
    name = params.get("name", "AI_Cube")
    location = common.as_vector(params.get("location"), field="location")
    result = create_primitive({
        "primitive": "cube",
        "name": name,
        "location": location,
        "size": params.get("size"),
    })
    obj = common.get_object(result["created"])
    return {
        "name": obj.name,
        "location": common.rvec(obj.location, 4),
        "object": result["object"],
    }


@action("create_empty")
def create_empty(params):
    """Create an Empty, useful as a pivot, parent or modifier offset target."""
    common.ensure_object_mode()
    display = str(params.get("display_type", "PLAIN_AXES")).upper()
    name = params.get("name") or "Empty"
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = display
    empty.empty_display_size = float(params.get("display_size", 1.0))
    empty.location = common.as_vector(params.get("location"), field="location")
    if params.get("rotation") is not None:
        set_rotation_degrees(empty, common.as_vector(params["rotation"],
                                                      field="rotation"))
    common.link_object(empty, params.get("collection"))
    return {"object": common.object_detail(empty), "created": empty.name}


@action("delete_object")
def delete_object(params):
    obj = common.get_object(params.get("name"))
    return _delete([obj], common.as_bool(params.get("delete_children"), False))


@action("delete_objects")
def delete_objects(params):
    names = params.get("names") or params.get("objects")
    if not names:
        raise BridgeError("'names' is required.", "invalid_parameter")
    objects = common.get_objects(names)
    return _delete(objects, common.as_bool(params.get("delete_children"), False))


def _delete(objects, include_children=False):
    common.ensure_object_mode()
    targets = {}
    for obj in objects:
        targets[obj.name] = obj
        if include_children:
            for child in obj.children_recursive:
                targets[child.name] = child

    deleted = sorted(targets)
    orphan_candidates = [obj.data for obj in targets.values()
                         if obj.data is not None]

    for obj in list(targets.values()):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Free now-unused mesh/light/camera data, but only after the depsgraph has
    # dropped its evaluated copies -- removing an ID it still references is a
    # hard crash, not an exception.
    freed = common.remove_orphan_data(orphan_candidates)

    return {"deleted": deleted, "count": len(deleted), "freed_data": freed}


@action("duplicate_object")
def duplicate_object(params):
    """Duplicate an object. Linked duplicates share mesh data."""
    obj = common.get_object(params.get("name"))
    linked = common.as_bool(params.get("linked"), False)

    new_obj = obj.copy()
    if obj.data is not None and not linked:
        new_obj.data = obj.data.copy()

    requested = params.get("new_name")
    if requested:
        new_obj.name = str(requested)
        if new_obj.data is not None and not linked:
            new_obj.data.name = new_obj.name

    collection_name = params.get("collection")
    if collection_name:
        common.get_collection(collection_name, create=True).objects.link(new_obj)
    else:
        for coll in obj.users_collection:
            coll.objects.link(new_obj)

    if params.get("location") is not None:
        new_obj.location = common.as_vector(params["location"], field="location")
    if params.get("offset") is not None:
        offset = common.as_vector(params["offset"], field="offset")
        new_obj.location = [a + b for a, b in zip(new_obj.location, offset)]
    if params.get("rotation") is not None:
        set_rotation_degrees(new_obj, common.as_vector(params["rotation"],
                                                        field="rotation"))
    if params.get("scale") is not None:
        new_obj.scale = common.as_vector(params["scale"], (1, 1, 1), "scale")

    bpy.context.view_layer.update()
    return {"object": common.object_detail(new_obj),
            "created": new_obj.name,
            "source": obj.name,
            "linked": linked}


@action("rename_object")
def rename_object(params):
    obj = common.get_object(params.get("name"))
    new_name = params.get("new_name")
    if not new_name:
        raise BridgeError("'new_name' is required.", "invalid_parameter")
    old = obj.name
    obj.name = str(new_name)
    if common.as_bool(params.get("rename_data"), True) and obj.data is not None:
        if obj.data.users == 1:
            obj.data.name = obj.name
    return {"old_name": old, "new_name": obj.name}


@action("set_active_object")
def set_active_object(params):
    obj = common.get_object(params.get("name"))
    common.ensure_object_mode()
    try:
        bpy.context.view_layer.objects.active = obj
    except Exception as exc:
        raise BridgeError(f"Could not activate '{obj.name}': {exc}",
                          "activation_failed") from exc
    if common.as_bool(params.get("select"), True):
        try:
            obj.select_set(True)
        except Exception:
            pass
    return {"active": obj.name}


@action("select_objects")
def select_objects(params):
    """Replace or extend the selection."""
    names = params.get("names") or params.get("objects") or []
    if isinstance(names, str):
        names = [names]
    extend = common.as_bool(params.get("extend"), False)
    common.ensure_object_mode()

    if not extend:
        common.deselect_all()

    selected = []
    for name in names:
        obj = common.get_object(name)
        try:
            obj.select_set(True)
            selected.append(obj.name)
        except RuntimeError as exc:
            raise BridgeError(
                f"'{obj.name}' cannot be selected (not in the active view "
                f"layer): {exc}", "object_not_selectable") from exc

    active = params.get("active") or (selected[0] if selected else None)
    if active:
        bpy.context.view_layer.objects.active = common.get_object(active)

    return {"selected": [o.name for o in bpy.context.selected_objects],
            "active": (bpy.context.view_layer.objects.active.name
                       if bpy.context.view_layer.objects.active else None)}


@action("deselect_all")
def deselect_all_handler(params):
    common.ensure_object_mode()
    common.deselect_all()
    return {"selected": []}


@action("hide_object")
def hide_object(params):
    obj = common.get_object(params.get("name"))
    viewport = common.as_bool(params.get("viewport"), True)
    render = common.as_bool(params.get("render"), False)
    if viewport:
        try:
            obj.hide_set(True)
        except Exception:
            obj.hide_viewport = True
    if render:
        obj.hide_render = True
    return {"name": obj.name, "hidden_viewport": True if viewport else
            bool(obj.hide_viewport), "hide_render": bool(obj.hide_render)}


@action("show_object")
def show_object(params):
    obj = common.get_object(params.get("name"))
    try:
        obj.hide_set(False)
    except Exception:
        pass
    obj.hide_viewport = False
    if common.as_bool(params.get("render"), True):
        obj.hide_render = False
    return {"name": obj.name, "visible": common._visible(obj),
            "hide_render": bool(obj.hide_render)}


@action("move_to_collection")
def move_to_collection(params):
    names = params.get("names") or params.get("objects") or params.get("name")
    if isinstance(names, str):
        names = [names]
    if not names:
        raise BridgeError("'names' is required.", "invalid_parameter")
    collection_name = params.get("collection")
    if not collection_name:
        raise BridgeError("'collection' is required.", "invalid_parameter")

    target = common.get_collection(
        collection_name, create=common.as_bool(params.get("create"), True))

    moved = []
    for name in names:
        obj = common.get_object(name)
        for coll in list(obj.users_collection):
            coll.objects.unlink(obj)
        target.objects.link(obj)
        moved.append(obj.name)

    return {"moved": moved, "collection": target.name}


@action("create_collection")
def create_collection(params):
    name = params.get("name")
    if not name:
        raise BridgeError("'name' is required.", "invalid_parameter")
    if name in bpy.data.collections:
        return {"collection": name, "created": False}
    coll = bpy.data.collections.new(name)
    parent_name = params.get("parent")
    parent = (common.get_collection(parent_name) if parent_name
              else bpy.context.scene.collection)
    parent.children.link(coll)
    return {"collection": coll.name, "created": True, "parent": parent.name}


@action("set_parent")
def set_parent(params):
    """Parent objects, keeping their current world transform."""
    child = common.get_object(params.get("child") or params.get("name"))
    parent_name = params.get("parent")

    if not parent_name:
        world = child.matrix_world.copy()
        child.parent = None
        child.matrix_world = world
        return {"child": child.name, "parent": None}

    parent = common.get_object(parent_name)
    if parent is child:
        raise BridgeError("An object cannot parent itself.", "invalid_parameter")

    world = child.matrix_world.copy()
    child.parent = parent
    if common.as_bool(params.get("keep_transform"), True):
        child.matrix_parent_inverse = parent.matrix_world.inverted()
        child.matrix_world = world
    return {"child": child.name, "parent": parent.name}
