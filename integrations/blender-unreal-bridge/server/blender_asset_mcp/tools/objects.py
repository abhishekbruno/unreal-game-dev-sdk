"""Object creation and organisation tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import (
    TIMEOUT_DEFAULT,
    TIMEOUT_HEAVY,
    TIMEOUT_QUICK,
    Color,  # noqa: F401  (kept for symmetry with other modules)
    Names,
    Rotation,
    Vec3,
    mcp,
    send,
)

Primitive = Literal["cube", "sphere", "uv_sphere", "ico_sphere", "cylinder",
                    "cone", "plane", "torus", "circle", "grid", "monkey"]


@mcp.tool()
def create_primitive(
    primitive: Annotated[Primitive, Field(description="Which primitive to add")],
    name: Annotated[str | None,
                    Field(default=None,
                          description="Name for the new object")] = None,
    location: Vec3 = None,
    rotation: Rotation = None,
    scale: Vec3 = None,
    collection: Annotated[
        str | None,
        Field(default=None,
              description="Collection to put it in; created if missing")] = None,
    radius: Annotated[float | None, Field(default=None, gt=0)] = None,
    size: Annotated[float | None,
                    Field(default=None, gt=0,
                          description="Edge length for cube/plane/grid")] = None,
    depth: Annotated[float | None,
                     Field(default=None, gt=0,
                           description="Height for cylinder/cone")] = None,
    vertices: Annotated[int | None,
                        Field(default=None, ge=3, le=512,
                              description="Radial segments for cylinder/cone/"
                                          "circle")] = None,
    segments: Annotated[int | None,
                        Field(default=None, ge=3, le=512,
                              description="UV sphere longitude segments")] = None,
    ring_count: Annotated[int | None,
                          Field(default=None, ge=3, le=512,
                                description="UV sphere latitude rings")] = None,
    subdivisions: Annotated[int | None,
                            Field(default=None, ge=1, le=7,
                                  description="Ico sphere subdivisions")] = None,
    shade_smooth: bool = False,
) -> dict:
    """Add a primitive mesh object to the scene.

    Rotation is in DEGREES. Sizes are radius/size/depth in Blender units; the
    primitive-specific options are ignored by primitives that do not have them.
    Returns the created object's full record.
    """
    return send("create_primitive", timeout=TIMEOUT_DEFAULT,
                primitive=primitive, name=name, location=location,
                rotation=rotation, scale=scale, collection=collection,
                radius=radius, size=size, depth=depth, vertices=vertices,
                segments=segments, ring_count=ring_count,
                subdivisions=subdivisions, shade_smooth=shade_smooth)


@mcp.tool()
def create_cube(
    name: str = "AI_Cube",
    x: float = 0.0,
    y: float = 0.0,
    z: float = 0.0,
    size: Annotated[float | None, Field(default=None, gt=0)] = None,
) -> dict:
    """Create a cube at (x, y, z).

    Kept for compatibility with the original bridge; create_primitive is the
    general tool and takes rotation, scale and collection too.
    """
    return send("create_cube", timeout=TIMEOUT_DEFAULT, name=name,
                location=[x, y, z], size=size)


@mcp.tool()
def create_empty(
    name: str = "Empty",
    location: Vec3 = None,
    rotation: Rotation = None,
    display_type: Literal["PLAIN_AXES", "ARROWS", "SINGLE_ARROW", "CUBE",
                          "SPHERE", "CONE", "IMAGE"] = "PLAIN_AXES",
    display_size: Annotated[float, Field(gt=0)] = 1.0,
    collection: str | None = None,
) -> dict:
    """Create an Empty. Useful as a parent, a pivot, or the offset target of an
    Array modifier."""
    return send("create_empty", timeout=TIMEOUT_QUICK, name=name,
                location=location, rotation=rotation,
                display_type=display_type, display_size=display_size,
                collection=collection)


@mcp.tool()
def delete_object(
    name: Annotated[str, Field(description="Object to delete")],
    delete_children: bool = False,
) -> dict:
    """Delete one object. DESTRUCTIVE -- make a checkpoint first if it matters."""
    return send("delete_object", timeout=TIMEOUT_DEFAULT, name=name,
                delete_children=delete_children)


@mcp.tool()
def delete_objects(
    names: Annotated[list[str], Field(description="Objects to delete",
                                      min_length=1)],
    delete_children: bool = False,
) -> dict:
    """Delete several objects. DESTRUCTIVE -- make a checkpoint first."""
    return send("delete_objects", timeout=TIMEOUT_DEFAULT, names=names,
                delete_children=delete_children)


@mcp.tool()
def duplicate_object(
    name: Annotated[str, Field(description="Object to copy")],
    new_name: str | None = None,
    location: Vec3 = None,
    offset: Annotated[
        list[float] | None,
        Field(default=None, min_length=3, max_length=3,
              description="[x, y, z] added to the source location")] = None,
    rotation: Rotation = None,
    scale: Vec3 = None,
    linked: Annotated[
        bool,
        Field(description="Share mesh data with the original (edits affect "
                          "both)")] = False,
    collection: str | None = None,
) -> dict:
    """Duplicate an object, optionally moving the copy."""
    return send("duplicate_object", timeout=TIMEOUT_DEFAULT, name=name,
                new_name=new_name, location=location, offset=offset,
                rotation=rotation, scale=scale, linked=linked,
                collection=collection)


@mcp.tool()
def rename_object(
    name: str,
    new_name: str,
    rename_data: Annotated[
        bool, Field(description="Rename the mesh datablock too")] = True,
) -> dict:
    """Rename an object. Blender appends .001 if the name is taken."""
    return send("rename_object", timeout=TIMEOUT_QUICK, name=name,
                new_name=new_name, rename_data=rename_data)


@mcp.tool()
def set_active_object(name: str, select: bool = True) -> dict:
    """Make an object active. Many operators act on the active object."""
    return send("set_active_object", timeout=TIMEOUT_QUICK, name=name,
                select=select)


@mcp.tool()
def select_objects(
    names: Annotated[list[str], Field(description="Objects to select")],
    extend: Annotated[bool,
                      Field(description="Add to the selection instead of "
                                        "replacing it")] = False,
    active: Annotated[str | None,
                      Field(default=None,
                            description="Which of them becomes active")] = None,
) -> dict:
    """Set the selection. Tools that default to "the selection" use this."""
    return send("select_objects", timeout=TIMEOUT_QUICK, names=names,
                extend=extend, active=active)


@mcp.tool()
def deselect_all() -> dict:
    """Clear the selection.

    Worth doing before export or a tool that falls back to "the selection", so
    a stale selection cannot pull in objects you did not mean to touch.
    """
    return send("deselect_all", timeout=TIMEOUT_QUICK)


@mcp.tool()
def hide_object(
    name: str,
    viewport: Annotated[bool, Field(description="Hide in the viewport")] = True,
    render: Annotated[bool, Field(description="Hide in renders too")] = False,
) -> dict:
    """Hide an object. Hidden objects are skipped by render_preview's auto
    framing."""
    return send("hide_object", timeout=TIMEOUT_QUICK, name=name,
                viewport=viewport, render=render)


@mcp.tool()
def show_object(name: str, render: bool = True) -> dict:
    """Unhide an object in the viewport and (by default) in renders."""
    return send("show_object", timeout=TIMEOUT_QUICK, name=name, render=render)


@mcp.tool()
def move_to_collection(
    names: Annotated[list[str], Field(min_length=1)],
    collection: Annotated[str, Field(description="Target collection name")],
    create: Annotated[bool,
                      Field(description="Create the collection if missing")] = True,
) -> dict:
    """Move objects into a collection, unlinking them from their current ones."""
    return send("move_to_collection", timeout=TIMEOUT_DEFAULT, names=names,
                collection=collection, create=create)


@mcp.tool()
def create_collection(name: str, parent: str | None = None) -> dict:
    """Create a collection, optionally nested inside another."""
    return send("create_collection", timeout=TIMEOUT_QUICK, name=name,
                parent=parent)


@mcp.tool()
def set_parent(
    child: str,
    parent: Annotated[str | None,
                      Field(default=None,
                            description="Parent object name; omit to unparent")] = None,
    keep_transform: Annotated[
        bool, Field(description="Preserve the child's world transform")] = True,
) -> dict:
    """Parent one object to another (or clear its parent)."""
    return send("set_parent", timeout=TIMEOUT_DEFAULT, child=child,
                parent=parent, keep_transform=keep_transform)
