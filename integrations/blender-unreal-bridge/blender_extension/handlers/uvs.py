"""UV actions.

Unwrapping requires Edit Mode and a 3D viewport context. common.edit_mode()
handles the mode switch and common.view3d_context() supplies the area override,
so these are safe to call from the bridge's timer callback.
"""

import bpy

from ..dispatch import action, BridgeError
from . import common

UNWRAP_METHODS = ("ANGLE_BASED", "CONFORMAL", "MINIMUM_STRETCH")


def _uv_report(obj):
    mesh = obj.data
    return {
        "object": obj.name,
        "uv_layers": [
            {"name": layer.name, "active": layer.active,
             "active_render": layer.active_render}
            for layer in mesh.uv_layers
        ],
        "active_uv_layer": mesh.uv_layers.active.name if mesh.uv_layers.active else None,
        "face_count": len(mesh.polygons),
    }


@action("list_uv_layers")
def list_uv_layers(params):
    obj = common.get_mesh_object(params.get("name"))
    return _uv_report(obj)


@action("create_uv_layer")
def create_uv_layer(params):
    """Add a UV map. Blender allows at most 8 per mesh."""
    obj = common.get_mesh_object(params.get("name"))
    layer_name = str(params.get("uv_name") or params.get("layer_name") or "UVMap")
    mesh = obj.data

    if layer_name in mesh.uv_layers:
        raise BridgeError(f"'{obj.name}' already has a UV layer named "
                          f"'{layer_name}'.", "uv_layer_exists")
    if len(mesh.uv_layers) >= 8:
        raise BridgeError("A mesh can have at most 8 UV layers.",
                          "uv_layer_limit")

    layer = mesh.uv_layers.new(name=layer_name)
    if layer is None:
        raise BridgeError("Blender refused to add the UV layer.",
                          "uv_layer_failed")
    if common.as_bool(params.get("make_active"), True):
        mesh.uv_layers.active = layer

    return {"created": layer.name, **_uv_report(obj)}


@action("set_active_uv_layer")
def set_active_uv_layer(params):
    obj = common.get_mesh_object(params.get("name"))
    layer_name = params.get("uv_name") or params.get("layer_name")
    layer = obj.data.uv_layers.get(layer_name)
    if layer is None:
        raise BridgeError(
            f"'{obj.name}' has no UV layer '{layer_name}'.", "uv_layer_not_found",
            available=[l.name for l in obj.data.uv_layers])
    obj.data.uv_layers.active = layer
    if common.as_bool(params.get("active_render"), False):
        layer.active_render = True
    return _uv_report(obj)


def _ensure_uv_layer(obj):
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")


@action("smart_uv_project")
def smart_uv_project(params):
    """Automatic UV unwrap -- the usual first choice for a game prop.

    angle_limit and island_margin follow Blender's defaults (66 degrees, 0.02
    margin is a good starting point for texture atlasing).
    """
    names = params.get("names") or params.get("objects") or params.get("name")
    objects = [o for o in common.resolve_target_objects({"objects": names},
                                                         "objects")
               if o.type == "MESH"]
    if not objects:
        raise BridgeError("No mesh objects to unwrap.", "wrong_object_type")

    angle_limit = float(params.get("angle_limit", 66.0))
    island_margin = float(params.get("island_margin", 0.02))
    area_weight = float(params.get("area_weight", 0.0))
    correct_aspect = common.as_bool(params.get("correct_aspect"), True)
    scale_to_bounds = common.as_bool(params.get("scale_to_bounds"), False)

    results = []
    for obj in objects:
        if not obj.data.polygons:
            raise BridgeError(f"'{obj.name}' has no faces to unwrap.",
                              "empty_mesh")
        _ensure_uv_layer(obj)
        with common.edit_mode(obj):
            bpy.ops.mesh.select_all(action="SELECT")
            try:
                with common.view3d_context():
                    bpy.ops.uv.smart_project(
                        angle_limit=common.deg_to_rad([angle_limit])[0],
                        island_margin=island_margin,
                        area_weight=area_weight,
                        correct_aspect=correct_aspect,
                        scale_to_bounds=scale_to_bounds)
            except RuntimeError as exc:
                raise BridgeError(
                    f"Smart UV project failed on '{obj.name}': {exc}",
                    "operator_failed") from exc
        results.append(_uv_report(obj))

    return {"unwrapped": [o.name for o in objects], "results": results,
            "angle_limit_degrees": angle_limit, "island_margin": island_margin}


@action("unwrap_selected")
def unwrap_selected(params):
    """Standard unwrap, which respects seams. Mark seams first for control."""
    names = params.get("names") or params.get("objects") or params.get("name")
    objects = [o for o in common.resolve_target_objects({"objects": names},
                                                         "objects")
               if o.type == "MESH"]
    if not objects:
        raise BridgeError("No mesh objects to unwrap.", "wrong_object_type")

    method = str(params.get("method", "ANGLE_BASED")).upper()
    if method not in UNWRAP_METHODS:
        raise BridgeError(f"method must be one of {list(UNWRAP_METHODS)}.",
                          "invalid_parameter")
    margin = float(params.get("margin", 0.001))
    fill_holes = common.as_bool(params.get("fill_holes"), True)
    correct_aspect = common.as_bool(params.get("correct_aspect"), True)

    results = []
    for obj in objects:
        if not obj.data.polygons:
            raise BridgeError(f"'{obj.name}' has no faces to unwrap.",
                              "empty_mesh")
        _ensure_uv_layer(obj)
        with common.edit_mode(obj):
            bpy.ops.mesh.select_all(action="SELECT")
            try:
                with common.view3d_context():
                    bpy.ops.uv.unwrap(method=method, margin=margin,
                                      fill_holes=fill_holes,
                                      correct_aspect=correct_aspect)
            except RuntimeError as exc:
                raise BridgeError(
                    f"Unwrap failed on '{obj.name}': {exc}. If the mesh has no "
                    "seams, use smart_uv_project instead.", "operator_failed") from exc
        results.append(_uv_report(obj))

    return {"unwrapped": [o.name for o in objects], "method": method,
            "results": results}


@action("mark_seams_by_angle")
def mark_seams_by_angle(params):
    """Mark UV seams on edges sharper than an angle -- a decent prep step
    before unwrap_selected on hard-surface props."""
    obj = common.get_mesh_object(params.get("name"))
    angle = float(params.get("angle", 45.0))

    with common.edit_mode(obj):
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.mesh.select_mode(type="EDGE")
        try:
            bpy.ops.mesh.edges_select_sharp(
                sharpness=common.deg_to_rad([angle])[0])
            bpy.ops.mesh.mark_seam(clear=False)
        except RuntimeError as exc:
            raise BridgeError(f"Could not mark seams: {exc}",
                              "operator_failed") from exc
        bpy.ops.mesh.select_all(action="DESELECT")

    return {"object": obj.name, "angle_degrees": angle}


@action("delete_uv_layer")
def delete_uv_layer(params):
    obj = common.get_mesh_object(params.get("name"))
    layer_name = params.get("uv_name") or params.get("layer_name")
    layer = obj.data.uv_layers.get(layer_name)
    if layer is None:
        raise BridgeError(f"'{obj.name}' has no UV layer '{layer_name}'.",
                          "uv_layer_not_found")
    obj.data.uv_layers.remove(layer)
    return {"removed": layer_name, **_uv_report(obj)}
