"""Shared helpers for bridge handlers.

Conventions used across every handler:
* Angles crossing the wire are DEGREES. Conversion to radians happens here.
* Colors are [r, g, b] or [r, g, b, a] floats in 0..1 (linear).
* Objects are addressed by name; a missing name is a clean BridgeError, never
  a traceback.
"""

import contextlib
import math

import bpy
import mathutils

from ..dispatch import BridgeError

FLOAT_PRECISION = 6


# --------------------------------------------------------------------------
# Numbers and vectors
# --------------------------------------------------------------------------

def r(value, precision=FLOAT_PRECISION):
    try:
        return round(float(value), precision)
    except Exception:
        return value


def rvec(vector, precision=FLOAT_PRECISION):
    return [r(v, precision) for v in vector]


def as_vector(value, default=(0.0, 0.0, 0.0), field="vector"):
    """Coerce client input into a 3 component float list."""
    if value is None:
        return list(default)
    if isinstance(value, (int, float)):
        return [float(value)] * 3
    if isinstance(value, dict):
        return [float(value.get("x", default[0])),
                float(value.get("y", default[1])),
                float(value.get("z", default[2]))]
    if isinstance(value, (list, tuple)):
        if len(value) != 3:
            raise BridgeError(
                f"'{field}' must have exactly 3 components, got {len(value)}.",
                "invalid_parameter")
        try:
            return [float(v) for v in value]
        except (TypeError, ValueError) as exc:
            raise BridgeError(f"'{field}' must contain numbers: {exc}",
                              "invalid_parameter") from exc
    raise BridgeError(f"'{field}' must be a list of 3 numbers.",
                      "invalid_parameter")


def as_color(value, default=(0.8, 0.8, 0.8, 1.0), field="color", components=4):
    if value is None:
        return list(default)[:components]
    if isinstance(value, (list, tuple)):
        vals = [float(v) for v in value]
        if len(vals) == 3 and components == 4:
            vals.append(1.0)
        elif len(vals) == 4 and components == 3:
            vals = vals[:3]
        if len(vals) != components:
            raise BridgeError(
                f"'{field}' must have 3 or 4 components.", "invalid_parameter")
        return vals
    raise BridgeError(f"'{field}' must be a list of floats.", "invalid_parameter")


def deg_to_rad(values):
    return [math.radians(float(v)) for v in values]


def rad_to_deg(values):
    return [r(math.degrees(float(v))) for v in values]


def as_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)


def clamp(value, low, high):
    return max(low, min(high, value))


# --------------------------------------------------------------------------
# Lookups
# --------------------------------------------------------------------------

def get_object(name, expected_type=None):
    if not name:
        raise BridgeError("An object name is required.", "invalid_parameter")
    obj = bpy.data.objects.get(name)
    if obj is None:
        near = [o.name for o in bpy.data.objects
                if name.lower() in o.name.lower()][:5]
        raise BridgeError(
            f"No object named '{name}'.", "object_not_found",
            suggestions=near)
    if expected_type and obj.type != expected_type:
        raise BridgeError(
            f"Object '{name}' is of type {obj.type}, expected {expected_type}.",
            "wrong_object_type")
    return obj


def get_mesh_object(name):
    return get_object(name, expected_type="MESH")


def get_objects(names, expected_type=None):
    if isinstance(names, str):
        names = [names]
    if not names:
        raise BridgeError("At least one object name is required.",
                          "invalid_parameter")
    return [get_object(n, expected_type) for n in names]


def get_material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        raise BridgeError(f"No material named '{name}'.", "material_not_found")
    return mat


def get_collection(name, create=False):
    coll = bpy.data.collections.get(name)
    if coll is None:
        if not create:
            raise BridgeError(f"No collection named '{name}'.",
                              "collection_not_found")
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def scene():
    return bpy.context.scene


def view_layer():
    return bpy.context.view_layer


# --------------------------------------------------------------------------
# Selection / mode / context
# --------------------------------------------------------------------------

def ensure_object_mode():
    """Leave edit/sculpt/pose mode if we are in one. Safe from a timer."""
    obj = bpy.context.view_layer.objects.active
    if obj is None:
        return
    mode = getattr(obj, "mode", "OBJECT")
    if mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass


def deselect_all():
    for obj in bpy.context.view_layer.objects:
        try:
            obj.select_set(False)
        except Exception:
            pass


def select_only(objects, active=None):
    """Select exactly `objects` and make `active` (or the first) active."""
    ensure_object_mode()
    deselect_all()
    selected = []
    for obj in objects:
        try:
            obj.select_set(True)
            selected.append(obj)
        except RuntimeError as exc:
            raise BridgeError(
                f"Object '{obj.name}' is not in the active view layer "
                f"(hidden collection?): {exc}", "object_not_selectable") from exc
    target = active or (selected[0] if selected else None)
    if target is not None:
        bpy.context.view_layer.objects.active = target
    return selected


def find_area(area_type="VIEW_3D"):
    try:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == area_type:
                    for region in area.regions:
                        if region.type == "WINDOW":
                            return window, area, region
    except Exception:
        pass
    return None, None, None


@contextlib.contextmanager
def view3d_context():
    """Temporarily override the context with a real 3D viewport.

    Many operators (UV tools, undo, viewport helpers) refuse to poll from a
    timer callback because there is no area. If Blender is running headless or
    has no 3D view, we yield without an override and the caller's operator may
    still fail -- which surfaces as a clean error rather than a crash.
    """
    window, area, region = find_area("VIEW_3D")
    if area is None:
        yield False
        return
    override = {
        "window": window,
        "screen": window.screen,
        "area": area,
        "region": region,
        "scene": bpy.context.scene,
        "view_layer": bpy.context.view_layer,
    }
    with bpy.context.temp_override(**override):
        yield True


@contextlib.contextmanager
def edit_mode(obj):
    """Enter edit mode on one object and guarantee a return to object mode."""
    select_only([obj], active=obj)
    entered = False
    try:
        with view3d_context():
            bpy.ops.object.mode_set(mode="EDIT")
        entered = obj.mode == "EDIT"
        if not entered:
            raise BridgeError(
                f"Could not enter Edit Mode on '{obj.name}'.", "mode_error")
        yield
    finally:
        if entered:
            try:
                with view3d_context():
                    bpy.ops.object.mode_set(mode="OBJECT")
            except Exception:
                pass


def refresh():
    """Flush pending depsgraph updates immediately.

    Call this between removing objects and removing the datablocks they used:
    the graph must drop its evaluated copies before the source IDs disappear.
    """
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass


def remove_orphan_data(datablocks):
    """Free mesh/light/camera/curve data that no object uses any more.

    The depsgraph is flushed first so no evaluated copy still points at them.
    """
    refresh()
    removed = []
    collections = (bpy.data.meshes, bpy.data.lights, bpy.data.cameras,
                   bpy.data.curves, bpy.data.metaballs)
    for data in datablocks:
        if data is None:
            continue
        try:
            if data.users != 0:
                continue
            for collection in collections:
                try:
                    if data.name in collection and collection[data.name] is data:
                        collection.remove(data)
                        removed.append(data.name)
                        break
                except Exception:
                    continue
        except ReferenceError:
            continue
    refresh()
    return removed


def has_window():
    """True when Blender has a real window, which undo/redo require.

    Stepping the undo stack without one does not merely fail: in a background
    session it can take Blender down, so callers must check first.
    """
    if bpy.app.background:
        return False
    try:
        return bool(bpy.context.window_manager.windows)
    except Exception:
        return False


def push_undo(message):
    """Create an undo step. Best effort -- undo needs a window context."""
    try:
        with view3d_context():
            bpy.ops.ed.undo_push(message=str(message)[:64])
        return True
    except Exception:
        try:
            bpy.ops.ed.undo_push(message=str(message)[:64])
            return True
        except Exception:
            return False


# --------------------------------------------------------------------------
# Collections / linking
# --------------------------------------------------------------------------

def link_object(obj, collection_name=None):
    """Link a newly created object into the scene (or a named collection)."""
    if collection_name:
        target = get_collection(collection_name, create=True)
    else:
        target = bpy.context.collection or bpy.context.scene.collection
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    target.objects.link(obj)
    return target


def unique_name(base, existing=None):
    """Return a name not already used by an object in the blend file."""
    pool = existing if existing is not None else bpy.data.objects
    if base not in pool:
        return base
    index = 1
    while f"{base}.{index:03d}" in pool:
        index += 1
    return f"{base}.{index:03d}"


# --------------------------------------------------------------------------
# Geometry statistics
# --------------------------------------------------------------------------

def triangle_count(mesh):
    """Triangles the mesh would produce, without building loop triangles."""
    total = 0
    for polygon in mesh.polygons:
        n = polygon.loop_total
        if n >= 3:
            total += n - 2
    return total


def mesh_stats(obj, include_modifiers=True):
    """Geometry statistics for a mesh object (base mesh, not evaluated)."""
    mesh = obj.data
    stats = {
        "vertex_count": len(mesh.vertices),
        "edge_count": len(mesh.edges),
        "face_count": len(mesh.polygons),
        "triangle_count": triangle_count(mesh),
        "uv_layers": [layer.name for layer in mesh.uv_layers],
        "color_attributes": [a.name for a in mesh.color_attributes],
        "materials": [m.name if m else None for m in mesh.materials],
        "is_shade_smooth": bool(
            mesh.polygons and mesh.polygons[0].use_smooth),
    }
    if include_modifiers:
        stats["modifiers"] = [modifier_info(m) for m in obj.modifiers]
        stats["evaluated"] = evaluated_stats(obj)
    return stats


def evaluated_stats(obj):
    """Statistics after modifiers, as the renderer/exporter would see them.

    Reads the depsgraph's evaluated mesh directly. Do NOT use
    evaluated_object.to_mesh() here: to_mesh_clear() can free the mesh the
    depsgraph itself owns, which later crashes Blender inside
    deg_update_eval_copy_datablock.
    """
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.data
        if not isinstance(mesh, bpy.types.Mesh):
            return None
        return {
            "vertex_count": len(mesh.vertices),
            "face_count": len(mesh.polygons),
            "triangle_count": triangle_count(mesh),
        }
    except Exception:
        return None


MODIFIER_SUMMARY_PROPS = {
    "BEVEL": ("width", "segments", "limit_method", "angle_limit", "profile",
              "harden_normals", "offset_type"),
    "SUBSURF": ("levels", "render_levels", "subdivision_type", "use_limit_surface"),
    "MIRROR": ("use_axis", "use_clip", "use_mirror_merge", "merge_threshold",
               "use_bisect_axis"),
    "SOLIDIFY": ("thickness", "offset", "use_even_offset", "use_rim",
                 "use_rim_only", "solidify_mode"),
    "ARRAY": ("count", "fit_type", "use_relative_offset",
              "relative_offset_displace", "use_constant_offset",
              "constant_offset_displace", "use_merge_vertices"),
    "BOOLEAN": ("operation", "solver", "operand_type", "use_self",
                "use_hole_tolerant"),
    "DECIMATE": ("decimate_type", "ratio", "use_collapse_triangulate",
                 "angle_limit", "iterations", "face_count"),
    "WEIGHTED_NORMAL": ("mode", "weight", "keep_sharp", "thresh",
                        "use_face_influence"),
    "TRIANGULATE": ("quad_method", "ngon_method", "min_vertices"),
    "WELD": ("mode", "merge_threshold"),
}

ANGLE_PROPS = {"angle_limit", "spot_size", "spot_blend", "angle", "thresh_angle"}


def modifier_info(modifier):
    info = {
        "name": modifier.name,
        "type": modifier.type,
        "show_viewport": modifier.show_viewport,
        "show_render": modifier.show_render,
    }
    settings = {}
    for prop in MODIFIER_SUMMARY_PROPS.get(modifier.type, ()):
        if not hasattr(modifier, prop):
            continue
        value = getattr(modifier, prop)
        settings[prop] = _serialize_prop(prop, value)
    # Pointer targets are useful to the agent (boolean operand, array offset).
    for prop in ("object", "offset_object", "mirror_object", "collection",
                 "start_cap", "end_cap"):
        if hasattr(modifier, prop):
            target = getattr(modifier, prop)
            if target is not None:
                settings[prop] = target.name
    if settings:
        info["settings"] = settings
    return info


def _serialize_prop(name, value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        if name in ANGLE_PROPS:
            return r(math.degrees(value))
        return r(value)
    if isinstance(value, (mathutils.Vector, mathutils.Euler)):
        return rvec(value)
    try:
        return [bool(v) if isinstance(v, bool) else r(v) for v in value]
    except TypeError:
        return str(value)


# --------------------------------------------------------------------------
# Object serialisation
# --------------------------------------------------------------------------

def material_slot_info(obj):
    slots = []
    for index, slot in enumerate(obj.material_slots):
        slots.append({
            "index": index,
            "material": slot.material.name if slot.material else None,
            "link": slot.link,
        })
    return slots


def object_summary(obj):
    """Compact object record, suitable for listings."""
    return {
        "name": obj.name,
        "type": obj.type,
        "location": rvec(obj.location, 4),
        "dimensions": rvec(obj.dimensions, 4),
        "visible": _visible(obj),
        "collections": [c.name for c in obj.users_collection],
    }


def _visible(obj):
    try:
        return bool(obj.visible_get())
    except Exception:
        return not obj.hide_viewport


def object_detail(obj, include_mesh_stats=True):
    """Full object record as returned by get_object()."""
    data = {
        "name": obj.name,
        "type": obj.type,
        "location": rvec(obj.location, 4),
        "rotation_euler_degrees": rad_to_deg(obj.rotation_euler),
        "rotation_mode": obj.rotation_mode,
        "scale": rvec(obj.scale, 4),
        "dimensions": rvec(obj.dimensions, 4),
        "visible": _visible(obj),
        "hide_viewport": bool(obj.hide_viewport),
        "hide_render": bool(obj.hide_render),
        "select": bool(obj.select_get()) if _selectable(obj) else False,
        "collections": [c.name for c in obj.users_collection],
        "parent": obj.parent.name if obj.parent else None,
        "children": [c.name for c in obj.children],
        "material_slots": material_slot_info(obj),
        "data_name": obj.data.name if obj.data else None,
    }
    bounds = world_bounds([obj])
    if bounds:
        data["world_bounds"] = bounds

    if obj.type == "MESH" and include_mesh_stats:
        data["mesh"] = mesh_stats(obj)
    elif obj.type == "CAMERA":
        data["camera"] = camera_info(obj)
    elif obj.type == "LIGHT":
        data["light"] = light_info(obj)
    elif obj.type == "EMPTY":
        data["empty_display_type"] = obj.empty_display_type
    return data


def _selectable(obj):
    try:
        obj.select_get()
        return True
    except Exception:
        return False


def camera_info(obj):
    cam = obj.data
    info = {
        "type": cam.type,
        "lens_mm": r(cam.lens, 3),
        "sensor_width_mm": r(cam.sensor_width, 3),
        "sensor_height_mm": r(cam.sensor_height, 3),
        "sensor_fit": cam.sensor_fit,
        "fov_degrees": r(math.degrees(cam.angle), 3),
        "clip_start": r(cam.clip_start, 4),
        "clip_end": r(cam.clip_end, 4),
        "shift": [r(cam.shift_x, 4), r(cam.shift_y, 4)],
        "is_scene_camera": bpy.context.scene.camera is obj,
    }
    if cam.type == "ORTHO":
        info["ortho_scale"] = r(cam.ortho_scale, 4)
    try:
        info["dof_enabled"] = bool(cam.dof.use_dof)
        if cam.dof.use_dof:
            info["dof_focus_distance"] = r(cam.dof.focus_distance, 4)
            info["dof_fstop"] = r(cam.dof.aperture_fstop, 4)
    except Exception:
        pass
    return info


def light_info(obj):
    light = obj.data
    info = {
        "light_type": light.type,
        "energy": r(light.energy, 3),
        "color": rvec(light.color, 4),
        "use_shadow": bool(getattr(light, "use_shadow", True)),
        "diffuse_factor": r(light.diffuse_factor, 3),
        "specular_factor": r(light.specular_factor, 3),
    }
    if light.type in ("POINT", "SPOT"):
        info["shadow_soft_size"] = r(light.shadow_soft_size, 4)
    if light.type == "SPOT":
        info["spot_size_degrees"] = r(math.degrees(light.spot_size), 3)
        info["spot_blend"] = r(light.spot_blend, 3)
    if light.type == "SUN":
        info["angle_degrees"] = r(math.degrees(light.angle), 3)
    if light.type == "AREA":
        info["shape"] = light.shape
        info["size"] = r(light.size, 4)
        info["size_y"] = r(light.size_y, 4)
    return info


# --------------------------------------------------------------------------
# Bounds
# --------------------------------------------------------------------------

def object_world_corners(obj):
    matrix = obj.matrix_world
    return [matrix @ mathutils.Vector(corner) for corner in obj.bound_box]


def world_bounds(objects):
    """Axis aligned world-space bounds over a list of objects."""
    corners = []
    for obj in objects:
        if obj.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "GPENCIL",
                        "GREASEPENCIL", "VOLUME"):
            corners.extend(object_world_corners(obj))
        else:
            corners.append(obj.matrix_world.translation.copy())
    if not corners:
        return None

    min_v = mathutils.Vector((min(c.x for c in corners),
                              min(c.y for c in corners),
                              min(c.z for c in corners)))
    max_v = mathutils.Vector((max(c.x for c in corners),
                              max(c.y for c in corners),
                              max(c.z for c in corners)))
    center = (min_v + max_v) * 0.5
    size = max_v - min_v
    return {
        "min": rvec(min_v, 4),
        "max": rvec(max_v, 4),
        "center": rvec(center, 4),
        "dimensions": rvec(size, 4),
        "radius": r(max(size.length * 0.5, 1e-6), 4),
    }


def bounds_vectors(objects):
    """Same as world_bounds but returns mathutils vectors for internal math."""
    corners = []
    for obj in objects:
        if obj.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME"):
            corners.extend(object_world_corners(obj))
        else:
            corners.append(obj.matrix_world.translation.copy())
    if not corners:
        return None, None
    min_v = mathutils.Vector((min(c.x for c in corners),
                              min(c.y for c in corners),
                              min(c.z for c in corners)))
    max_v = mathutils.Vector((max(c.x for c in corners),
                              max(c.y for c in corners),
                              max(c.z for c in corners)))
    return min_v, max_v


def resolve_target_objects(params, key="objects", default_to_selection=True):
    """Resolve an object list parameter, falling back to the selection."""
    names = params.get(key)
    if isinstance(names, str):
        names = [names]
    if names:
        return get_objects(names)
    if default_to_selection:
        selected = [o for o in bpy.context.selected_objects]
        if selected:
            return selected
        raise BridgeError(
            f"No objects given in '{key}' and nothing is selected.",
            "no_target_objects")
    raise BridgeError(f"'{key}' is required.", "invalid_parameter")
