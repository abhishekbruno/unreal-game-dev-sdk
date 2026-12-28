"""Modifier tools.

add_modifier is the general form. The per-type helpers below exist so the common
game-asset modifiers have typed, documented parameters instead of a free-form
settings dict.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_HEAVY, TIMEOUT_QUICK, mcp, send

ModifierType = Literal[
    "BEVEL", "SUBSURF", "MIRROR", "SOLIDIFY", "ARRAY", "BOOLEAN", "DECIMATE",
    "WEIGHTED_NORMAL", "TRIANGULATE", "WELD", "EDGE_SPLIT", "REMESH",
    "SHRINKWRAP", "DISPLACE", "SCREW", "SKIN", "SMOOTH", "CAST", "WIREFRAME",
    "SIMPLE_DEFORM", "MASK", "BUILD", "MULTIRES", "UV_PROJECT", "NORMAL_EDIT",
    "DATA_TRANSFER", "NODES", "CURVE", "LATTICE", "HOOK", "ARMATURE",
]


@mcp.tool()
def add_modifier(
    name: Annotated[str, Field(description="Object to add the modifier to")],
    type: Annotated[ModifierType, Field(description="Modifier type")],
    modifier_name: Annotated[
        str | None,
        Field(default=None, description="Name for this modifier instance")] = None,
    settings: Annotated[
        dict | None,
        Field(default=None,
              description="Blender property names, e.g. {\"width\": 0.02, "
                          "\"segments\": 3}. Angles are DEGREES. Properties "
                          "that point at another object (boolean 'object', "
                          "array 'offset_object', mirror 'mirror_object') take "
                          "that object's NAME.")] = None,
    use_defaults: Annotated[
        bool,
        Field(description="Apply the bridge's game-friendly defaults for this "
                          "type before your settings")] = True,
) -> dict:
    """Add and configure a modifier in one call.

    Returns the modifier's resulting state and the object's full stack. An
    unknown property name fails with the list of valid ones.
    """
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name, type=type,
                modifier_name=modifier_name, settings=settings,
                use_defaults=use_defaults)


@mcp.tool()
def set_modifier(name: str, modifier: str, settings: dict) -> dict:
    """Change settings on an existing modifier. Angles are DEGREES."""
    return send("set_modifier", timeout=TIMEOUT_HEAVY, name=name,
                modifier=modifier, settings=settings)


@mcp.tool()
def remove_modifier(name: str, modifier: str) -> dict:
    """Remove a modifier without applying it."""
    return send("remove_modifier", timeout=TIMEOUT_DEFAULT, name=name,
                modifier=modifier)


@mcp.tool()
def apply_modifier(
    name: str,
    modifier: str,
    force_multi_user: Annotated[
        bool, Field(description="Make shared mesh data single-user first")] = False,
) -> dict:
    """Bake a modifier into the mesh. IRREVERSIBLE without undo or a checkpoint.

    Returns before/after geometry counts so you can see what it cost.
    """
    return send("apply_modifier", timeout=TIMEOUT_HEAVY, name=name,
                modifier=modifier, force_multi_user=force_multi_user)


@mcp.tool()
def apply_all_modifiers(name: str, force_multi_user: bool = False) -> dict:
    """Bake the whole modifier stack, in order. IRREVERSIBLE -- checkpoint first."""
    return send("apply_all_modifiers", timeout=TIMEOUT_HEAVY, name=name,
                force_multi_user=force_multi_user)


@mcp.tool()
def list_modifiers(name: str) -> dict:
    """The object's modifier stack with each modifier's key settings."""
    return send("list_modifiers", timeout=TIMEOUT_QUICK, name=name)


# --------------------------------------------------------------------------
# Typed helpers for the modifiers a game asset actually uses
# --------------------------------------------------------------------------

@mcp.tool()
def add_bevel(
    name: str,
    width: Annotated[float, Field(gt=0, description="Bevel width in units")] = 0.02,
    segments: Annotated[int, Field(ge=1, le=32)] = 2,
    angle_limit: Annotated[
        float,
        Field(ge=0, le=180,
              description="Only bevel edges sharper than this (degrees)")] = 30.0,
    limit_method: Literal["NONE", "ANGLE", "WEIGHT", "VGROUP"] = "ANGLE",
    harden_normals: Annotated[
        bool,
        Field(description="Keep the shading of the original faces; needs smooth "
                          "shading and a Weighted Normal modifier after it")] = False,
    profile: Annotated[float, Field(ge=0.0, le=1.0)] = 0.5,
    modifier_name: str | None = None,
) -> dict:
    """Add a Bevel modifier -- the cheapest way to make hard edges catch light."""
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name, type="BEVEL",
                modifier_name=modifier_name,
                settings={"width": width, "segments": segments,
                          "angle_limit": angle_limit,
                          "limit_method": limit_method,
                          "harden_normals": harden_normals,
                          "profile": profile})


@mcp.tool()
def add_subdivision(
    name: str,
    levels: Annotated[int, Field(ge=0, le=6,
                                 description="Viewport subdivision level")] = 1,
    render_levels: Annotated[int, Field(ge=0, le=6)] = 2,
    subdivision_type: Literal["CATMULL_CLARK", "SIMPLE"] = "CATMULL_CLARK",
    modifier_name: str | None = None,
) -> dict:
    """Add a Subdivision Surface modifier. Each level multiplies faces by ~4 --
    keep levels low for game assets."""
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name,
                type="SUBSURF", modifier_name=modifier_name,
                settings={"levels": levels, "render_levels": render_levels,
                          "subdivision_type": subdivision_type})


@mcp.tool()
def add_mirror(
    name: str,
    axis_x: bool = True,
    axis_y: bool = False,
    axis_z: bool = False,
    mirror_object: Annotated[
        str | None,
        Field(default=None,
              description="Mirror across this object's origin instead of the "
                          "object's own")] = None,
    use_clip: Annotated[
        bool, Field(description="Stop vertices crossing the mirror plane")] = True,
    merge_threshold: Annotated[float, Field(ge=0)] = 0.001,
    modifier_name: str | None = None,
) -> dict:
    """Add a Mirror modifier -- model half an asset and get the other half free."""
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name, type="MIRROR",
                modifier_name=modifier_name,
                settings={"use_axis": [axis_x, axis_y, axis_z],
                          "mirror_object": mirror_object,
                          "use_clip": use_clip,
                          "merge_threshold": merge_threshold})


@mcp.tool()
def add_solidify(
    name: str,
    thickness: Annotated[float, Field(description="Shell thickness in units")] = 0.05,
    offset: Annotated[
        float,
        Field(ge=-1.0, le=1.0,
              description="-1 grows inward, 0 both ways, 1 outward")] = -1.0,
    use_even_offset: bool = True,
    use_rim: bool = True,
    modifier_name: str | None = None,
) -> dict:
    """Add a Solidify modifier to give a flat surface real thickness."""
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name,
                type="SOLIDIFY", modifier_name=modifier_name,
                settings={"thickness": thickness, "offset": offset,
                          "use_even_offset": use_even_offset,
                          "use_rim": use_rim})


@mcp.tool()
def add_array(
    name: str,
    count: Annotated[int, Field(ge=1, le=1000)] = 3,
    relative_offset: Annotated[
        list[float] | None,
        Field(default=None, min_length=3, max_length=3,
              description="Offset as a multiple of the object's bounding box, "
                          "e.g. [1.1, 0, 0]")] = None,
    constant_offset: Annotated[
        list[float] | None,
        Field(default=None, min_length=3, max_length=3,
              description="Offset in Blender units; overrides relative offset")] = None,
    offset_object: Annotated[
        str | None,
        Field(default=None,
              description="Use this object's transform as the step (great for "
                          "radial arrays with an Empty)")] = None,
    merge_vertices: bool = False,
    modifier_name: str | None = None,
) -> dict:
    """Add an Array modifier to repeat geometry (fences, stairs, pillars)."""
    settings: dict = {"count": count, "merge_vertices": merge_vertices}
    if constant_offset is not None:
        settings.update({"use_constant_offset": True,
                         "constant_offset_displace": constant_offset,
                         "use_relative_offset": relative_offset is not None})
    if relative_offset is not None:
        settings.update({"use_relative_offset": True,
                         "relative_offset_displace": relative_offset})
    if offset_object is not None:
        settings.update({"use_object_offset": True,
                         "offset_object": offset_object})
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name, type="ARRAY",
                modifier_name=modifier_name, settings=settings)


@mcp.tool()
def add_boolean(
    name: Annotated[str, Field(description="Object being cut")],
    cutter: Annotated[str, Field(description="Object used as the tool")],
    operation: Literal["DIFFERENCE", "UNION", "INTERSECT"] = "DIFFERENCE",
    solver: Annotated[
        Literal["EXACT", "FLOAT", "MANIFOLD"],
        Field(description="EXACT is the reliable default; MANIFOLD is faster "
                          "but needs watertight input")] = "EXACT",
    hide_cutter: Annotated[
        bool, Field(description="Hide the cutter object afterwards")] = True,
    modifier_name: str | None = None,
) -> dict:
    """Add a Boolean modifier to cut one object with another.

    Booleans make messy topology -- check the result with analyze_game_asset and
    a render before applying.
    """
    result = send("add_modifier", timeout=TIMEOUT_HEAVY, name=name,
                  type="BOOLEAN", modifier_name=modifier_name,
                  settings={"object": cutter, "operation": operation,
                            "solver": solver})
    if result.get("ok") and hide_cutter:
        hidden = send("hide_object", timeout=TIMEOUT_QUICK, name=cutter,
                      viewport=True, render=True)
        result["cutter_hidden"] = bool(hidden.get("ok"))
    return result


@mcp.tool()
def add_decimate(
    name: str,
    ratio: Annotated[
        float,
        Field(gt=0, le=1.0,
              description="Fraction of faces to keep, e.g. 0.5 halves them")] = 0.5,
    decimate_type: Literal["COLLAPSE", "UNSUBDIV", "DISSOLVE"] = "COLLAPSE",
    triangulate: bool = False,
    modifier_name: str | None = None,
) -> dict:
    """Add a Decimate modifier to reduce triangle count.

    For LOD chains prefer create_lod, which builds named copies and leaves the
    source untouched.
    """
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name,
                type="DECIMATE", modifier_name=modifier_name,
                settings={"ratio": ratio, "decimate_type": decimate_type,
                          "use_collapse_triangulate": triangulate})


@mcp.tool()
def add_weighted_normal(
    name: str,
    weight: Annotated[int, Field(ge=1, le=100)] = 50,
    mode: Literal["FACE_AREA", "CORNER_ANGLE", "FACE_AREA_WITH_ANGLE"] = "FACE_AREA",
    keep_sharp: bool = True,
    modifier_name: str | None = None,
) -> dict:
    """Add a Weighted Normal modifier.

    Put this last in the stack, after a bevel with harden_normals, to get clean
    hard-surface shading that survives export.
    """
    return send("add_modifier", timeout=TIMEOUT_HEAVY, name=name,
                type="WEIGHTED_NORMAL", modifier_name=modifier_name,
                settings={"weight": weight, "mode": mode,
                          "keep_sharp": keep_sharp})
