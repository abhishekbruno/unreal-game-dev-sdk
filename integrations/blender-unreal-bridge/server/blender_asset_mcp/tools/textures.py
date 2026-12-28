"""Image and texture tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_QUICK, Color, mcp, send

TextureRole = Literal["base_color", "roughness", "metallic", "normal", "alpha",
                      "emission", "ao", "displacement", "data"]


@mcp.tool()
def load_image(
    filepath: Annotated[
        str,
        Field(description="Path to the image. Must be inside the workspace "
                          "directory or next to the open .blend file.")],
    name: Annotated[str | None,
                    Field(default=None,
                          description="Rename the image datablock")] = None,
    role: Annotated[
        TextureRole | None,
        Field(default=None,
              description="What the map is for; data maps (normal, roughness, "
                          "metallic, ao) are set to Non-Color automatically")] = None,
    colorspace: Annotated[
        str | None,
        Field(default=None,
              description="Explicit colour space, e.g. 'sRGB' or 'Non-Color'")] = None,
    pack: Annotated[
        bool, Field(description="Embed the image in the blend file")] = False,
) -> dict:
    """Load an image file into Blender and report its metadata.

    Paths are validated: reads outside the workspace (or the open .blend file's
    folder) are refused unless the user enables it in the add-on preferences.
    """
    return send("load_image", timeout=TIMEOUT_DEFAULT, filepath=filepath,
                name=name, role=role, colorspace=colorspace, pack=pack)


@mcp.tool()
def create_image(
    name: str,
    width: Annotated[int, Field(ge=1, le=16384)] = 1024,
    height: Annotated[int | None, Field(default=None, ge=1, le=16384)] = None,
    color: Color = None,
    alpha: bool = True,
    colorspace: str | None = None,
) -> dict:
    """Create a blank generated image, for example as a bake target."""
    return send("create_image", timeout=TIMEOUT_DEFAULT, name=name, width=width,
                height=height, color=color, alpha=alpha, colorspace=colorspace)


@mcp.tool()
def get_image(name: str) -> dict:
    """Metadata for one image datablock: resolution, depth, colour space, path."""
    return send("get_image", timeout=TIMEOUT_QUICK, name=name)


@mcp.tool()
def create_image_texture_node(
    material: Annotated[str, Field(description="Material to add the node to")],
    image: Annotated[
        str | None,
        Field(default=None,
              description="Name of an already loaded image")] = None,
    filepath: Annotated[
        str | None,
        Field(default=None,
              description="Load this file instead (same path rules as "
                          "load_image)")] = None,
    role: Annotated[
        TextureRole | None,
        Field(default=None,
              description="Determines the Principled input it is wired to and "
                          "the colour space. 'normal' inserts a Normal Map node "
                          "automatically.")] = None,
    name: str | None = None,
    connect: Annotated[
        bool, Field(description="Wire it into the Principled BSDF")] = True,
    connect_to: Annotated[
        str | None,
        Field(default=None,
              description="Override the target socket, e.g. 'Base Color'")] = None,
    location: Annotated[list[float] | None,
                        Field(default=None, min_length=2, max_length=2)] = None,
    interpolation: Literal["Linear", "Closest", "Cubic", "Smart"] | None = None,
    extension: Literal["REPEAT", "EXTEND", "CLIP", "MIRROR"] | None = None,
) -> dict:
    """Add an Image Texture node and wire it into the material.

    Give either `image` (already loaded) or `filepath`. With role='normal' the
    image is set to Non-Color and routed through a Normal Map node, which is
    what game normal maps need.
    """
    if not image and not filepath:
        return {"ok": False,
                "error": "Give either 'image' (a loaded image name) or "
                         "'filepath'.",
                "error_type": "invalid_parameter"}
    return send("create_image_texture_node", timeout=TIMEOUT_DEFAULT,
                material=material, image=image, filepath=filepath, role=role,
                name=name, connect=connect, connect_to=connect_to,
                location=location, interpolation=interpolation,
                extension=extension)


@mcp.tool()
def set_node_image(material: str, node: str, image: str) -> dict:
    """Point an existing Image Texture node at a different image."""
    return send("set_node_image", timeout=TIMEOUT_DEFAULT, material=material,
                node=node, image=image)
