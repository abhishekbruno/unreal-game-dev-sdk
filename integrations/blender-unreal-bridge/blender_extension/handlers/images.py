"""Image and texture-node actions.

Every filesystem read goes through workspace.resolve_input(), which restricts
loading to the workspace, the open .blend file's directory, or -- only if the
user opted in -- anywhere.
"""

import bpy

from .. import workspace
from ..dispatch import action, BridgeError
from . import common
from .materials import node_info, _get_node

# Texture maps that must be sampled as raw data, not colour.
NON_COLOR_ROLES = {"normal", "roughness", "metallic", "metalness", "ao",
                   "ambient_occlusion", "displacement", "height", "bump",
                   "specular", "opacity", "alpha", "orm", "data"}


def image_info(image):
    filepath = image.filepath or ""
    return {
        "name": image.name,
        "filepath": filepath or None,
        "abspath": bpy.path.abspath(filepath) if filepath else None,
        "width": image.size[0],
        "height": image.size[1],
        "channels": image.channels,
        "depth": image.depth,
        "is_float": bool(image.is_float),
        "has_data": bool(image.has_data),
        "source": image.source,
        "file_format": image.file_format,
        "colorspace": image.colorspace_settings.name,
        "alpha_mode": image.alpha_mode,
        "users": image.users,
        "is_packed": bool(image.packed_file),
    }


@action("load_image")
def load_image(params):
    """Load an image file into the blend file.

    The path must be inside the workspace or next to the open .blend file.
    Set colorspace='Non-Color' (or role='normal'/'roughness'/...) for data maps.
    """
    raw_path = params.get("filepath") or params.get("path")
    if not raw_path:
        raise BridgeError("'filepath' is required.", "invalid_parameter")

    try:
        path = workspace.resolve_input(raw_path)
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    if not path.exists():
        raise BridgeError(f"File not found: {path}", "file_not_found")
    if not path.is_file():
        raise BridgeError(f"Not a file: {path}", "invalid_parameter")

    check_existing = common.as_bool(params.get("reuse_existing"), True)
    try:
        image = bpy.data.images.load(str(path), check_existing=check_existing)
    except RuntimeError as exc:
        raise BridgeError(
            f"Blender could not load '{path.name}': {exc}", "image_load_failed"
        ) from exc

    if params.get("name"):
        image.name = str(params["name"])

    colorspace = params.get("colorspace")
    role = str(params.get("role") or "").lower()
    if colorspace is None and role in NON_COLOR_ROLES:
        colorspace = "Non-Color"
    if colorspace:
        try:
            image.colorspace_settings.name = str(colorspace)
        except TypeError as exc:
            raise BridgeError(
                f"Unknown colorspace '{colorspace}'. Common values: 'sRGB', "
                f"'Non-Color'. ({exc})", "invalid_parameter") from exc

    if common.as_bool(params.get("pack"), False):
        try:
            image.pack()
        except RuntimeError as exc:
            raise BridgeError(f"Could not pack image: {exc}", "image_pack_failed") from exc

    return {"image": image_info(image)}


@action("create_image")
def create_image(params):
    """Create a blank generated image (e.g. a bake target)."""
    name = str(params.get("name") or "AI_Image")
    width = common.clamp(int(params.get("width", 1024)), 1, 16384)
    height = common.clamp(int(params.get("height", width)), 1, 16384)
    alpha = common.as_bool(params.get("alpha"), True)
    color = common.as_color(params.get("color"), (0.0, 0.0, 0.0, 1.0), "color")

    image = bpy.data.images.new(name, width=width, height=height, alpha=alpha,
                                float_buffer=common.as_bool(params.get("float_buffer"), False))
    image.generated_color = color
    if params.get("colorspace"):
        try:
            image.colorspace_settings.name = str(params["colorspace"])
        except TypeError as exc:
            raise BridgeError(f"Unknown colorspace: {exc}", "invalid_parameter") from exc
    return {"image": image_info(image)}


@action("get_image")
def get_image(params):
    name = params.get("name")
    image = bpy.data.images.get(name)
    if image is None:
        raise BridgeError(f"No image named '{name}'.", "image_not_found")
    return {"image": image_info(image)}


@action("create_image_texture_node")
def create_image_texture_node(params):
    """Add an Image Texture node to a material and load/attach an image.

    Give either image (an already loaded image's name) or filepath (loaded via
    the same path validation as load_image). connect_to defaults to wiring the
    node into the Principled BSDF socket implied by 'role'.
    """
    mat = common.get_material(params.get("material"))
    mat.use_nodes = True
    tree = mat.node_tree

    image = None
    if params.get("image"):
        image = bpy.data.images.get(params["image"])
        if image is None:
            raise BridgeError(f"No image named '{params['image']}'. Load it "
                              "with load_image first.", "image_not_found")
    elif params.get("filepath"):
        loaded = load_image({
            "filepath": params["filepath"],
            "colorspace": params.get("colorspace"),
            "role": params.get("role"),
        })
        image = bpy.data.images.get(loaded["image"]["name"])

    role = str(params.get("role") or "").lower()

    node = tree.nodes.new("ShaderNodeTexImage")
    node.name = str(params.get("name") or (f"TEX_{role}" if role else "Image Texture"))
    node.label = node.name
    if image is not None:
        node.image = image
        if role in NON_COLOR_ROLES and not params.get("colorspace"):
            try:
                image.colorspace_settings.name = "Non-Color"
            except TypeError:
                pass

    if params.get("location") is not None:
        location = params["location"]
        node.location = (float(location[0]), float(location[1]))
    else:
        offset = len([n for n in tree.nodes if n.bl_idname == "ShaderNodeTexImage"])
        node.location = (-700.0, 300.0 - 300.0 * offset)

    if params.get("interpolation"):
        node.interpolation = str(params["interpolation"]).title()
    if params.get("extension"):
        node.extension = str(params["extension"]).upper()

    connected = None
    if common.as_bool(params.get("connect"), True):
        connected = _auto_connect(mat, node, role, params.get("connect_to"))

    return {"material": mat.name, "node": node_info(node),
            "connected_to": connected,
            "image": image_info(image) if image else None}


ROLE_SOCKETS = {
    "base_color": "Base Color",
    "color": "Base Color",
    "albedo": "Base Color",
    "diffuse": "Base Color",
    "roughness": "Roughness",
    "metallic": "Metallic",
    "metalness": "Metallic",
    "alpha": "Alpha",
    "opacity": "Alpha",
    "emission": "Emission Color",
    "emissive": "Emission Color",
    "normal": "Normal",
}


def _auto_connect(mat, tex_node, role, explicit_socket):
    """Wire an image texture into the Principled BSDF.

    Normal maps get a Normal Map node inserted automatically.
    """
    from .materials import principled_node

    bsdf = principled_node(mat, required=False)
    if bsdf is None:
        return None

    socket_name = explicit_socket or ROLE_SOCKETS.get(role)
    if not socket_name:
        return None

    target = bsdf.inputs.get(socket_name)
    if target is None:
        raise BridgeError(f"Principled BSDF has no '{socket_name}' input.",
                          "invalid_parameter")

    tree = mat.node_tree
    source_socket = tex_node.outputs["Color"]
    if socket_name == "Alpha":
        source_socket = tex_node.outputs["Alpha"]

    if socket_name == "Normal":
        normal_node = tree.nodes.new("ShaderNodeNormalMap")
        normal_node.name = "NORMAL_MAP"
        normal_node.location = (tex_node.location[0] + 300,
                                tex_node.location[1])
        tree.links.new(tex_node.outputs["Color"], normal_node.inputs["Color"])
        source_socket = normal_node.outputs["Normal"]

    for link in list(target.links):
        tree.links.remove(link)
    tree.links.new(source_socket, target)
    return socket_name


@action("set_node_image")
def set_node_image(params):
    """Point an existing Image Texture node at a different image."""
    mat = common.get_material(params.get("material"))
    node = _get_node(mat, params.get("node"))
    if node.bl_idname != "ShaderNodeTexImage":
        raise BridgeError(f"Node '{node.name}' is not an Image Texture node.",
                          "wrong_node_type")
    image = bpy.data.images.get(params.get("image"))
    if image is None:
        raise BridgeError(f"No image named '{params.get('image')}'.",
                          "image_not_found")
    node.image = image
    return {"material": mat.name, "node": node_info(node)}
