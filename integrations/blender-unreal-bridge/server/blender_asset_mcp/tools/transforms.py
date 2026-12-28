"""Transform tools. Rotations are always DEGREES at this interface."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import (
    TIMEOUT_DEFAULT,
    TIMEOUT_HEAVY,
    Names,
    Rotation,
    Vec3,
    Vec3Required,
    mcp,
    send,
)


@mcp.tool()
def set_transform(
    name: Annotated[str, Field(description="Object to transform")],
    location: Vec3 = None,
    rotation: Rotation = None,
    scale: Vec3 = None,
) -> dict:
    """Set an object's ABSOLUTE location, rotation (degrees) and/or scale.

    Omitted components are left alone. Use translate/rotate/scale_object for
    relative changes.
    """
    return send("set_transform", timeout=TIMEOUT_DEFAULT, name=name,
                location=location, rotation=rotation, scale=scale)


@mcp.tool()
def translate_object(
    name: str,
    translation: Vec3Required,
    local: Annotated[
        bool,
        Field(description="Move along the object's own axes instead of "
                          "world axes")] = False,
) -> dict:
    """Move an object by a delta (relative)."""
    return send("translate_object", timeout=TIMEOUT_DEFAULT, name=name,
                translation=translation, local=local)


@mcp.tool()
def rotate_object(
    name: str,
    rotation: Annotated[
        list[float],
        Field(description="[x, y, z] delta in DEGREES, added to the current "
                          "rotation", min_length=3, max_length=3)],
) -> dict:
    """Rotate an object by a delta in degrees (relative)."""
    return send("rotate_object", timeout=TIMEOUT_DEFAULT, name=name,
                rotation=rotation)


@mcp.tool()
def scale_object(
    name: str,
    scale: Vec3Required,
    absolute: Annotated[
        bool,
        Field(description="Set the scale outright instead of multiplying the "
                          "current one")] = False,
) -> dict:
    """Scale an object. By default `scale` multiplies the current scale."""
    return send("scale_object", timeout=TIMEOUT_DEFAULT, name=name, scale=scale,
                absolute=absolute)


@mcp.tool()
def apply_transforms(
    names: Names = None,
    location: Annotated[
        bool, Field(description="Bake location too (moves the origin to the "
                                "world origin)")] = False,
    rotation: bool = True,
    scale: bool = True,
    force_multi_user: Annotated[
        bool,
        Field(description="Make shared mesh data single-user first instead of "
                          "refusing")] = False,
) -> dict:
    """Bake rotation and scale into the mesh data.

    Game engines generally expect assets with applied rotation and scale and a
    scale of exactly 1. This modifies the mesh -- checkpoint first.
    """
    return send("apply_transforms", timeout=TIMEOUT_HEAVY, names=names,
                location=location, rotation=rotation, scale=scale,
                force_multi_user=force_multi_user)


@mcp.tool()
def set_origin(
    name: str,
    mode: Annotated[
        Literal["ORIGIN_GEOMETRY", "ORIGIN_CENTER_OF_MASS",
                "ORIGIN_CENTER_OF_VOLUME", "ORIGIN_CURSOR", "BASE"],
        Field(description="BASE puts the origin at the centre of the footprint "
                          "on the lowest Z -- the usual choice for props that "
                          "stand on the ground")] = "ORIGIN_GEOMETRY",
) -> dict:
    """Move an object's origin without moving its geometry."""
    return send("set_origin", timeout=TIMEOUT_DEFAULT, name=name, mode=mode)
