"""Game asset analysis, validation, collision and LOD tools."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_HEAVY, TIMEOUT_QUICK, mcp, send


@mcp.tool()
def analyze_game_asset(
    objects: Annotated[
        list[str] | None,
        Field(default=None,
              description="Objects to analyse; omit for the selection, else "
                          "the whole scene")] = None,
    include_children: Annotated[
        bool, Field(description="Include child objects")] = True,
    check_topology: Annotated[
        bool,
        Field(description="Run the bmesh topology pass (non-manifold edges, "
                          "n-gons, degenerate faces). Slower on heavy meshes.")] = True,
) -> dict:
    """Read-only report on an asset: object and mesh counts, vertices,
    triangles (base and after modifiers), materials, referenced textures,
    bounding dimensions, and a list of issues -- missing UVs, unapplied
    transforms, non-manifold geometry, objects with no material.

    Modifies nothing. Pair it with a render: statistics catch budget problems,
    renders catch everything else.
    """
    return send("analyze_game_asset", timeout=TIMEOUT_HEAVY, objects=objects,
                include_children=include_children,
                check_topology=check_topology)


@mcp.tool()
def validate_game_asset(
    objects: Annotated[list[str] | None, Field(default=None)] = None,
    max_triangles: Annotated[
        int | None,
        Field(default=None, ge=1,
              description="Triangle budget, counted after modifiers")] = None,
    max_vertices: Annotated[int | None, Field(default=None, ge=1)] = None,
    max_materials: Annotated[
        int | None,
        Field(default=None, ge=1,
              description="Material slots drive draw calls; engines usually "
                          "want few")] = None,
    max_objects: Annotated[int | None, Field(default=None, ge=1)] = None,
    max_dimension: Annotated[
        float | None,
        Field(default=None, gt=0,
              description="Largest allowed bounding-box dimension in units")] = None,
    require_uvs: Annotated[
        bool, Field(description="Fail if any mesh has no UV map")] = False,
    require_applied_transforms: Annotated[
        bool, Field(description="Fail on unapplied rotation or scale")] = False,
    require_materials: bool = False,
    forbid_ngons: Annotated[
        bool, Field(description="Fail on faces with more than 4 sides")] = False,
    forbid_non_manifold: bool = False,
    check_topology: bool = True,
) -> dict:
    """Check an asset against explicit budgets and conventions.

    Returns passed/errors/warnings. Constraints you do not set are reported as
    warnings rather than failures, so a plain call is still a useful health
    check. Read-only: it never modifies the asset, so fix anything it finds with
    the relevant tool.
    """
    return send("validate_game_asset", timeout=TIMEOUT_HEAVY, objects=objects,
                check_topology=check_topology,
                constraints={
                    key: value for key, value in (
                        ("max_triangles", max_triangles),
                        ("max_vertices", max_vertices),
                        ("max_materials", max_materials),
                        ("max_objects", max_objects),
                        ("max_dimension", max_dimension),
                        ("require_uvs", require_uvs),
                        ("require_applied_transforms", require_applied_transforms),
                        ("require_materials", require_materials),
                        ("forbid_ngons", forbid_ngons),
                        ("forbid_non_manifold", forbid_non_manifold),
                    ) if value is not None and value is not False
                })


@mcp.tool()
def create_box_collision(
    name: Annotated[str, Field(description="Mesh object to build a collider for")],
    padding: Annotated[
        float,
        Field(ge=0, description="Extra margin around the bounding box")] = 0.0,
    collision_name: Annotated[
        str | None,
        Field(default=None,
              description="Override the automatic UCX_<name>_01 name")] = None,
    parent_to_source: bool = False,
    collection: str | None = None,
) -> dict:
    """Create a UCX_ box collider matching an object's bounding box.

    Built in the object's local space, so a rotated asset gets a tight oriented
    box. Named UCX_<object>_01, displayed as wireframe and excluded from
    renders -- the convention Unreal expects.
    """
    return send("create_box_collision", timeout=TIMEOUT_HEAVY, name=name,
                padding=padding, collision_name=collision_name,
                parent_to_source=parent_to_source, collection=collection)


@mcp.tool()
def create_convex_collision(
    name: Annotated[str, Field(description="Mesh object to build a collider for")],
    max_vertices: Annotated[
        int,
        Field(ge=4, le=256,
              description="Hull budget; engines prefer well under 32")] = 32,
    collision_name: str | None = None,
    parent_to_source: bool = False,
    collection: str | None = None,
) -> dict:
    """Create a UCX_ convex hull collider.

    Builds a convex hull and decimates it toward max_vertices, re-hulling
    afterwards so the result stays convex. Use this for shapes a box cannot
    approximate; use create_box_collision when a box will do, since it is
    cheaper at runtime.
    """
    return send("create_convex_collision", timeout=TIMEOUT_HEAVY, name=name,
                max_vertices=max_vertices, collision_name=collision_name,
                parent_to_source=parent_to_source, collection=collection)


@mcp.tool()
def list_collision_objects() -> dict:
    """Every UCX_ collision object in the scene with its complexity."""
    return send("list_collision_objects", timeout=TIMEOUT_QUICK)


@mcp.tool()
def create_lod(
    name: Annotated[str, Field(description="Source mesh object")],
    ratios: Annotated[
        list[float],
        Field(description="Face-keep ratio per level; the first is normally "
                          "1.0 for an untouched LOD0",
              min_length=1, max_length=8)] = [1.0, 0.5, 0.25],
    base_name: Annotated[
        str | None,
        Field(default=None,
              description="Base for the LOD names; defaults to the source "
                          "object's name")] = None,
    apply: Annotated[
        bool,
        Field(description="Bake the decimation. False leaves live Decimate "
                          "modifiers you can still tune.")] = True,
    triangulate: bool = False,
    x_offset: Annotated[
        float,
        Field(description="Spread the levels along X so you can render them "
                          "side by side")] = 0.0,
    collection: str | None = None,
) -> dict:
    """Generate an LOD chain by duplicating and decimating.

    Creates <base>_LOD0, <base>_LOD1, ... and NEVER modifies the source object.
    Returns the triangle count of each level so you can see what each step
    actually saved.
    """
    return send("create_lod", timeout=TIMEOUT_HEAVY, name=name, ratios=ratios,
                base_name=base_name, apply=apply, triangulate=triangulate,
                x_offset=x_offset, collection=collection)
