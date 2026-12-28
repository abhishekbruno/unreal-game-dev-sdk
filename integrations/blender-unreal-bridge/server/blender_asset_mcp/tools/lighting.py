"""Lighting tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import (
    TIMEOUT_DEFAULT,
    TIMEOUT_QUICK,
    Color,
    Rotation,
    Vec3,
    mcp,
    send,
)

LightType = Literal["POINT", "SUN", "AREA", "SPOT"]


@mcp.tool()
def create_light(
    type: Annotated[LightType, Field(description="Light type")] = "POINT",
    name: str | None = None,
    location: Vec3 = None,
    rotation: Annotated[
        list[float] | None,
        Field(default=None, min_length=3, max_length=3,
              description="[x, y, z] in DEGREES. Only matters for SUN, SPOT "
                          "and AREA.")] = None,
    energy: Annotated[
        float | None,
        Field(default=None, ge=0,
              description="Watts for POINT/SPOT/AREA (100-1000 is typical a few "
                          "metres away); irradiance for SUN (1-5 is daylight)")] = None,
    color: Color = None,
    size: Annotated[
        float | None,
        Field(default=None, gt=0,
              description="AREA light size; bigger means softer shadows")] = None,
    shadow_soft_size: Annotated[
        float | None,
        Field(default=None, ge=0,
              description="POINT/SPOT radius; bigger means softer shadows")] = None,
    spot_size: Annotated[
        float | None,
        Field(default=None, gt=0, le=180,
              description="SPOT cone angle in degrees")] = None,
    spot_blend: Annotated[float | None, Field(default=None, ge=0, le=1)] = None,
    angle: Annotated[
        float | None,
        Field(default=None, ge=0, le=180,
              description="SUN angular diameter in degrees; larger softens "
                          "shadows")] = None,
    look_at: Vec3 = None,
    look_at_object: str | None = None,
    collection: str | None = None,
) -> dict:
    """Create a light.

    For a quick, even setup to inspect an asset, use create_preview_lighting
    instead of placing lights one at a time.
    """
    return send("create_light", timeout=TIMEOUT_DEFAULT, type=type, name=name,
                location=location, rotation=rotation, energy=energy,
                color=color, size=size, shadow_soft_size=shadow_soft_size,
                spot_size=spot_size, spot_blend=spot_blend, angle=angle,
                look_at=look_at, look_at_object=look_at_object,
                collection=collection)


@mcp.tool()
def set_light_properties(
    name: Annotated[str, Field(description="Light object name")],
    type: LightType | None = None,
    energy: Annotated[float | None, Field(default=None, ge=0)] = None,
    color: Color = None,
    size: Annotated[float | None, Field(default=None, gt=0)] = None,
    shadow_soft_size: Annotated[float | None, Field(default=None, ge=0)] = None,
    spot_size: Annotated[float | None, Field(default=None, gt=0, le=180)] = None,
    spot_blend: Annotated[float | None, Field(default=None, ge=0, le=1)] = None,
    angle: Annotated[float | None, Field(default=None, ge=0, le=180)] = None,
    use_shadow: bool | None = None,
    diffuse_factor: Annotated[float | None, Field(default=None, ge=0)] = None,
    specular_factor: Annotated[float | None, Field(default=None, ge=0)] = None,
) -> dict:
    """Update a light's settings. Angles are DEGREES."""
    properties = {}
    for key, value in (("energy", energy), ("color", color), ("size", size),
                       ("shadow_soft_size", shadow_soft_size),
                       ("spot_size", spot_size), ("spot_blend", spot_blend),
                       ("angle", angle), ("use_shadow", use_shadow),
                       ("diffuse_factor", diffuse_factor),
                       ("specular_factor", specular_factor)):
        if value is not None:
            properties[key] = value
    if not properties and type is None:
        return {"ok": False, "error": "Nothing to change.",
                "error_type": "invalid_parameter"}
    return send("set_light_properties", timeout=TIMEOUT_DEFAULT, name=name,
                type=type, properties=properties or None)


@mcp.tool()
def delete_light(name: str) -> dict:
    """Delete a light object and its data."""
    return send("delete_light", timeout=TIMEOUT_DEFAULT, name=name)


@mcp.tool()
def create_preview_lighting(
    objects: Annotated[
        list[str] | None,
        Field(default=None,
              description="Subject to light; omit to use all scene geometry")] = None,
    strength: Annotated[
        float,
        Field(gt=0, le=10,
              description="Overall brightness multiplier")] = 1.0,
    world_strength: Annotated[
        float | None,
        Field(default=None, ge=0,
              description="Also set the world background strength for ambient "
                          "fill; 0.2-0.5 keeps shadows from going black")] = None,
    world_color: Color = None,
    replace: Annotated[
        bool,
        Field(description="Rebuild the rig instead of stacking another one")] = True,
) -> dict:
    """Build a neutral three-point studio rig sized to the subject.

    Creates AI_Key, AI_Fill and AI_Rim area lights in an AI_PreviewLighting
    collection, with power scaled to the asset's size. Safe to re-run: it
    replaces the previous rig. Use this before render_preview when the scene has
    no lighting of its own.
    """
    return send("create_preview_lighting", timeout=TIMEOUT_DEFAULT,
                objects=objects, strength=strength,
                world_strength=world_strength, world_color=world_color,
                replace=replace)


@mcp.tool()
def delete_preview_lighting() -> dict:
    """Remove the AI_PreviewLighting rig and its collection."""
    return send("delete_preview_lighting", timeout=TIMEOUT_DEFAULT)


@mcp.tool()
def set_world_background(
    strength: Annotated[float, Field(ge=0, description="Ambient strength")] = 1.0,
    color: Color = None,
) -> dict:
    """Set the world background colour and strength.

    The world lights the scene: a strength of 0 makes shadows pitch black.
    """
    return send("set_world_background", timeout=TIMEOUT_DEFAULT,
                strength=strength, color=color)
