"""Modifier actions.

Property names and enum values below were verified against Blender 5.2.2.
Angle-valued properties are accepted in DEGREES and converted here.
"""

import bpy

from ..dispatch import action, BridgeError
from . import common

SUPPORTED = {
    "BEVEL", "SUBSURF", "MIRROR", "SOLIDIFY", "ARRAY", "BOOLEAN", "DECIMATE",
    "WEIGHTED_NORMAL", "TRIANGULATE", "WELD", "EDGE_SPLIT", "REMESH",
    "SHRINKWRAP", "DISPLACE", "SCREW", "SKIN", "SMOOTH", "CAST", "WIREFRAME",
    "SIMPLE_DEFORM", "MASK", "BUILD", "MULTIRES", "UV_PROJECT", "NORMAL_EDIT",
    "DATA_TRANSFER", "NODES", "CURVE", "LATTICE", "HOOK", "ARMATURE",
}

# Properties that Blender stores in radians but we expose in degrees.
DEGREE_PROPS = {"angle_limit", "thresh", "angle"}

# Properties whose value names another datablock rather than a literal.
OBJECT_PROPS = {"object", "offset_object", "mirror_object", "start_cap",
                "end_cap", "target", "origin", "curve"}
COLLECTION_PROPS = {"collection"}

# Sensible, game-asset-friendly defaults applied when the caller omits them.
TYPE_DEFAULTS = {
    "BEVEL": {"width": 0.02, "segments": 2, "limit_method": "ANGLE",
              "angle_limit": 30.0, "harden_normals": False},
    "SUBSURF": {"levels": 1, "render_levels": 2},
    "MIRROR": {"use_clip": True},
    "SOLIDIFY": {"thickness": 0.05, "offset": -1.0},
    "ARRAY": {"count": 3},
    "BOOLEAN": {"operation": "DIFFERENCE", "solver": "EXACT"},
    "DECIMATE": {"decimate_type": "COLLAPSE", "ratio": 0.5},
    "WEIGHTED_NORMAL": {"mode": "FACE_AREA", "weight": 50, "keep_sharp": True},
    "TRIANGULATE": {"quad_method": "SHORTEST_DIAGONAL", "min_vertices": 4},
    "WELD": {"merge_threshold": 0.0001},
}


def _get_modifier(obj, name):
    modifier = obj.modifiers.get(name)
    if modifier is None:
        raise BridgeError(
            f"Object '{obj.name}' has no modifier named '{name}'.",
            "modifier_not_found",
            available=[m.name for m in obj.modifiers])
    return modifier


def _set_property(modifier, key, value):
    """Apply one setting, converting units and resolving datablock names."""
    if not hasattr(modifier, key):
        raise BridgeError(
            f"{modifier.type} modifier has no property '{key}'.",
            "invalid_modifier_property",
            available=sorted(
                p.identifier for p in modifier.bl_rna.properties
                if not p.is_readonly and p.identifier != "rna_type"))

    if key in OBJECT_PROPS:
        modifier_value = None if value in (None, "") else common.get_object(value)
        setattr(modifier, key, modifier_value)
        return

    if key in COLLECTION_PROPS:
        collection = None if value in (None, "") else common.get_collection(value)
        setattr(modifier, key, collection)
        return

    prop = modifier.bl_rna.properties[key]

    if prop.type == "ENUM":
        allowed = [e.identifier for e in prop.enum_items]
        upper = str(value).upper()
        if upper not in allowed:
            raise BridgeError(
                f"'{key}' must be one of {allowed}, got '{value}'.",
                "invalid_parameter")
        setattr(modifier, key, upper)
        return

    if prop.type == "BOOLEAN" and getattr(prop, "array_length", 0) > 1:
        values = value if isinstance(value, (list, tuple)) else [value] * prop.array_length
        setattr(modifier, key, [common.as_bool(v) for v in values])
        return

    if prop.type == "BOOLEAN":
        setattr(modifier, key, common.as_bool(value))
        return

    if prop.type == "FLOAT":
        if getattr(prop, "array_length", 0) > 1:
            values = (value if isinstance(value, (list, tuple))
                      else [value] * prop.array_length)
            setattr(modifier, key, [float(v) for v in values])
            return
        number = float(value)
        if key in DEGREE_PROPS and prop.subtype == "ANGLE":
            number = common.deg_to_rad([number])[0]
        setattr(modifier, key, number)
        return

    if prop.type == "INT":
        setattr(modifier, key, int(value))
        return

    setattr(modifier, key, value)


@action("add_modifier")
def add_modifier(params):
    """Add a modifier and configure it in one call.

    settings is a dict of Blender property names. Angles (bevel angle_limit,
    weighted-normal thresh) are in DEGREES. Properties that reference another
    object (boolean 'object', array 'offset_object', mirror 'mirror_object')
    take the object's NAME.
    """
    obj = common.get_object(params.get("name") or params.get("object"))
    mod_type = str(params.get("type") or params.get("modifier_type") or "").upper()
    if not mod_type:
        raise BridgeError("'type' is required (e.g. BEVEL, SUBSURF, MIRROR).",
                          "invalid_parameter")
    if mod_type not in SUPPORTED:
        raise BridgeError(
            f"Modifier type '{mod_type}' is not exposed by the bridge. "
            f"Supported: {sorted(SUPPORTED)}. Use execute_blender_python for "
            "anything exotic.", "unsupported_modifier")

    modifier_name = params.get("modifier_name") or mod_type.title()
    try:
        modifier = obj.modifiers.new(name=str(modifier_name), type=mod_type)
    except (RuntimeError, TypeError) as exc:
        raise BridgeError(
            f"Could not add a {mod_type} modifier to '{obj.name}' "
            f"(object type {obj.type}): {exc}", "modifier_add_failed") from exc

    settings = dict(TYPE_DEFAULTS.get(mod_type, {}))
    if common.as_bool(params.get("use_defaults"), True) is False:
        settings = {}
    user_settings = params.get("settings") or {}
    if not isinstance(user_settings, dict):
        raise BridgeError("'settings' must be an object.", "invalid_parameter")
    settings.update(user_settings)

    try:
        for key, value in settings.items():
            _set_property(modifier, key, value)
    except Exception:
        obj.modifiers.remove(modifier)
        raise

    if mod_type == "BOOLEAN" and modifier.object is None and modifier.operand_type == "OBJECT":
        obj.modifiers.remove(modifier)
        raise BridgeError(
            "A BOOLEAN modifier needs settings.object set to the name of the "
            "cutter object.", "invalid_parameter")

    bpy.context.view_layer.update()
    return {"object": obj.name, "modifier": common.modifier_info(modifier),
            "modifiers": [common.modifier_info(m) for m in obj.modifiers]}


@action("set_modifier")
def set_modifier(params):
    """Change settings on an existing modifier."""
    obj = common.get_object(params.get("name") or params.get("object"))
    modifier = _get_modifier(obj, params.get("modifier"))
    settings = params.get("settings") or {}
    if not isinstance(settings, dict) or not settings:
        raise BridgeError("'settings' must be a non-empty object.",
                          "invalid_parameter")
    for key, value in settings.items():
        _set_property(modifier, key, value)
    bpy.context.view_layer.update()
    return {"object": obj.name, "modifier": common.modifier_info(modifier)}


@action("remove_modifier")
def remove_modifier(params):
    obj = common.get_object(params.get("name") or params.get("object"))
    modifier = _get_modifier(obj, params.get("modifier"))
    removed = modifier.name
    obj.modifiers.remove(modifier)
    bpy.context.view_layer.update()
    return {"object": obj.name, "removed": removed,
            "modifiers": [common.modifier_info(m) for m in obj.modifiers]}


@action("apply_modifier")
def apply_modifier(params):
    """Bake a modifier into the mesh. Irreversible without undo/checkpoint."""
    obj = common.get_object(params.get("name") or params.get("object"))
    modifier = _get_modifier(obj, params.get("modifier"))
    modifier_name = modifier.name

    if obj.data is not None and obj.data.users > 1:
        if not common.as_bool(params.get("force_multi_user"), False):
            raise BridgeError(
                f"'{obj.name}' shares its mesh data with other objects; "
                "applying would change them too. Pass force_multi_user=true "
                "to make it single-user first.", "multi_user_data")
        obj.data = obj.data.copy()

    before = common.mesh_stats(obj, include_modifiers=False) \
        if obj.type == "MESH" else None

    common.select_only([obj], active=obj)
    try:
        with common.view3d_context():
            bpy.ops.object.modifier_apply(modifier=modifier_name)
    except RuntimeError as exc:
        raise BridgeError(
            f"Could not apply modifier '{modifier_name}': {exc}",
            "operator_failed") from exc

    bpy.context.view_layer.update()
    after = common.mesh_stats(obj, include_modifiers=True) \
        if obj.type == "MESH" else None
    return {"object": obj.name, "applied": modifier_name,
            "before": before, "after": after}


@action("apply_all_modifiers")
def apply_all_modifiers(params):
    obj = common.get_object(params.get("name") or params.get("object"))
    names = [m.name for m in obj.modifiers]
    if not names:
        return {"object": obj.name, "applied": [], "message": "No modifiers."}
    applied = []
    for name in names:
        apply_modifier({"name": obj.name, "modifier": name,
                        "force_multi_user": params.get("force_multi_user")})
        applied.append(name)
    return {"object": obj.name, "applied": applied,
            "mesh": common.mesh_stats(obj)}


@action("list_modifiers")
def list_modifiers(params):
    obj = common.get_object(params.get("name") or params.get("object"))
    return {"object": obj.name,
            "modifiers": [common.modifier_info(m) for m in obj.modifiers]}
