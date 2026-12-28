"""Material and shader-node tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_QUICK, Color, Names, mcp, send

NodeType = Literal[
    "image_texture", "normal_map", "bump", "mapping", "tex_coord", "uv_map",
    "mix_color", "mix_rgb", "color_ramp", "noise", "checker", "emission",
    "hue_saturation", "bright_contrast", "invert", "gamma", "separate_color",
    "value", "rgb", "map_range", "attribute", "principled", "output",
]


@mcp.tool()
def create_material(
    name: Annotated[str, Field(description="Material name")],
    base_color: Color = None,
    metallic: Annotated[
        float | None,
        Field(default=None, ge=0.0, le=1.0,
              description="0 for non-metals, 1 for bare metal. Values in "
                          "between are physically wrong for game PBR.")] = None,
    roughness: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    ior: Annotated[
        float | None,
        Field(default=None, ge=1.0, le=4.0,
              description="Index of refraction; 1.45 glass, 1.5 plastic")] = None,
    alpha: Annotated[
        float | None,
        Field(default=None, ge=0.0, le=1.0,
              description="Below 1 also needs blend_method='BLENDED'")] = None,
    emission_color: Color = None,
    emission_strength: Annotated[float | None, Field(default=None, ge=0.0)] = None,
    blend_method: Annotated[
        Literal["OPAQUE", "CLIP", "HASHED", "BLENDED"] | None,
        Field(default=None,
              description="Transparency handling in EEVEE")] = None,
    use_backface_culling: bool | None = None,
    assign_to: Annotated[
        list[str] | None,
        Field(default=None,
              description="Objects to assign the new material to immediately")] = None,
    reuse_existing: Annotated[
        bool,
        Field(description="Reuse a material of this name instead of failing")] = False,
) -> dict:
    """Create a Principled BSDF material.

    Colors are [r, g, b] or [r, g, b, a] floats in 0..1 LINEAR space -- not
    0-255 and not sRGB hex. Returns the material's resulting properties.
    """
    properties = {}
    for key, value in (("base_color", base_color), ("metallic", metallic),
                       ("roughness", roughness), ("ior", ior),
                       ("alpha", alpha), ("emission_color", emission_color),
                       ("emission_strength", emission_strength),
                       ("blend_method", blend_method),
                       ("use_backface_culling", use_backface_culling)):
        if value is not None:
            properties[key] = value

    return send("create_material", timeout=TIMEOUT_DEFAULT, name=name,
                properties=properties or None, assign_to=assign_to,
                reuse_existing=reuse_existing)


@mcp.tool()
def get_material(
    name: str,
    include_nodes: Annotated[
        bool, Field(description="Include the full node graph")] = False,
) -> dict:
    """A material's Principled BSDF values, render settings and users."""
    return send("get_material", timeout=TIMEOUT_QUICK, name=name,
                include_nodes=include_nodes)


@mcp.tool()
def set_material_properties(
    name: Annotated[str, Field(description="Material to change")],
    base_color: Color = None,
    metallic: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    roughness: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    ior: Annotated[float | None, Field(default=None, ge=1.0, le=4.0)] = None,
    alpha: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    emission_color: Color = None,
    emission_strength: Annotated[float | None, Field(default=None, ge=0.0)] = None,
    transmission: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    coat_weight: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    sheen_weight: Annotated[float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    specular_ior_level: Annotated[
        float | None, Field(default=None, ge=0.0, le=1.0)] = None,
    blend_method: Literal["OPAQUE", "CLIP", "HASHED", "BLENDED"] | None = None,
    use_backface_culling: bool | None = None,
) -> dict:
    """Update Principled BSDF properties on an existing material.

    Fails clearly if a property is driven by a texture node -- edit that node
    instead, or disconnect it first.
    """
    properties = {}
    for key, value in (
        ("base_color", base_color), ("metallic", metallic),
        ("roughness", roughness), ("ior", ior), ("alpha", alpha),
        ("emission_color", emission_color),
        ("emission_strength", emission_strength),
        ("transmission", transmission), ("coat_weight", coat_weight),
        ("sheen_weight", sheen_weight),
        ("specular_ior_level", specular_ior_level),
        ("blend_method", blend_method),
        ("use_backface_culling", use_backface_culling),
    ):
        if value is not None:
            properties[key] = value

    if not properties:
        return {"ok": False, "error": "Nothing to change: pass at least one "
                                      "property.", "error_type": "invalid_parameter"}
    return send("set_material_properties", timeout=TIMEOUT_DEFAULT, name=name,
                properties=properties)


@mcp.tool()
def assign_material(
    material: Annotated[str, Field(description="Material name")],
    names: Names = None,
    replace: Annotated[
        bool,
        Field(description="Clear existing slots first; False appends a slot")] = True,
    slot_index: Annotated[
        int | None,
        Field(default=None, ge=0,
              description="Write into this existing slot instead")] = None,
) -> dict:
    """Assign a material to objects.

    By default this replaces every existing slot, which is what a single-material
    game prop wants. Pass replace=false to add a second material slot instead --
    each extra slot is an extra draw call in most engines.
    """
    return send("assign_material", timeout=TIMEOUT_DEFAULT, material=material,
                names=names, replace=replace, slot_index=slot_index)


@mcp.tool()
def remove_material(
    material: str,
    object: Annotated[
        str | None,
        Field(default=None,
              description="Remove the material from this object's slots")] = None,
    delete_datablock: Annotated[
        bool,
        Field(description="Delete the material from the blend file entirely")] = False,
) -> dict:
    """Unassign a material from an object, or delete the material datablock."""
    return send("remove_material", timeout=TIMEOUT_DEFAULT, material=material,
                object=object, delete_datablock=delete_datablock)


@mcp.tool()
def get_material_nodes(name: str) -> dict:
    """The material's full shader node graph: nodes, their socket values and
    every link. Read this before rewiring anything."""
    return send("get_material_nodes", timeout=TIMEOUT_QUICK, name=name)


@mcp.tool()
def create_node(
    material: str,
    node_type: Annotated[NodeType, Field(description="Which shader node to add")],
    name: Annotated[str | None,
                    Field(default=None,
                          description="Name for the node; used to reference it "
                                      "in connect_nodes")] = None,
    location: Annotated[
        list[float] | None,
        Field(default=None, min_length=2, max_length=2,
              description="[x, y] position in the shader editor")] = None,
    inputs: Annotated[
        dict | None,
        Field(default=None,
              description="Default values for unlinked inputs, keyed by socket "
                          "name, e.g. {\"Scale\": 12.0}")] = None,
) -> dict:
    """Add a shader node to a material."""
    return send("create_node", timeout=TIMEOUT_DEFAULT, material=material,
                node_type=node_type, name=name, location=location,
                inputs=inputs)


@mcp.tool()
def set_node_inputs(material: str, node: str, inputs: dict) -> dict:
    """Set default values on a node's unlinked input sockets, keyed by socket
    name."""
    return send("set_node_inputs", timeout=TIMEOUT_DEFAULT, material=material,
                node=node, inputs=inputs)


@mcp.tool()
def connect_nodes(
    material: str,
    from_node: str,
    to_node: str,
    from_socket: Annotated[
        str, Field(description="Output socket name, e.g. 'Color'")] = "0",
    to_socket: Annotated[
        str, Field(description="Input socket name, e.g. 'Base Color'")] = "0",
    replace: Annotated[
        bool, Field(description="Drop any existing link into that input")] = True,
) -> dict:
    """Link one node's output to another node's input.

    Socket names come from get_material_nodes; a numeric string selects by
    index.
    """
    return send("connect_nodes", timeout=TIMEOUT_DEFAULT, material=material,
                from_node=from_node, to_node=to_node, from_socket=from_socket,
                to_socket=to_socket, replace=replace)


@mcp.tool()
def disconnect_node_input(material: str, node: str, socket: str) -> dict:
    """Remove every link feeding one input socket."""
    return send("disconnect_node_input", timeout=TIMEOUT_DEFAULT,
                material=material, node=node, socket=socket)


@mcp.tool()
def delete_node(material: str, node: str, force: bool = False) -> dict:
    """Delete a shader node. Refuses the Material Output node unless forced."""
    return send("delete_node", timeout=TIMEOUT_DEFAULT, material=material,
                node=node, force=force)
