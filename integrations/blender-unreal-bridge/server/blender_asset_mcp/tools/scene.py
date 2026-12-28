"""Scene inspection tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_QUICK, mcp, send

ObjectType = Literal["MESH", "CURVE", "SURFACE", "META", "FONT", "ARMATURE",
                     "LATTICE", "EMPTY", "LIGHT", "CAMERA", "SPEAKER",
                     "VOLUME", "GREASEPENCIL"]


@mcp.tool()
def get_scene_info() -> dict:
    """Overview of the current Blender scene: every object with its type and
    location, counts by type, total vertices/triangles, active camera,
    selection, collections, materials, render settings and world bounds.

    Call this before modelling so you know what is already there.
    """
    return send("scene_info", timeout=TIMEOUT_DEFAULT)


@mcp.tool()
def list_objects(
    type: ObjectType | None = None,
    name_contains: Annotated[
        str | None,
        Field(default=None, description="Case-insensitive substring filter")] = None,
    collection: Annotated[
        str | None,
        Field(default=None, description="Limit to one collection")] = None,
) -> dict:
    """List scene objects with name, type, location, size and visibility.

    Lighter than get_scene_info when you only need names of one kind.
    """
    return send("list_objects", timeout=TIMEOUT_QUICK, type=type,
                name_contains=name_contains, collection=collection)


@mcp.tool()
def get_object(
    name: Annotated[str, Field(description="Exact object name")],
    include_mesh_stats: Annotated[
        bool,
        Field(description="Include vertex/edge/face/triangle counts, UV layers, "
                          "materials and modifiers for mesh objects")] = True,
) -> dict:
    """Everything about one object: transform (rotation in degrees), dimensions,
    visibility, collections, parent and children, material slots, world bounds,
    and for meshes the geometry statistics, UV layers and modifier stack.

    Returns statistics, not raw mesh arrays -- use get_mesh_data for those.
    """
    return send("get_object", timeout=TIMEOUT_DEFAULT, name=name,
                include_mesh_stats=include_mesh_stats)


@mcp.tool()
def get_selected_objects() -> dict:
    """The current selection and the active object."""
    return send("get_selected_objects", timeout=TIMEOUT_QUICK)


@mcp.tool()
def get_active_object() -> dict:
    """The active object in full detail, or null when nothing is active."""
    return send("get_active_object", timeout=TIMEOUT_QUICK)


@mcp.tool()
def list_collections() -> dict:
    """Collection tree with object membership and visibility flags."""
    return send("list_collections", timeout=TIMEOUT_QUICK)


@mcp.tool()
def list_materials() -> dict:
    """Every material in the blend file with its users and blend settings."""
    return send("list_materials", timeout=TIMEOUT_QUICK)


@mcp.tool()
def list_cameras() -> dict:
    """Every camera with transform, lens, field of view and clipping range."""
    return send("list_cameras", timeout=TIMEOUT_QUICK)


@mcp.tool()
def list_lights() -> dict:
    """Every light with type, energy, colour and type-specific settings."""
    return send("list_lights", timeout=TIMEOUT_QUICK)


@mcp.tool()
def list_images() -> dict:
    """Every image datablock: path, resolution, colour space and usage."""
    return send("list_images", timeout=TIMEOUT_QUICK)


@mcp.tool()
def get_mesh_data(
    name: Annotated[str, Field(description="Mesh object name")],
    limit: Annotated[
        int,
        Field(description="Refuse if the mesh has more vertices than this",
              ge=1, le=20000)] = 2000,
) -> dict:
    """Raw vertex/edge/face arrays for a mesh.

    Only for small meshes you need to reason about vertex by vertex; it refuses
    meshes above `limit`. For size, topology and material information use
    get_object or analyze_game_asset instead.
    """
    return send("get_mesh_data", timeout=TIMEOUT_DEFAULT, name=name, limit=limit)
