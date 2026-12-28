"""Transform actions.

All rotation values crossing the bridge are DEGREES (XYZ euler order unless the
object uses another rotation mode, in which case the conversion is handled for
you).
"""

import bpy
import mathutils

from ..dispatch import action, BridgeError
from . import common
from .objects import set_rotation_degrees


def _transform_report(obj):
    return {
        "name": obj.name,
        "location": common.rvec(obj.location, 5),
        "rotation_euler_degrees": common.rad_to_deg(obj.rotation_euler),
        "rotation_mode": obj.rotation_mode,
        "scale": common.rvec(obj.scale, 5),
        "dimensions": common.rvec(obj.dimensions, 5),
    }


@action("set_transform")
def set_transform(params):
    """Set absolute location / rotation (degrees) / scale. Omitted parts are
    left untouched."""
    obj = common.get_object(params.get("name"))
    changed = []

    if params.get("location") is not None:
        obj.location = common.as_vector(params["location"], field="location")
        changed.append("location")
    if params.get("rotation") is not None:
        set_rotation_degrees(obj, common.as_vector(params["rotation"],
                                                    field="rotation"))
        changed.append("rotation")
    if params.get("scale") is not None:
        scale = common.as_vector(params["scale"], (1.0, 1.0, 1.0), "scale")
        if any(abs(s) < 1e-9 for s in scale):
            raise BridgeError("Scale components must be non-zero.",
                              "invalid_parameter")
        obj.scale = scale
        changed.append("scale")

    if not changed:
        raise BridgeError(
            "Nothing to do: provide at least one of location, rotation, scale.",
            "invalid_parameter")

    bpy.context.view_layer.update()
    return {"changed": changed, "transform": _transform_report(obj)}


@action("translate_object")
def translate_object(params):
    """Move an object by a delta (relative). Use set_transform for absolute."""
    obj = common.get_object(params.get("name"))
    delta = common.as_vector(params.get("translation") or params.get("delta"),
                             field="translation")
    local = common.as_bool(params.get("local"), False)

    if local:
        offset = obj.matrix_world.to_3x3() @ mathutils.Vector(delta)
    else:
        offset = mathutils.Vector(delta)

    obj.location = obj.location + offset
    bpy.context.view_layer.update()
    return {"transform": _transform_report(obj),
            "applied_delta": common.rvec(offset, 5)}


@action("rotate_object")
def rotate_object(params):
    """Rotate an object by a delta in DEGREES (added to current rotation)."""
    obj = common.get_object(params.get("name"))
    delta = common.as_vector(params.get("rotation") or params.get("delta"),
                             field="rotation")
    radians = common.deg_to_rad(delta)

    if obj.rotation_mode in ("QUATERNION", "AXIS_ANGLE"):
        extra = mathutils.Euler(radians, "XYZ").to_quaternion()
        current = obj.matrix_basis.to_quaternion()
        combined = extra @ current
        if obj.rotation_mode == "QUATERNION":
            obj.rotation_quaternion = combined
        else:
            axis, angle = combined.to_axis_angle()
            obj.rotation_axis_angle = (angle, axis.x, axis.y, axis.z)
    else:
        obj.rotation_euler = [a + b for a, b in zip(obj.rotation_euler, radians)]

    bpy.context.view_layer.update()
    return {"transform": _transform_report(obj),
            "applied_delta_degrees": [common.r(d) for d in delta]}


@action("scale_object")
def scale_object(params):
    """Scale an object.

    'scale' multiplies the current scale; pass absolute=true to set it.
    """
    obj = common.get_object(params.get("name"))
    factor = common.as_vector(params.get("scale") or params.get("factor"),
                              (1.0, 1.0, 1.0), "scale")
    if any(abs(s) < 1e-9 for s in factor):
        raise BridgeError("Scale components must be non-zero.",
                          "invalid_parameter")

    if common.as_bool(params.get("absolute"), False):
        obj.scale = factor
    else:
        obj.scale = [a * b for a, b in zip(obj.scale, factor)]

    bpy.context.view_layer.update()
    return {"transform": _transform_report(obj)}


@action("apply_transforms")
def apply_transforms(params):
    """Bake transforms into the mesh data (required by most game engines).

    Defaults to applying rotation and scale but NOT location, which is the
    convention for game assets that keep a meaningful origin.
    """
    names = params.get("names") or params.get("objects") or params.get("name")
    objects = common.resolve_target_objects({"objects": names}, "objects")

    location = common.as_bool(params.get("location"), False)
    rotation = common.as_bool(params.get("rotation"), True)
    scale = common.as_bool(params.get("scale"), True)

    if not (location or rotation or scale):
        raise BridgeError("Nothing selected to apply.", "invalid_parameter")

    shared = [o.name for o in objects
              if o.data is not None and o.data.users > 1]
    if shared and not common.as_bool(params.get("force_multi_user"), False):
        raise BridgeError(
            "These objects share mesh data with others, so applying the "
            f"transform would affect them too: {shared}. Pass "
            "force_multi_user=true to make the data single-user first.",
            "multi_user_data", objects=shared)

    for obj in objects:
        if obj.data is not None and obj.data.users > 1:
            obj.data = obj.data.copy()

    common.select_only(objects, active=objects[0])
    try:
        with common.view3d_context():
            bpy.ops.object.transform_apply(location=location, rotation=rotation,
                                           scale=scale)
    except RuntimeError as exc:
        raise BridgeError(f"Could not apply transforms: {exc}",
                          "operator_failed") from exc

    bpy.context.view_layer.update()
    return {
        "applied": {"location": location, "rotation": rotation, "scale": scale},
        "objects": [_transform_report(o) for o in objects],
    }


@action("set_origin")
def set_origin(params):
    """Move an object's origin. Game assets usually want ORIGIN_GEOMETRY or a
    world position such as the base of the mesh."""
    obj = common.get_object(params.get("name"))
    mode = str(params.get("mode", "ORIGIN_GEOMETRY")).upper()

    valid = {"ORIGIN_GEOMETRY", "ORIGIN_CENTER_OF_MASS",
             "ORIGIN_CENTER_OF_VOLUME", "ORIGIN_CURSOR", "GEOMETRY_ORIGIN"}
    if mode not in valid and mode != "BASE":
        raise BridgeError(f"mode must be one of {sorted(valid)} or 'BASE'.",
                          "invalid_parameter")

    common.select_only([obj], active=obj)
    cursor = bpy.context.scene.cursor
    saved = cursor.location.copy()

    try:
        if mode == "BASE":
            # Origin at the centre of the footprint, on the lowest Z.
            min_v, max_v = common.bounds_vectors([obj])
            cursor.location = mathutils.Vector(
                ((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, min_v.z))
            with common.view3d_context():
                bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        else:
            with common.view3d_context():
                bpy.ops.object.origin_set(type=mode)
    except RuntimeError as exc:
        raise BridgeError(f"Could not set origin: {exc}", "operator_failed") from exc
    finally:
        cursor.location = saved

    bpy.context.view_layer.update()
    return {"transform": _transform_report(obj), "mode": mode}


@action("look_at")
def look_at(params):
    """Aim any object (typically a camera or spot light) at a point or object.

    Cameras and lights point down their local -Z axis; this computes the
    rotation that makes -Z face the target with +Y kept as up.
    """
    obj = common.get_object(params.get("name") or params.get("object"))

    target_name = params.get("target_object")
    if target_name:
        target_obj = common.get_object(target_name)
        bounds = common.world_bounds([target_obj])
        target = mathutils.Vector(bounds["center"]) if bounds else \
            target_obj.matrix_world.translation.copy()
    elif params.get("target") is not None:
        target = mathutils.Vector(common.as_vector(params["target"],
                                                    field="target"))
    else:
        raise BridgeError("Provide 'target' [x,y,z] or 'target_object'.",
                          "invalid_parameter")

    bpy.context.view_layer.update()
    direction = target - obj.matrix_world.translation
    if direction.length < 1e-6:
        raise BridgeError("Object is already at the target position.",
                          "invalid_parameter")

    rotation = direction.to_track_quat("-Z", "Y")
    if obj.rotation_mode == "QUATERNION":
        obj.rotation_quaternion = rotation
    elif obj.rotation_mode == "AXIS_ANGLE":
        axis, angle = rotation.to_axis_angle()
        obj.rotation_axis_angle = (angle, axis.x, axis.y, axis.z)
    else:
        obj.rotation_euler = rotation.to_euler(obj.rotation_mode)

    bpy.context.view_layer.update()
    return {
        "transform": _transform_report(obj),
        "target": common.rvec(target, 4),
        "distance": common.r(direction.length, 4),
    }
