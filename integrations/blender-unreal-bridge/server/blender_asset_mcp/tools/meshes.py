"""Mesh construction and mesh-level operation tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import (
    TIMEOUT_DEFAULT,
    TIMEOUT_HEAVY,
    Names,
    Rotation,
    Vec3,
    mcp,
    send,
)


@mcp.tool()
def create_mesh(
    name: Annotated[str, Field(description="Name for the new object")],
    vertices: Annotated[
        list[list[float]],
        Field(description="[[x, y, z], ...] in local space", min_length=1)],
    faces: Annotated[
        list[list[int]] | None,
        Field(default=None,
              description="[[i, j, k, ...], ...] indices into vertices, "
                          "counter-clockwise seen from outside")] = None,
    edges: Annotated[
        list[list[int]] | None,
        Field(default=None,
              description="[[i, j], ...] for standalone edges; faces create "
                          "their own edges")] = None,
    location: Vec3 = None,
    rotation: Rotation = None,
    scale: Vec3 = None,
    collection: str | None = None,
    shade_smooth: bool = False,
    recalculate_normals: Annotated[
        bool, Field(description="Make face normals consistent afterwards")] = True,
) -> dict:
    """Build a mesh from explicit geometry.

    Indices are validated before anything is created, so a bad face index is a
    clean error rather than a broken mesh. Keep it to a few thousand vertices;
    for anything procedural and large, use execute_blender_python with bmesh.
    """
    return send("create_mesh", timeout=TIMEOUT_HEAVY, name=name,
                vertices=vertices, faces=faces, edges=edges, location=location,
                rotation=rotation, scale=scale, collection=collection,
                shade_smooth=shade_smooth,
                recalculate_normals=recalculate_normals)


@mcp.tool()
def join_objects(
    names: Annotated[list[str],
                     Field(description="Mesh objects to merge", min_length=2)],
    target: Annotated[
        str | None,
        Field(default=None,
              description="Which one survives; defaults to the first")] = None,
) -> dict:
    """Join mesh objects into one. The others are consumed. DESTRUCTIVE."""
    return send("join_objects", timeout=TIMEOUT_HEAVY, names=names,
                target=target)


@mcp.tool()
def separate_object(
    name: str,
    mode: Annotated[
        Literal["LOOSE", "MATERIAL"],
        Field(description="LOOSE splits disconnected shells; MATERIAL splits "
                          "by material slot")] = "LOOSE",
) -> dict:
    """Split one mesh object into several."""
    return send("separate_object", timeout=TIMEOUT_HEAVY, name=name, mode=mode)


@mcp.tool()
def recalculate_normals(
    names: Names = None,
    inside: Annotated[bool,
                      Field(description="Point normals inward instead")] = False,
) -> dict:
    """Make face normals consistent and outward-facing.

    Run this when a render shows black or inside-out shading.
    """
    return send("recalculate_normals", timeout=TIMEOUT_HEAVY, names=names,
                inside=inside)


@mcp.tool()
def shade_smooth(
    names: Names = None,
    auto_smooth_angle: Annotated[
        float | None,
        Field(default=None, ge=0, le=180,
              description="Degrees. Adds Blender's Smooth by Angle modifier so "
                          "edges sharper than this stay faceted -- 30 is a good "
                          "default for hard-surface props")] = None,
) -> dict:
    """Switch objects to smooth shading, optionally with an auto-smooth angle."""
    return send("shade_smooth", timeout=TIMEOUT_HEAVY, names=names,
                auto_smooth_angle=auto_smooth_angle)


@mcp.tool()
def shade_flat(names: Names = None) -> dict:
    """Switch objects to flat (faceted) shading."""
    return send("shade_flat", timeout=TIMEOUT_DEFAULT, names=names)


@mcp.tool()
def mesh_cleanup(
    name: str,
    merge_by_distance: bool = True,
    merge_distance: Annotated[float, Field(gt=0, le=1.0)] = 0.0001,
    delete_loose: Annotated[
        bool, Field(description="Remove vertices and edges not attached to "
                                "any face")] = True,
) -> dict:
    """Conservative mesh hygiene: merge coincident vertices and drop loose
    geometry. Modifies the mesh -- checkpoint first."""
    return send("mesh_cleanup", timeout=TIMEOUT_HEAVY, name=name,
                merge_by_distance=merge_by_distance,
                merge_distance=merge_distance, delete_loose=delete_loose)


@mcp.tool()
def triangulate_mesh(name: str) -> dict:
    """Convert every face to triangles, permanently.

    Usually unnecessary: exporters triangulate on the way out. Use this only
    when the triangulated topology itself must live in the blend file.
    """
    return send("triangulate_mesh", timeout=TIMEOUT_HEAVY, name=name)
