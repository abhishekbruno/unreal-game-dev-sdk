"""UV tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import TIMEOUT_HEAVY, TIMEOUT_QUICK, Names, mcp, send


@mcp.tool()
def list_uv_layers(name: str) -> dict:
    """UV layers on a mesh, and which is active."""
    return send("list_uv_layers", timeout=TIMEOUT_QUICK, name=name)


@mcp.tool()
def create_uv_layer(
    name: Annotated[str, Field(description="Mesh object name")],
    uv_name: Annotated[str, Field(description="Name for the UV map")] = "UVMap",
    make_active: bool = True,
) -> dict:
    """Add a UV map. A mesh can hold at most 8 (a second one is the usual place
    for a lightmap)."""
    return send("create_uv_layer", timeout=TIMEOUT_QUICK, name=name,
                uv_name=uv_name, make_active=make_active)


@mcp.tool()
def set_active_uv_layer(
    name: str,
    uv_name: str,
    active_render: Annotated[
        bool, Field(description="Also make it the layer used at render time")] = False,
) -> dict:
    """Choose which UV map is active."""
    return send("set_active_uv_layer", timeout=TIMEOUT_QUICK, name=name,
                uv_name=uv_name, active_render=active_render)


@mcp.tool()
def smart_uv_project(
    names: Names = None,
    angle_limit: Annotated[
        float,
        Field(ge=0, le=89,
              description="Degrees; lower makes more, flatter islands")] = 66.0,
    island_margin: Annotated[
        float,
        Field(ge=0, le=0.5,
              description="Padding between islands; 0.02 is a safe default for "
                          "textured game assets")] = 0.02,
    correct_aspect: bool = True,
    scale_to_bounds: bool = False,
) -> dict:
    """Automatically unwrap meshes. The right first choice for a prop with no
    seams marked.

    Creates a UV map if the mesh has none.
    """
    return send("smart_uv_project", timeout=TIMEOUT_HEAVY, names=names,
                angle_limit=angle_limit, island_margin=island_margin,
                correct_aspect=correct_aspect, scale_to_bounds=scale_to_bounds)


@mcp.tool()
def unwrap_selected(
    names: Names = None,
    method: Literal["ANGLE_BASED", "CONFORMAL", "MINIMUM_STRETCH"] = "ANGLE_BASED",
    margin: Annotated[float, Field(ge=0, le=0.5)] = 0.001,
    fill_holes: bool = True,
    correct_aspect: bool = True,
) -> dict:
    """Unwrap along marked seams.

    Only useful once seams exist -- use mark_seams_by_angle first, or
    smart_uv_project for a seamless automatic result.
    """
    return send("unwrap_selected", timeout=TIMEOUT_HEAVY, names=names,
                method=method, margin=margin, fill_holes=fill_holes,
                correct_aspect=correct_aspect)


@mcp.tool()
def mark_seams_by_angle(
    name: str,
    angle: Annotated[
        float, Field(ge=0, le=180,
                     description="Mark edges sharper than this as seams")] = 45.0,
) -> dict:
    """Mark UV seams on sharp edges -- a decent preparation step before
    unwrap_selected on hard-surface models."""
    return send("mark_seams_by_angle", timeout=TIMEOUT_HEAVY, name=name,
                angle=angle)


@mcp.tool()
def delete_uv_layer(name: str, uv_name: str) -> dict:
    """Delete a UV map from a mesh.

    Textures bound to that map will lose their coordinates, so check
    list_uv_layers first if the mesh has more than one.
    """
    return send("delete_uv_layer", timeout=TIMEOUT_QUICK, name=name,
                uv_name=uv_name)
