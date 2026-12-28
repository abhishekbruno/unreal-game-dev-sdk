"""Rendering and visual feedback tools.

render_preview is the tool that makes the agent's work checkable: it performs a
real render and returns an absolute PNG path that can then be opened and looked
at.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from mcp.server.mcpserver import Image
from pydantic import Field

from .. import paths
from ._common import TIMEOUT_DEFAULT, TIMEOUT_QUICK, TIMEOUT_RENDER, mcp, send
from .camera import ViewDirection

Engine = Literal["BLENDER_EEVEE", "CYCLES", "BLENDER_WORKBENCH"]

_MAX_INLINE_IMAGE_BYTES = 6 * 1024 * 1024


@mcp.tool()
def get_render_settings() -> dict:
    """Current render engine, resolution, samples and output format."""
    return send("get_render_settings", timeout=TIMEOUT_QUICK)


@mcp.tool()
def set_render_settings(
    engine: Annotated[
        Engine | None,
        Field(default=None,
              description="BLENDER_EEVEE is fast and fine for previews; CYCLES "
                          "is slower and more accurate")] = None,
    resolution_x: Annotated[int | None, Field(default=None, ge=4, le=16384)] = None,
    resolution_y: Annotated[int | None, Field(default=None, ge=4, le=16384)] = None,
    resolution_percentage: Annotated[
        int | None, Field(default=None, ge=1, le=400)] = None,
    samples: Annotated[
        int | None,
        Field(default=None, ge=1, le=4096,
              description="Render samples for the active engine")] = None,
    file_format: Literal["PNG", "JPEG", "OPEN_EXR", "TIFF", "WEBP"] | None = None,
    film_transparent: Annotated[
        bool | None,
        Field(default=None, description="Render the background as alpha")] = None,
    exposure: Annotated[float | None, Field(default=None, ge=-10, le=10)] = None,
    view_transform: Annotated[
        str | None,
        Field(default=None,
              description="Colour management, e.g. 'AgX', 'Filmic', 'Standard'. "
                          "'Standard' shows raw material colours.")] = None,
    camera: str | None = None,
) -> dict:
    """Change the scene's persistent render settings.

    render_preview already overrides resolution, samples and format for its own
    render and restores them afterwards -- use this only when you want the
    change to stick.
    """
    return send("set_render_settings", timeout=TIMEOUT_DEFAULT, engine=engine,
                resolution_x=resolution_x, resolution_y=resolution_y,
                resolution_percentage=resolution_percentage, samples=samples,
                file_format=file_format, film_transparent=film_transparent,
                exposure=exposure, view_transform=view_transform, camera=camera)


@mcp.tool()
def render_preview(
    objects: Annotated[
        list[str] | None,
        Field(default=None,
              description="Objects to frame automatically. Omit and set "
                          "frame_all=true to fit everything visible.")] = None,
    label: Annotated[
        str | None,
        Field(default=None,
              description="Short label used in the filename, e.g. 'crate_v2'")] = None,
    filename: Annotated[
        str | None,
        Field(default=None,
              description="Exact filename stem; overrides label")] = None,
    size: Annotated[
        int,
        Field(ge=16, le=4096,
              description="Square resolution. 512 is the fast default; go to "
                          "1024 only for a final check.")] = 512,
    resolution_x: Annotated[int | None, Field(default=None, ge=16, le=4096)] = None,
    resolution_y: Annotated[int | None, Field(default=None, ge=16, le=4096)] = None,
    samples: Annotated[
        int,
        Field(ge=1, le=1024,
              description="More samples means less noise and a slower render")] = 32,
    engine: Engine | None = None,
    direction: Annotated[
        ViewDirection | None,
        Field(default=None,
              description="Viewing angle when auto-framing")] = None,
    margin: Annotated[float, Field(ge=1.0, le=4.0)] = 1.15,
    camera: Annotated[
        str | None,
        Field(default=None,
              description="Render from this camera instead of the active one")] = None,
    frame_all: Annotated[
        bool,
        Field(description="Frame every visible object when `objects` is omitted")] = False,
    transparent: Annotated[
        bool, Field(description="Transparent background")] = False,
    view_transform: Annotated[
        str,
        Field(description="Colour management for this render. 'Standard' (the "
                          "default here) shows the colours the materials "
                          "actually specify; Blender's usual 'AgX' desaturates "
                          "heavily and makes materials hard to judge. The "
                          "scene's own setting is restored afterwards.")] = "Standard",
    restore_camera: Annotated[
        bool,
        Field(description="Put an existing camera back where it was after "
                          "framing. A camera the bridge created stays put.")] = True,
) -> dict:
    """Render a preview image and return its absolute path.

    THEN OPEN THAT IMAGE AND LOOK AT IT. Read the returned `image_path` with
    your file reading tool, or call read_preview_image. Geometry statistics
    cannot tell you whether an asset has the right shape, sensible proportions,
    correct normals or a material that reads properly -- only the picture can.

    Auto-frames the given objects, creates an AI_PreviewCam if the scene has no
    camera, renders with EEVEE at 512x512 by default, and restores the scene's
    render settings afterwards. Images land in workspace/previews.
    """
    return send("render_preview", timeout=TIMEOUT_RENDER, objects=objects,
                label=label, filename=filename, size=size,
                resolution_x=resolution_x, resolution_y=resolution_y,
                samples=samples, engine=engine, direction=direction,
                margin=margin, camera=camera, frame_all=frame_all,
                transparent=transparent, view_transform=view_transform,
                restore_camera=restore_camera)


@mcp.tool()
def render_turntable(
    objects: Annotated[list[str] | None, Field(default=None)] = None,
    views: Annotated[
        list[ViewDirection],
        Field(description="Angles to render", min_length=1, max_length=8)] =
        ["front", "three_quarter", "left", "top"],
    label: str = "turntable",
    size: Annotated[int, Field(ge=16, le=2048)] = 384,
    samples: Annotated[int, Field(ge=1, le=512)] = 16,
    engine: Engine | None = None,
) -> dict:
    """Render the same subject from several angles at once.

    The fastest way to catch problems a single view hides -- a front view will
    not show that the back is hollow. Returns one image path per view; look at
    all of them.
    """
    return send("render_turntable", timeout=TIMEOUT_RENDER, objects=objects,
                views=views, label=label, size=size, samples=samples,
                engine=engine)


@mcp.tool()
def list_previews(limit: Annotated[int, Field(ge=1, le=200)] = 20) -> dict:
    """Most recent preview renders on disk, newest first."""
    return send("list_previews", timeout=TIMEOUT_QUICK, limit=limit)


@mcp.tool()
def read_preview_image(
    image_path: Annotated[
        str,
        Field(description="Absolute path returned by render_preview, or just "
                          "the filename of a file in workspace/previews")],
) -> Image | str:
    """Return a rendered preview as an image so it can be looked at directly.

    Use this when you cannot read the PNG from disk yourself; otherwise reading
    `image_path` with your own file tool is cheaper. Only reads from the
    workspace previews directory.
    """
    previews = paths.subdir("previews")
    candidate = Path(image_path).expanduser()
    if not candidate.is_absolute():
        candidate = previews / candidate.name

    try:
        resolved = candidate.resolve()
        resolved.relative_to(previews.resolve())
    except (OSError, ValueError):
        return (f"Refused: {image_path} is outside the previews directory "
                f"({previews}). Preview images are only served from there.")

    if not resolved.is_file():
        return (f"No such preview: {resolved}. Call list_previews to see what "
                "has been rendered.")
    if resolved.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        return f"Not an image file: {resolved.name}"

    size = resolved.stat().st_size
    if size > _MAX_INLINE_IMAGE_BYTES:
        return (f"{resolved.name} is {size / 1_048_576:.1f} MB, too large to "
                "inline. Open the file directly at: " + str(resolved))

    return Image(path=str(resolved))
