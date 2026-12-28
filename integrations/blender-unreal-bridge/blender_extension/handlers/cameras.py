"""Camera actions, including automatic framing.

Framing is computed analytically from the render aspect ratio and the camera's
field of view rather than relying on view3d.camera_to_view_selected, which needs
a real viewport and only frames the *visible* selection. The maths here works
identically whether or not Blender has a 3D view open.
"""

import math

import bpy
import mathutils

from ..dispatch import action, BridgeError
from . import common
from .objects import set_rotation_degrees

PREVIEW_CAMERA_NAME = "AI_PreviewCam"

# Named viewing directions (unit vectors pointing FROM the subject TO the camera).
DIRECTIONS = {
    "front": (0.0, -1.0, 0.0),
    "back": (0.0, 1.0, 0.0),
    "left": (-1.0, 0.0, 0.0),
    "right": (1.0, 0.0, 0.0),
    "top": (0.0, 0.0, 1.0),
    "bottom": (0.0, 0.0, -1.0),
    "three_quarter": (1.0, -1.0, 0.65),
    "three_quarter_left": (-1.0, -1.0, 0.65),
    "hero": (1.2, -1.0, 0.45),
    "iso": (1.0, -1.0, 1.0),
    "low": (1.0, -1.0, 0.15),
}


def _camera_object(name=None, required=True):
    if name:
        return common.get_object(name, expected_type="CAMERA")
    camera = bpy.context.scene.camera
    if camera is None:
        if required:
            raise BridgeError(
                "The scene has no active camera. Create one with "
                "create_camera, or pass 'camera'.", "no_camera")
        return None
    return camera


@action("create_camera")
def create_camera(params):
    """Create a camera. Use look_at or frame_objects_with_camera to aim it."""
    name = str(params.get("name") or "Camera")
    cam_data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, cam_data)

    cam_type = str(params.get("type", "PERSP")).upper()
    if cam_type not in ("PERSP", "ORTHO", "PANO"):
        raise BridgeError("type must be PERSP, ORTHO or PANO.",
                          "invalid_parameter")
    cam_data.type = cam_type

    if params.get("lens") is not None:
        cam_data.lens = float(params["lens"])
    if params.get("fov") is not None:
        cam_data.angle = common.deg_to_rad([float(params["fov"])])[0]
    if params.get("ortho_scale") is not None:
        cam_data.ortho_scale = float(params["ortho_scale"])
    if params.get("clip_start") is not None:
        cam_data.clip_start = float(params["clip_start"])
    if params.get("clip_end") is not None:
        cam_data.clip_end = float(params["clip_end"])

    obj.location = common.as_vector(params.get("location"), (7.36, -6.93, 4.96),
                                    "location")
    if params.get("rotation") is not None:
        set_rotation_degrees(obj, common.as_vector(params["rotation"],
                                                    field="rotation"))

    common.link_object(obj, params.get("collection"))

    if common.as_bool(params.get("set_active"), True):
        bpy.context.scene.camera = obj

    if params.get("look_at") is not None or params.get("look_at_object"):
        _aim(obj, params.get("look_at"), params.get("look_at_object"))

    bpy.context.view_layer.update()
    return {"created": obj.name, "camera": common.object_detail(obj)}


def _aim(camera, target_point, target_object_name):
    if target_object_name:
        target_obj = common.get_object(target_object_name)
        bounds = common.world_bounds([target_obj])
        target = mathutils.Vector(bounds["center"]) if bounds else \
            target_obj.matrix_world.translation.copy()
    else:
        target = mathutils.Vector(common.as_vector(target_point, field="look_at"))

    # Flush first: the caller has usually just moved this camera, and
    # matrix_world would otherwise still hold the position before the move.
    bpy.context.view_layer.update()
    direction = target - camera.matrix_world.translation
    if direction.length < 1e-6:
        raise BridgeError("Camera is already at the target position.",
                          "invalid_parameter")
    rotation = direction.to_track_quat("-Z", "Y")
    if camera.rotation_mode == "QUATERNION":
        camera.rotation_quaternion = rotation
    else:
        camera.rotation_euler = rotation.to_euler(
            camera.rotation_mode if camera.rotation_mode != "AXIS_ANGLE" else "XYZ")
        camera.rotation_mode = "XYZ" if camera.rotation_mode == "AXIS_ANGLE" \
            else camera.rotation_mode
    return target


@action("get_camera")
def get_camera(params):
    camera = _camera_object(params.get("name") or params.get("camera"))
    return {"camera": common.object_detail(camera)}


@action("set_active_camera")
def set_active_camera(params):
    camera = common.get_object(params.get("name") or params.get("camera"),
                               expected_type="CAMERA")
    bpy.context.scene.camera = camera
    return {"active_camera": camera.name}


@action("set_camera_transform")
def set_camera_transform(params):
    """Position a camera and optionally its lens settings in one call."""
    camera = _camera_object(params.get("name") or params.get("camera"))

    if params.get("location") is not None:
        camera.location = common.as_vector(params["location"], field="location")
    if params.get("rotation") is not None:
        set_rotation_degrees(camera, common.as_vector(params["rotation"],
                                                       field="rotation"))
    if params.get("lens") is not None:
        camera.data.lens = float(params["lens"])
    if params.get("fov") is not None:
        camera.data.angle = common.deg_to_rad([float(params["fov"])])[0]
    if params.get("clip_start") is not None:
        camera.data.clip_start = float(params["clip_start"])
    if params.get("clip_end") is not None:
        camera.data.clip_end = float(params["clip_end"])
    if params.get("ortho_scale") is not None:
        camera.data.ortho_scale = float(params["ortho_scale"])

    if params.get("look_at") is not None or params.get("look_at_object"):
        _aim(camera, params.get("look_at"), params.get("look_at_object"))

    bpy.context.view_layer.update()
    return {"camera": common.object_detail(camera)}


def _render_aspect(scene):
    render = scene.render
    width = render.resolution_x * render.pixel_aspect_x
    height = render.resolution_y * render.pixel_aspect_y
    if height <= 0:
        return 1.0
    return width / height


def _half_angles(cam_data, aspect):
    """Horizontal and vertical half field of view, in radians."""
    angle = cam_data.angle
    if cam_data.sensor_fit == "HORIZONTAL":
        half_x = angle * 0.5
        half_y = math.atan(math.tan(half_x) / aspect)
    elif cam_data.sensor_fit == "VERTICAL":
        half_y = angle * 0.5
        half_x = math.atan(math.tan(half_y) * aspect)
    else:  # AUTO: the angle applies to the larger render dimension
        if aspect >= 1.0:
            half_x = angle * 0.5
            half_y = math.atan(math.tan(half_x) / aspect)
        else:
            half_y = angle * 0.5
            half_x = math.atan(math.tan(half_y) * aspect)
    return half_x, half_y


def frame_camera(camera, objects, direction=None, margin=1.15,
                 target_center=None):
    """Place `camera` so every object fits in frame. Returns a report dict."""
    scene = bpy.context.scene

    corners = []
    for obj in objects:
        if obj.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME"):
            corners.extend(common.object_world_corners(obj))
        else:
            corners.append(obj.matrix_world.translation.copy())
    if not corners:
        raise BridgeError("Nothing to frame.", "no_target_objects")

    min_v = mathutils.Vector((min(c.x for c in corners),
                              min(c.y for c in corners),
                              min(c.z for c in corners)))
    max_v = mathutils.Vector((max(c.x for c in corners),
                              max(c.y for c in corners),
                              max(c.z for c in corners)))
    center = mathutils.Vector(target_center) if target_center else (min_v + max_v) * 0.5
    radius = max((c - center).length for c in corners)
    radius = max(radius, 1e-4)

    if direction is None:
        offset = mathutils.Vector(DIRECTIONS["three_quarter"])
    elif isinstance(direction, str):
        key = direction.lower()
        if key not in DIRECTIONS:
            raise BridgeError(
                f"Unknown direction '{direction}'. Use one of "
                f"{sorted(DIRECTIONS)} or a [x, y, z] vector.",
                "invalid_parameter")
        offset = mathutils.Vector(DIRECTIONS[key])
    else:
        offset = mathutils.Vector(common.as_vector(direction, field="direction"))

    if offset.length < 1e-9:
        raise BridgeError("'direction' must not be a zero vector.",
                          "invalid_parameter")
    offset.normalize()

    cam_data = camera.data
    aspect = _render_aspect(scene)

    if cam_data.type == "ORTHO":
        cam_data.ortho_scale = radius * 2.0 * margin
        distance = radius * 4.0 + 1.0
    else:
        half_x, half_y = _half_angles(cam_data, aspect)
        limiting = min(half_x, half_y)
        limiting = max(limiting, math.radians(1.0))
        distance = (radius / math.sin(limiting)) * margin

    camera.location = center + offset * distance
    # matrix_world is only recomputed when the depsgraph is flushed. Aiming
    # before this reads the camera's OLD position and points it at nothing.
    bpy.context.view_layer.update()

    look = center - camera.matrix_world.translation
    rotation = look.to_track_quat("-Z", "Y")
    if camera.rotation_mode == "QUATERNION":
        camera.rotation_quaternion = rotation
    else:
        camera.rotation_euler = rotation.to_euler("XYZ")
        camera.rotation_mode = "XYZ"

    # Keep the subject inside the clipping range.
    cam_data.clip_start = max(min(cam_data.clip_start, distance * 0.01), 1e-4)
    cam_data.clip_end = max(cam_data.clip_end, distance + radius * 4.0)

    bpy.context.view_layer.update()
    return {
        "camera": camera.name,
        "center": common.rvec(center, 4),
        "radius": common.r(radius, 4),
        "distance": common.r(distance, 4),
        "direction": common.rvec(offset, 4),
        "margin": margin,
        "location": common.rvec(camera.location, 4),
        "rotation_euler_degrees": common.rad_to_deg(camera.rotation_euler),
        "bounds": {"min": common.rvec(min_v, 4), "max": common.rvec(max_v, 4),
                   "dimensions": common.rvec(max_v - min_v, 4)},
    }


@action("frame_objects_with_camera")
def frame_objects_with_camera(params):
    """Position a camera so the given objects fill the frame.

    direction may be a named view (front, three_quarter, hero, iso, top, ...)
    or an [x, y, z] vector pointing from the subject toward the camera.
    create=true makes a dedicated AI_PreviewCam if no camera exists.
    """
    names = params.get("objects") or params.get("names")
    if names:
        objects = common.get_objects(names)
    else:
        objects = [o for o in bpy.context.selected_objects]
        if not objects:
            objects = [o for o in bpy.context.scene.objects
                       if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")]
        if not objects:
            raise BridgeError(
                "Nothing to frame: no objects given, nothing selected and the "
                "scene has no geometry.", "no_target_objects")

    camera_name = params.get("camera")
    camera = None
    created_camera = None
    if camera_name:
        camera = common.get_object(camera_name, expected_type="CAMERA")
    elif bpy.context.scene.camera is not None:
        camera = bpy.context.scene.camera
    elif common.as_bool(params.get("create"), True):
        created = create_camera({"name": PREVIEW_CAMERA_NAME, "set_active": True})
        camera = common.get_object(created["created"])
        created_camera = camera.name
    else:
        raise BridgeError("No camera in the scene and create=false.", "no_camera")

    if common.as_bool(params.get("set_active"), True):
        bpy.context.scene.camera = camera

    report = frame_camera(
        camera,
        objects,
        direction=params.get("direction"),
        margin=float(params.get("margin", 1.15)),
    )
    report["framed_objects"] = [o.name for o in objects]
    # Tell the caller when a new object appeared, so it can clean up after
    # itself rather than silently leaving a camera behind.
    report["created_camera"] = created_camera
    return report
