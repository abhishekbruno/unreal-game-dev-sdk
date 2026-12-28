"""Material actions.

The friendly property names below map onto Principled BSDF input sockets whose
exact names were verified against Blender 5.2.2 (notably 'Emission Color' and
'Emission Strength', and 'IOR' rather than the pre-4.0 'Specular').
"""

import bpy

from ..dispatch import action, BridgeError
from . import common

# friendly name -> (socket name, kind)
PRINCIPLED_MAP = {
    "base_color": ("Base Color", "color"),
    "color": ("Base Color", "color"),
    "metallic": ("Metallic", "factor"),
    "roughness": ("Roughness", "factor"),
    "ior": ("IOR", "float"),
    "alpha": ("Alpha", "factor"),
    "emission_color": ("Emission Color", "color"),
    "emission_strength": ("Emission Strength", "float"),
    "specular_ior_level": ("Specular IOR Level", "factor"),
    "specular_tint": ("Specular Tint", "color"),
    "transmission": ("Transmission Weight", "factor"),
    "transmission_weight": ("Transmission Weight", "factor"),
    "coat_weight": ("Coat Weight", "factor"),
    "coat_roughness": ("Coat Roughness", "factor"),
    "sheen_weight": ("Sheen Weight", "factor"),
    "sheen_roughness": ("Sheen Roughness", "factor"),
    "anisotropic": ("Anisotropic", "factor"),
    "subsurface_weight": ("Subsurface Weight", "factor"),
}

# Common shader nodes, with their friendly aliases.
NODE_ALIASES = {
    "principled": "ShaderNodeBsdfPrincipled",
    "image_texture": "ShaderNodeTexImage",
    "tex_image": "ShaderNodeTexImage",
    "normal_map": "ShaderNodeNormalMap",
    "bump": "ShaderNodeBump",
    "mapping": "ShaderNodeMapping",
    "tex_coord": "ShaderNodeTexCoord",
    "uv_map": "ShaderNodeUVMap",
    "mix_color": "ShaderNodeMix",
    "mix_rgb": "ShaderNodeMixRGB",
    "color_ramp": "ShaderNodeValToRGB",
    "noise": "ShaderNodeTexNoise",
    "checker": "ShaderNodeTexChecker",
    "emission": "ShaderNodeEmission",
    "hue_saturation": "ShaderNodeHueSaturation",
    "bright_contrast": "ShaderNodeBrightContrast",
    "invert": "ShaderNodeInvert",
    "gamma": "ShaderNodeGamma",
    "separate_color": "ShaderNodeSeparateColor",
    "value": "ShaderNodeValue",
    "rgb": "ShaderNodeRGB",
    "map_range": "ShaderNodeMapRange",
    "attribute": "ShaderNodeAttribute",
    "output": "ShaderNodeOutputMaterial",
    "material_output": "ShaderNodeOutputMaterial",
}


def principled_node(mat, required=True):
    if not mat.use_nodes or mat.node_tree is None:
        if required:
            raise BridgeError(
                f"Material '{mat.name}' does not use nodes.", "no_node_tree")
        return None
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    if required:
        raise BridgeError(
            f"Material '{mat.name}' has no Principled BSDF node. Use "
            "get_material_nodes to inspect its node graph.",
            "no_principled_node")
    return None


def _socket_value(socket):
    try:
        value = socket.default_value
    except Exception:
        return None
    if hasattr(value, "__len__"):
        return common.rvec(value, 4)
    return common.r(value, 5)


def material_summary(mat, include_nodes=False):
    data = {
        "name": mat.name,
        "use_nodes": bool(mat.use_nodes),
        "users": mat.users,
        "blend_method": getattr(mat, "blend_method", None),
        "surface_render_method": getattr(mat, "surface_render_method", None),
        "use_backface_culling": bool(getattr(mat, "use_backface_culling", False)),
        "viewport_color": common.rvec(mat.diffuse_color, 4),
        "objects": [o.name for o in bpy.data.objects
                    if any(s.material is mat for s in o.material_slots)],
    }

    bsdf = principled_node(mat, required=False)
    if bsdf is not None:
        principled = {}
        for friendly, (socket_name, _kind) in PRINCIPLED_MAP.items():
            if friendly in ("color", "transmission"):
                continue  # aliases
            socket = bsdf.inputs.get(socket_name)
            if socket is None:
                continue
            entry = {"value": _socket_value(socket)}
            if socket.is_linked:
                entry["linked_from"] = socket.links[0].from_node.name
            principled[friendly] = entry
        data["principled"] = principled
        data["principled_node"] = bsdf.name

    if include_nodes and mat.use_nodes and mat.node_tree:
        data["nodes"] = [node_info(n) for n in mat.node_tree.nodes]
        data["links"] = [
            {
                "from_node": link.from_node.name,
                "from_socket": link.from_socket.name,
                "to_node": link.to_node.name,
                "to_socket": link.to_socket.name,
            }
            for link in mat.node_tree.links
        ]
    return data


def node_info(node):
    info = {
        "name": node.name,
        "type": node.type,
        "bl_idname": node.bl_idname,
        "label": node.label,
        "location": [common.r(node.location[0], 1), common.r(node.location[1], 1)],
        "inputs": [
            {
                "name": s.name,
                "type": s.type,
                "linked": bool(s.is_linked),
                "value": _socket_value(s) if not s.is_linked else None,
            }
            for s in node.inputs
        ],
        "outputs": [{"name": s.name, "type": s.type, "linked": bool(s.is_linked)}
                    for s in node.outputs],
    }
    if node.bl_idname == "ShaderNodeTexImage":
        info["image"] = node.image.name if node.image else None
        info["interpolation"] = node.interpolation
        info["extension"] = node.extension
        if node.image:
            info["colorspace"] = node.image.colorspace_settings.name
    if node.bl_idname == "ShaderNodeNormalMap":
        info["uv_map"] = node.uv_map
    return info


# --------------------------------------------------------------------------
# Material CRUD
# --------------------------------------------------------------------------

@action("create_material")
def create_material(params):
    """Create a Principled BSDF material.

    Colors are [r, g, b] or [r, g, b, a] in 0..1 linear space.
    """
    name = str(params.get("name") or "AI_Material")
    if name in bpy.data.materials and not common.as_bool(
            params.get("reuse_existing"), False):
        raise BridgeError(
            f"A material named '{name}' already exists. Pass "
            "reuse_existing=true to reuse it, or use set_material_properties.",
            "material_exists")

    mat = bpy.data.materials.get(name)
    created = mat is None
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    properties = dict(params.get("properties") or {})
    for key in list(PRINCIPLED_MAP) + ["blend_method", "surface_render_method",
                                       "use_backface_culling"]:
        if key in params and key not in properties:
            properties[key] = params[key]

    if properties:
        _apply_properties(mat, properties)
    else:
        _sync_viewport_color(mat)

    if params.get("assign_to"):
        targets = params["assign_to"]
        if isinstance(targets, str):
            targets = [targets]
        for target in targets:
            _assign(common.get_object(target), mat, replace=True)

    return {"material": material_summary(mat), "created": created}


@action("get_material")
def get_material(params):
    mat = common.get_material(params.get("name"))
    return {"material": material_summary(
        mat, include_nodes=common.as_bool(params.get("include_nodes"), False))}


@action("set_material_properties")
def set_material_properties(params):
    """Update Principled BSDF properties and material render settings."""
    mat = common.get_material(params.get("name"))
    properties = dict(params.get("properties") or {})
    for key in list(PRINCIPLED_MAP) + ["blend_method", "surface_render_method",
                                       "use_backface_culling"]:
        if key in params and key not in properties:
            properties[key] = params[key]
    if not properties:
        raise BridgeError(
            "Provide 'properties' (e.g. {\"base_color\": [0.8,0.1,0.1], "
            "\"roughness\": 0.4}).", "invalid_parameter")
    changed = _apply_properties(mat, properties)
    return {"material": material_summary(mat), "changed": changed}


def _apply_properties(mat, properties):
    mat.use_nodes = True
    bsdf = principled_node(mat)
    changed = []

    for key, value in properties.items():
        lowered = str(key).lower()

        if lowered == "blend_method":
            allowed = [e.identifier for e in
                       mat.bl_rna.properties["blend_method"].enum_items]
            upper = str(value).upper()
            if upper not in allowed:
                raise BridgeError(f"blend_method must be one of {allowed}.",
                                  "invalid_parameter")
            mat.blend_method = upper
            changed.append(lowered)
            continue

        if lowered == "surface_render_method" and hasattr(mat, "surface_render_method"):
            allowed = [e.identifier for e in
                       mat.bl_rna.properties["surface_render_method"].enum_items]
            upper = str(value).upper()
            if upper not in allowed:
                raise BridgeError(
                    f"surface_render_method must be one of {allowed}.",
                    "invalid_parameter")
            mat.surface_render_method = upper
            changed.append(lowered)
            continue

        if lowered == "use_backface_culling":
            mat.use_backface_culling = common.as_bool(value)
            changed.append(lowered)
            continue

        if lowered not in PRINCIPLED_MAP:
            raise BridgeError(
                f"Unknown material property '{key}'. Supported: "
                f"{sorted(set(PRINCIPLED_MAP))}, blend_method, "
                "surface_render_method, use_backface_culling.",
                "invalid_parameter")

        socket_name, kind = PRINCIPLED_MAP[lowered]
        socket = bsdf.inputs.get(socket_name)
        if socket is None:
            raise BridgeError(
                f"This Blender build's Principled BSDF has no '{socket_name}' "
                "input.", "unsupported_property")
        if socket.is_linked:
            raise BridgeError(
                f"'{socket_name}' is driven by node "
                f"'{socket.links[0].from_node.name}'. Disconnect it first or "
                "edit the source node.", "socket_linked")

        if kind == "color":
            socket.default_value = common.as_color(value, field=key)
        elif kind == "factor":
            socket.default_value = common.clamp(float(value), 0.0, 1.0)
        else:
            socket.default_value = float(value)
        changed.append(lowered)

    _sync_viewport_color(mat)
    return changed


def _sync_viewport_color(mat):
    """Keep the solid-view colour in step with base colour and alpha."""
    bsdf = principled_node(mat, required=False)
    if bsdf is None:
        return
    base = bsdf.inputs.get("Base Color")
    alpha = bsdf.inputs.get("Alpha")
    if base is None or base.is_linked:
        return
    color = list(base.default_value)[:3]
    alpha_value = 1.0
    if alpha is not None and not alpha.is_linked:
        alpha_value = float(alpha.default_value)
    mat.diffuse_color = (color[0], color[1], color[2], alpha_value)
    try:
        metallic = bsdf.inputs.get("Metallic")
        roughness = bsdf.inputs.get("Roughness")
        if metallic is not None and not metallic.is_linked:
            mat.metallic = float(metallic.default_value)
        if roughness is not None and not roughness.is_linked:
            mat.roughness = float(roughness.default_value)
    except Exception:
        pass


# --------------------------------------------------------------------------
# Assignment
# --------------------------------------------------------------------------

def _assign(obj, mat, replace=True, slot_index=None):
    if not hasattr(obj.data, "materials"):
        raise BridgeError(
            f"Object '{obj.name}' (type {obj.type}) cannot hold materials.",
            "wrong_object_type")

    if slot_index is not None:
        if slot_index < 0 or slot_index >= len(obj.material_slots):
            raise BridgeError(
                f"'{obj.name}' has {len(obj.material_slots)} material slots; "
                f"slot {slot_index} does not exist.", "invalid_parameter")
        obj.material_slots[slot_index].material = mat
        return slot_index

    if replace:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        return 0

    for index, slot in enumerate(obj.material_slots):
        if slot.material is mat:
            return index
    obj.data.materials.append(mat)
    return len(obj.material_slots) - 1


@action("assign_material")
def assign_material(params):
    """Assign a material to one or more objects.

    replace=true (default) clears existing slots; replace=false appends.
    """
    mat = common.get_material(params.get("material"))
    names = params.get("names") or params.get("objects") or params.get("object") \
        or params.get("name")
    objects = common.resolve_target_objects({"objects": names}, "objects")
    replace = common.as_bool(params.get("replace"), True)
    slot_index = params.get("slot_index")
    if slot_index is not None:
        slot_index = int(slot_index)

    assigned = []
    for obj in objects:
        index = _assign(obj, mat, replace=replace, slot_index=slot_index)
        assigned.append({"object": obj.name, "slot": index})

    return {"material": mat.name, "assigned": assigned}


@action("remove_material")
def remove_material(params):
    """Remove a material from an object's slots, or delete the datablock.

    With 'object': clears that material from the object's slots.
    With delete_datablock=true: removes the material from the blend file.
    """
    mat = common.get_material(params.get("material") or params.get("name"))
    object_name = params.get("object")

    if object_name:
        obj = common.get_object(object_name)
        removed = []
        for index in reversed(range(len(obj.material_slots))):
            if obj.material_slots[index].material is mat:
                obj.data.materials.pop(index=index)
                removed.append(index)
        if not removed:
            raise BridgeError(
                f"'{obj.name}' does not use material '{mat.name}'.",
                "material_not_assigned")
        return {"object": obj.name, "material": mat.name,
                "removed_slots": removed,
                "material_slots": common.material_slot_info(obj)}

    if common.as_bool(params.get("delete_datablock"), False):
        name = mat.name
        users = mat.users
        bpy.data.materials.remove(mat)
        return {"deleted": name, "had_users": users}

    raise BridgeError(
        "Provide 'object' to unassign, or delete_datablock=true to delete the "
        "material entirely.", "invalid_parameter")


# --------------------------------------------------------------------------
# Node graph
# --------------------------------------------------------------------------

@action("get_material_nodes")
def get_material_nodes(params):
    mat = common.get_material(params.get("name") or params.get("material"))
    if not mat.use_nodes or mat.node_tree is None:
        return {"material": mat.name, "use_nodes": False, "nodes": [],
                "links": []}
    tree = mat.node_tree
    return {
        "material": mat.name,
        "use_nodes": True,
        "nodes": [node_info(n) for n in tree.nodes],
        "links": [
            {
                "from_node": link.from_node.name,
                "from_socket": link.from_socket.name,
                "to_node": link.to_node.name,
                "to_socket": link.to_socket.name,
            }
            for link in tree.links
        ],
        "active_output": next(
            (n.name for n in tree.nodes
             if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output),
            None),
    }


def _get_node(mat, name):
    if not mat.use_nodes or mat.node_tree is None:
        raise BridgeError(f"Material '{mat.name}' does not use nodes.",
                          "no_node_tree")
    node = mat.node_tree.nodes.get(name)
    if node is None:
        raise BridgeError(
            f"Material '{mat.name}' has no node named '{name}'.",
            "node_not_found",
            available=[n.name for n in mat.node_tree.nodes])
    return node


@action("create_node")
def create_node(params):
    """Add a shader node to a material.

    node_type accepts a friendly alias (image_texture, normal_map, mapping,
    color_ramp, ...) or a full bl_idname such as ShaderNodeTexImage.
    """
    mat = common.get_material(params.get("material"))
    mat.use_nodes = True
    requested = str(params.get("node_type") or "")
    bl_idname = NODE_ALIASES.get(requested.lower(), requested)

    if not hasattr(bpy.types, bl_idname):
        raise BridgeError(
            f"Unknown node type '{requested}'. Use one of the aliases "
            f"{sorted(NODE_ALIASES)} or an exact bl_idname.",
            "invalid_parameter")

    try:
        node = mat.node_tree.nodes.new(bl_idname)
    except RuntimeError as exc:
        raise BridgeError(f"Could not create node '{bl_idname}': {exc}",
                          "node_create_failed") from exc

    if params.get("name"):
        node.name = str(params["name"])
        node.label = str(params.get("label") or params["name"])
    if params.get("location") is not None:
        location = params["location"]
        node.location = (float(location[0]), float(location[1]))

    for key, value in (params.get("inputs") or {}).items():
        _set_socket(node, key, value)
    for key, value in (params.get("properties") or {}).items():
        if not hasattr(node, key):
            raise BridgeError(f"Node has no property '{key}'.",
                              "invalid_parameter")
        setattr(node, key, value)

    return {"material": mat.name, "node": node_info(node)}


def _set_socket(node, socket_key, value):
    socket = node.inputs.get(socket_key)
    if socket is None:
        try:
            socket = node.inputs[int(socket_key)]
        except (ValueError, IndexError, KeyError):
            raise BridgeError(
                f"Node '{node.name}' has no input '{socket_key}'. Inputs: "
                f"{[s.name for s in node.inputs]}", "invalid_parameter")
    if socket.is_linked:
        raise BridgeError(
            f"Input '{socket.name}' is linked; unlink it before setting a value.",
            "socket_linked")
    try:
        if hasattr(socket.default_value, "__len__"):
            length = len(socket.default_value)
            socket.default_value = common.as_color(
                value, field=socket.name, components=length)
        elif isinstance(socket.default_value, bool):
            socket.default_value = common.as_bool(value)
        elif isinstance(socket.default_value, int):
            socket.default_value = int(value)
        else:
            socket.default_value = float(value)
    except (TypeError, ValueError) as exc:
        raise BridgeError(f"Could not set input '{socket.name}': {exc}",
                          "invalid_parameter") from exc


@action("set_node_inputs")
def set_node_inputs(params):
    """Set default values on an existing node's unlinked inputs."""
    mat = common.get_material(params.get("material"))
    node = _get_node(mat, params.get("node"))
    inputs = params.get("inputs") or {}
    if not inputs:
        raise BridgeError("'inputs' is required.", "invalid_parameter")
    for key, value in inputs.items():
        _set_socket(node, key, value)
    return {"material": mat.name, "node": node_info(node)}


@action("connect_nodes")
def connect_nodes(params):
    """Link one node output to another node's input."""
    mat = common.get_material(params.get("material"))
    from_node = _get_node(mat, params.get("from_node"))
    to_node = _get_node(mat, params.get("to_node"))

    from_key = params.get("from_socket", 0)
    to_key = params.get("to_socket", 0)

    def _pick(collection, key, owner, direction):
        if isinstance(key, int) or (isinstance(key, str) and key.isdigit()):
            index = int(key)
            if index >= len(collection):
                raise BridgeError(
                    f"{owner.name} has {len(collection)} {direction}s.",
                    "invalid_parameter")
            return collection[index]
        socket = collection.get(key)
        if socket is None:
            raise BridgeError(
                f"Node '{owner.name}' has no {direction} '{key}'. Available: "
                f"{[s.name for s in collection]}", "invalid_parameter")
        return socket

    output = _pick(from_node.outputs, from_key, from_node, "output")
    target = _pick(to_node.inputs, to_key, to_node, "input")

    if common.as_bool(params.get("replace"), True):
        for link in list(target.links):
            mat.node_tree.links.remove(link)

    link = mat.node_tree.links.new(output, target)
    return {
        "material": mat.name,
        "link": {
            "from_node": from_node.name, "from_socket": output.name,
            "to_node": to_node.name, "to_socket": target.name,
        },
        "is_valid": bool(link.is_valid),
    }


@action("disconnect_node_input")
def disconnect_node_input(params):
    mat = common.get_material(params.get("material"))
    node = _get_node(mat, params.get("node"))
    socket_name = params.get("socket")
    socket = node.inputs.get(socket_name)
    if socket is None:
        raise BridgeError(f"No input '{socket_name}' on '{node.name}'.",
                          "invalid_parameter")
    count = len(socket.links)
    for link in list(socket.links):
        mat.node_tree.links.remove(link)
    return {"material": mat.name, "node": node.name, "socket": socket.name,
            "removed_links": count}


@action("delete_node")
def delete_node(params):
    mat = common.get_material(params.get("material"))
    node = _get_node(mat, params.get("node"))
    if node.bl_idname == "ShaderNodeOutputMaterial" and not common.as_bool(
            params.get("force"), False):
        raise BridgeError(
            "Refusing to delete the Material Output node (the material would "
            "render black). Pass force=true if you really mean it.",
            "unsafe_operation")
    name = node.name
    mat.node_tree.nodes.remove(node)
    return {"material": mat.name, "deleted": name}
