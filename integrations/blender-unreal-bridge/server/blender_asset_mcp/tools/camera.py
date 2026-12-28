"""Camera tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from ._common import (
    TIMEOUT_DEFAULT,
    TIMEOUT_QUICK,
    Rotation,
    Vec3,
    mcp,
    send,
)

ViewDirection = Literal["front", "back", "left", "right", "top", "bottom",
                        "three_quarter", "three_quarter_left", "hero", "iso",
                        "low"]


@mcp.tool()
def create_camera(
    name: str = "Camera",
    location: Vec3 = None,
    rotation: Rotation = None,
    type: Literal["PERSP", "ORTHO", "PANO"] = "PERSP",
    lens: Annotated[
        float | None,
        Field(default=None, gt=0,
              description="Focal length in mm; 50 is neutral, 35 wider, 85 "
                          "flatters a hero prop")] = None,
    fov: Annotated[
        float | None,
        Field(default=None, gt=0, lt=180,
              description="Field of view in degrees; overrides lens")] = None,
    ortho_scale: Annotated[float | None, Field(default=None, gt=0)] = None,
    clip_start: Annotated[float | None, Field(default=None, gt=0)] = None,
    clip_end: Annotated[float | None, Field(default=None, gt=0)] = None,
    look_at: Vec3 = None,
    look_at_object: Annotated[
        str | None,
        Field(default=None, description="Aim at this object's centre")] = None,
    set_active: Annotated[
        bool, Field(description="Make it the scene's render camera")] = True,
    collection: str | None = None,
) -> dict:
    """Create a camera.

    To point it at something, give look_at/look_at_object here, or use
    frame_objects_with_camera which also works out the distance.
    """
    return send("create_camera", timeout=TIMEOUT_DEFAULT, name=name,
                location=location, rotation=rotation, type=type, lens=lens,
                fov=fov, ortho_scale=ortho_scale, clip_start=clip_start,
                clip_end=clip_end, look_at=look_at,
                look_at_object=look_at_object, set_active=set_active,
                collection=collection)


@mcp.tool()
def get_camera(
    name: Annotated[
        str | None,
        Field(default=None,
              description="Camera name; omit for the active scene camera")] = None,
) -> dict:
    """A camera's transform and lens settings."""
    return send("get_camera", timeout=TIMEOUT_QUICK, name=name)


@mcp.tool()
def set_active_camera(name: str) -> dict:
    """Choose which camera the scene renders from."""
    return send("set_active_camera", timeout=TIMEOUT_QUICK, name=name)


@mcp.tool()
def set_camera_transform(
    name: Annotated[str | None,
                    Field(default=None,
                          description="Omit for the active camera")] = None,
    location: Vec3 = None,
    rotation: Rotation = None,
    lens: Annotated[float | None, Field(default=None, gt=0)] = None,
    fov: Annotated[float | None, Field(default=None, gt=0, lt=180)] = None,
    clip_start: Annotated[float | None, Field(default=None, gt=0)] = None,
    clip_end: Annotated[float | None, Field(default=None, gt=0)] = None,
    ortho_scale: Annotated[float | None, Field(default=None, gt=0)] = None,
    look_at: Vec3 = None,
    look_at_object: str | None = None,
) -> dict:
    """Move a camera and adjust its lens in one call."""
    return send("set_camera_transform", timeout=TIMEOUT_DEFAULT, name=name,
                location=location, rotation=rotation, lens=lens, fov=fov,
                clip_start=clip_start, clip_end=clip_end,
                ortho_scale=ortho_scale, look_at=look_at,
                look_at_object=look_at_object)


@mcp.tool()
def look_at(
    name: Annotated[str, Field(description="Object to aim -- usually a camera "
                                          "or a spot light")],
    target: Vec3 = None,
    target_object: Annotated[
        str | None,
        Field(default=None,
              description="Aim at this object's bounding-box centre")] = None,
) -> dict:
    """Rotate an object so its -Z axis points at a target.

    Cameras and lights look down -Z, so this aims them. Give either `target`
    coordinates or `target_object`.
    """
    if target is None and not target_object:
        return {"ok": False,
                "error": "Give either 'target' [x, y, z] or 'target_object'.",
                "error_type": "invalid_parameter"}
    return send("look_at", timeout=TIMEOUT_DEFAULT, name=name, target=target,
                target_object=target_object)


@mcp.tool()
def frame_objects_with_camera(
    objects: Annotated[
        list[str] | None,
        Field(default=None,
              description="Objects to fit in frame; omit for the selection, "
                          "else all geometry")] = None,
    camera: Annotated[
        str | None,
        Field(default=None,
              description="Camera to move; omit for the active one")] = None,
    direction: Annotated[
        ViewDirection | None,
        Field(default=None,
              description="Named viewing angle. 'three_quarter' reads best for "
                          "inspecting a prop; 'front'/'left'/'top' are for "
                          "checking proportions.")] = None,
    margin: Annotated[
        float,
        Field(ge=1.0, le=4.0,
              description="Padding factor; 1.0 fills the frame exactly")] = 1.15,
    create: Annotated[
        bool,
        Field(description="Create an AI_PreviewCam if the scene has no "
                          "camera")] = True,
    set_active: bool = True,
) -> dict:
    """Position a camera so the given objects exactly fill the frame.

    Distance is computed from the render aspect ratio and the camera's field of
    view, and the clipping range is widened to suit. Use this before
    render_preview when you want to control the angle.
    """
    return send("frame_objects_with_camera", timeout=TIMEOUT_DEFAULT,
                objects=objects, camera=camera, direction=direction,
                margin=margin, create=create, set_active=set_active)
