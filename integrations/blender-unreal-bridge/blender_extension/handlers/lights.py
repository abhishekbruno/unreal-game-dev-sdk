"""Lighting actions, including a neutral studio rig for asset review."""

import math

import bpy
import mathutils

from ..dispatch import action, BridgeError
from . import common
from .objects import set_rotation_degrees

LIGHT_TYPES = ("POINT", "SUN", "SPOT", "AREA")
PREVIEW_COLLECTION = "AI_PreviewLighting"
PREVIEW_LIGHTS = ("AI_Key", "AI_Fill", "AI_Rim")

# Watts per square metre of key-light distance. Calibrated against an 18% grey
# reference cube so a neutral surface lands near the middle of the range rather
# than blowing out to white.
PREVIEW_POWER_CONSTANT = 30.0

# Properties exposed by set_light_properties -> (attribute, kind)
LIGHT_PROPS = {
    "energy": ("energy", "float"),
    "power": ("energy", "float"),
    "color": ("color", "color3"),
    "diffuse_factor": ("diffuse_factor", "float"),
    "specular_factor": ("specular_factor", "float"),
    "volume_factor": ("volume_factor", "float"),
    "use_shadow": ("use_shadow", "bool"),
    "shadow_soft_size": ("shadow_soft_size", "float"),
    "radius": ("shadow_soft_size", "float"),
    "spot_size": ("spot_size", "angle"),
    "spot_blend": ("spot_blend", "float"),
    "angle": ("angle", "angle"),
    "size": ("size", "float"),
    "size_y": ("size_y", "float"),
    "shape": ("shape", "enum"),
}


@action("create_light")
def create_light(params):
    """Create a light.

    type: POINT | SUN | SPOT | AREA. Energy is Watts for POINT/SPOT/AREA and
    irradiance (W/m2) for SUN, so a SUN of 3 is bright while a POINT of 3 is
    dim -- 100-1000 W is a typical point/area range at a few metres.
    """
    light_type = str(params.get("type") or params.get("light_type") or "POINT").upper()
    if light_type not in LIGHT_TYPES:
        raise BridgeError(f"type must be one of {list(LIGHT_TYPES)}.",
                          "invalid_parameter")

    name = str(params.get("name") or f"{light_type.title()}Light")
    light_data = bpy.data.lights.new(name, type=light_type)
    obj = bpy.data.objects.new(name, light_data)

    default_energy = 3.0 if light_type == "SUN" else 200.0
    light_data.energy = float(params.get("energy", default_energy))
    light_data.color = common.as_color(params.get("color"), (1.0, 1.0, 1.0),
                                       "color", components=3)

    obj.location = common.as_vector(params.get("location"), (0.0, 0.0, 3.0),
                                    "location")
    if params.get("rotation") is not None:
        set_rotation_degrees(obj, common.as_vector(params["rotation"],
                                                    field="rotation"))

    common.link_object(obj, params.get("collection"))

    extra = {k: v for k, v in params.items()
             if k in LIGHT_PROPS and k not in ("energy", "color")}
    if extra:
        _apply_light_props(light_data, extra)
    if params.get("properties"):
        _apply_light_props(light_data, params["properties"])

    if params.get("look_at") is not None or params.get("look_at_object"):
        _aim_light(obj, params.get("look_at"), params.get("look_at_object"))

    bpy.context.view_layer.update()
    return {"created": obj.name, "light": common.object_detail(obj)}


def _aim_light(obj, target_point, target_object_name):
    if target_object_name:
        target_obj = common.get_object(target_object_name)
        bounds = common.world_bounds([target_obj])
        target = mathutils.Vector(bounds["center"]) if bounds else \
            target_obj.matrix_world.translation.copy()
    else:
        target = mathutils.Vector(common.as_vector(target_point, field="look_at"))
    # The light was just positioned; flush so matrix_world reflects that.
    bpy.context.view_layer.update()
    direction = target - obj.matrix_world.translation
    if direction.length < 1e-6:
        return
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")


def _apply_light_props(light_data, properties):
    changed = []
    for key, value in properties.items():
        lowered = str(key).lower()
        if lowered not in LIGHT_PROPS:
            raise BridgeError(
                f"Unknown light property '{key}'. Supported: "
                f"{sorted(LIGHT_PROPS)}.", "invalid_parameter")
        attribute, kind = LIGHT_PROPS[lowered]
        if not hasattr(light_data, attribute):
            raise BridgeError(
                f"A {light_data.type} light has no '{attribute}' property.",
                "unsupported_property")

        if kind == "color3":
            light_data.color = common.as_color(value, (1, 1, 1), key, components=3)
        elif kind == "bool":
            setattr(light_data, attribute, common.as_bool(value))
        elif kind == "angle":
            setattr(light_data, attribute, common.deg_to_rad([float(value)])[0])
        elif kind == "enum":
            allowed = [e.identifier for e in
                       light_data.bl_rna.properties[attribute].enum_items]
            upper = str(value).upper()
            if upper not in allowed:
                raise BridgeError(f"'{key}' must be one of {allowed}.",
                                  "invalid_parameter")
            setattr(light_data, attribute, upper)
        else:
            setattr(light_data, attribute, float(value))
        changed.append(lowered)
    return changed


@action("set_light_properties")
def set_light_properties(params):
    """Update light settings. Angles (spot_size, sun angle) are in DEGREES."""
    obj = common.get_object(params.get("name"), expected_type="LIGHT")
    properties = dict(params.get("properties") or {})
    for key in LIGHT_PROPS:
        if key in params and key not in properties:
            properties[key] = params[key]
    if not properties:
        raise BridgeError("Provide 'properties' or individual light settings.",
                          "invalid_parameter")

    if params.get("type"):
        new_type = str(params["type"]).upper()
        if new_type not in LIGHT_TYPES:
            raise BridgeError(f"type must be one of {list(LIGHT_TYPES)}.",
                              "invalid_parameter")
        obj.data.type = new_type

    changed = _apply_light_props(obj.data, properties)
    return {"light": common.object_detail(obj), "changed": changed}


@action("delete_light")
def delete_light(params):
    obj = common.get_object(params.get("name"), expected_type="LIGHT")
    name = obj.name
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    common.remove_orphan_data([data])
    return {"deleted": name}


@action("create_preview_lighting")
def create_preview_lighting(params):
    """Build a neutral three-point studio rig for inspecting an asset.

    The rig is scaled to the subject's bounding sphere, placed in its own
    'AI_PreviewLighting' collection and is safe to re-run -- it replaces the
    previous rig rather than stacking lights.
    """
    names = params.get("objects") or params.get("names")
    if names:
        subjects = common.get_objects(names)
    else:
        subjects = [o for o in bpy.context.scene.objects
                    if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")]

    if subjects:
        bounds = common.world_bounds(subjects)
        center = mathutils.Vector(bounds["center"])
        radius = max(bounds["radius"], 0.1)
    else:
        center = mathutils.Vector((0.0, 0.0, 0.0))
        radius = 1.0

    strength = float(params.get("strength", 1.0))
    replace = common.as_bool(params.get("replace"), True)

    if replace:
        stale = []
        for light_name in PREVIEW_LIGHTS:
            existing = bpy.data.objects.get(light_name)
            if existing is not None:
                stale.append(existing.data)
                bpy.data.objects.remove(existing, do_unlink=True)
        common.remove_orphan_data(stale)

    collection = bpy.data.collections.get(PREVIEW_COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(collection)

    distance = radius * 4.0
    # Area light power scales with the square of the distance, which keeps the
    # exposure the same whether the asset is a 20 cm prop or a 20 m building.
    # The constant was calibrated by rendering an 18% grey reference cube; see
    # PREVIEW_POWER_CONSTANT.
    base_power = PREVIEW_POWER_CONSTANT * (distance ** 2) * strength

    rig = [
        # name, direction (from subject), power scale, size scale, warm/cool
        ("AI_Key", mathutils.Vector((1.0, -1.2, 0.9)), 1.0, 1.2, (1.0, 0.97, 0.93)),
        ("AI_Fill", mathutils.Vector((-1.3, -0.8, 0.2)), 0.35, 1.8, (0.93, 0.96, 1.0)),
        ("AI_Rim", mathutils.Vector((-0.3, 1.4, 1.0)), 0.6, 0.8, (1.0, 1.0, 1.0)),
    ]

    created = []
    for name, direction, power_scale, size_scale, color in rig:
        light_data = bpy.data.lights.new(name, type="AREA")
        light_data.shape = "SQUARE"
        light_data.size = max(radius * 2.0 * size_scale, 0.05)
        light_data.energy = base_power * power_scale
        light_data.color = color
        light_data.use_shadow = True

        obj = bpy.data.objects.new(name, light_data)
        direction = direction.normalized()
        obj.location = center + direction * distance
        obj.rotation_mode = "XYZ"
        obj.rotation_euler = (center - obj.location).to_track_quat(
            "-Z", "Y").to_euler("XYZ")

        for existing in list(obj.users_collection):
            existing.objects.unlink(obj)
        collection.objects.link(obj)
        created.append({
            "name": obj.name,
            "energy": common.r(light_data.energy, 2),
            "size": common.r(light_data.size, 3),
            "location": common.rvec(obj.location, 3),
        })

    world_strength = params.get("world_strength")
    world_applied = None
    if world_strength is not None:
        world_applied = _set_world_background(
            float(world_strength),
            common.as_color(params.get("world_color"), (0.05, 0.05, 0.06),
                            "world_color", components=3))

    bpy.context.view_layer.update()
    return {
        "lights": created,
        "collection": collection.name,
        "subject_center": common.rvec(center, 4),
        "subject_radius": common.r(radius, 4),
        "world": world_applied,
        "note": "Re-run with replace=true to rebuild the rig after moving the asset.",
    }


def _set_world_background(strength, color):
    scene = bpy.context.scene
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        scene.world = world
    world.use_nodes = True
    background = None
    for node in world.node_tree.nodes:
        if node.type == "BACKGROUND":
            background = node
            break
    if background is None:
        background = world.node_tree.nodes.new("ShaderNodeBackground")
        output = next((n for n in world.node_tree.nodes
                       if n.type == "OUTPUT_WORLD"), None)
        if output is None:
            output = world.node_tree.nodes.new("ShaderNodeOutputWorld")
        world.node_tree.links.new(background.outputs["Background"],
                                  output.inputs["Surface"])
    background.inputs["Color"].default_value = list(color) + [1.0]
    background.inputs["Strength"].default_value = strength
    return {"world": world.name, "strength": common.r(strength, 3),
            "color": common.rvec(color, 4)}


@action("set_world_background")
def set_world_background(params):
    """Set the world background colour and strength (affects ambient light)."""
    strength = float(params.get("strength", 1.0))
    color = common.as_color(params.get("color"), (0.05, 0.05, 0.05), "color",
                            components=3)
    return _set_world_background(strength, color)


@action("delete_preview_lighting")
def delete_preview_lighting(params):
    removed = []
    stale = []
    for light_name in PREVIEW_LIGHTS:
        obj = bpy.data.objects.get(light_name)
        if obj is not None:
            stale.append(obj.data)
            bpy.data.objects.remove(obj, do_unlink=True)
            removed.append(light_name)
    common.remove_orphan_data(stale)

    collection = bpy.data.collections.get(PREVIEW_COLLECTION)
    if collection is not None and not collection.objects:
        bpy.data.collections.remove(collection)
        common.refresh()
    return {"removed": removed}
