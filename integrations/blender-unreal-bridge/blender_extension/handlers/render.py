"""Render settings and preview rendering.

render_preview performs a real render (EEVEE by default) and writes a PNG into
workspace/previews. The absolute path it returns is what the MCP client hands to
the agent so the image can actually be looked at.
"""

import datetime
import time

import bpy

from .. import workspace
from ..dispatch import action, BridgeError
from . import common
from .cameras import PREVIEW_CAMERA_NAME, create_camera, frame_camera

# Verified against Blender 5.2.2: EEVEE's identifier is BLENDER_EEVEE (the
# 4.2-era BLENDER_EEVEE_NEXT name is gone). Cycles and Workbench are validated
# against the live enum at call time because they come from add-ons.
DEFAULT_ENGINE = "BLENDER_EEVEE"
ENGINE_ALIASES = {
    "EEVEE": "BLENDER_EEVEE",
    "BLENDER_EEVEE_NEXT": "BLENDER_EEVEE",
    "WORKBENCH": "BLENDER_WORKBENCH",
    "CYCLES": "CYCLES",
}


def available_engines():
    try:
        return [e.identifier for e in
                bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    except Exception:
        return [DEFAULT_ENGINE]


def _resolve_engine(value):
    if not value:
        return None
    upper = str(value).upper()
    engine = ENGINE_ALIASES.get(upper, upper)
    engines = available_engines()
    if engine not in engines:
        # The enum is populated by add-ons, so try the assignment before
        # rejecting: CYCLES is frequently valid but missing from the static list.
        scene = bpy.context.scene
        previous = scene.render.engine
        try:
            scene.render.engine = engine
            scene.render.engine = previous
        except (TypeError, ValueError) as exc:
            raise BridgeError(
                f"Render engine '{value}' is not available in this Blender. "
                f"Known engines: {engines}.", "invalid_parameter") from exc
    return engine


def render_settings_report(scene=None):
    scene = scene or bpy.context.scene
    render = scene.render
    report = {
        "engine": render.engine,
        "resolution_x": render.resolution_x,
        "resolution_y": render.resolution_y,
        "resolution_percentage": render.resolution_percentage,
        "file_format": render.image_settings.file_format,
        "color_mode": render.image_settings.color_mode,
        "film_transparent": bool(render.film_transparent),
        "filepath": render.filepath,
        "active_camera": scene.camera.name if scene.camera else None,
        "view_transform": scene.view_settings.view_transform,
        "exposure": common.r(scene.view_settings.exposure, 3),
    }
    if render.engine == "BLENDER_EEVEE":
        eevee = scene.eevee
        report["eevee"] = {
            "taa_render_samples": eevee.taa_render_samples,
            "use_raytracing": bool(eevee.use_raytracing),
            "use_shadows": bool(eevee.use_shadows),
        }
    elif render.engine == "CYCLES" and hasattr(scene, "cycles"):
        report["cycles"] = {
            "samples": getattr(scene.cycles, "samples", None),
            "device": getattr(scene.cycles, "device", None),
        }
    return report


@action("set_render_settings")
def set_render_settings(params):
    """Configure the render. Everything is optional; omitted parts are kept."""
    scene = bpy.context.scene
    render = scene.render
    changed = []

    engine = _resolve_engine(params.get("engine"))
    if engine:
        render.engine = engine
        changed.append("engine")

    if params.get("resolution_x") is not None:
        render.resolution_x = common.clamp(int(params["resolution_x"]), 4, 16384)
        changed.append("resolution_x")
    if params.get("resolution_y") is not None:
        render.resolution_y = common.clamp(int(params["resolution_y"]), 4, 16384)
        changed.append("resolution_y")
    if params.get("resolution_percentage") is not None:
        render.resolution_percentage = common.clamp(
            int(params["resolution_percentage"]), 1, 400)
        changed.append("resolution_percentage")

    if params.get("file_format") is not None:
        value = str(params["file_format"]).upper()
        allowed = [e.identifier for e in render.image_settings.bl_rna
                   .properties["file_format"].enum_items]
        if value not in allowed:
            raise BridgeError(f"file_format must be one of {allowed}.",
                              "invalid_parameter")
        render.image_settings.file_format = value
        changed.append("file_format")

    if params.get("color_mode") is not None:
        value = str(params["color_mode"]).upper()
        try:
            render.image_settings.color_mode = value
        except TypeError as exc:
            raise BridgeError(
                f"color_mode '{value}' is not valid for file format "
                f"{render.image_settings.file_format}.", "invalid_parameter") from exc
        changed.append("color_mode")

    if params.get("film_transparent") is not None:
        render.film_transparent = common.as_bool(params["film_transparent"])
        changed.append("film_transparent")

    if params.get("samples") is not None:
        samples = common.clamp(int(params["samples"]), 1, 4096)
        if render.engine == "BLENDER_EEVEE":
            scene.eevee.taa_render_samples = samples
        elif render.engine == "CYCLES" and hasattr(scene, "cycles"):
            scene.cycles.samples = samples
        changed.append("samples")

    if params.get("use_raytracing") is not None and render.engine == "BLENDER_EEVEE":
        scene.eevee.use_raytracing = common.as_bool(params["use_raytracing"])
        changed.append("use_raytracing")

    if params.get("exposure") is not None:
        scene.view_settings.exposure = float(params["exposure"])
        changed.append("exposure")

    if params.get("view_transform") is not None:
        try:
            scene.view_settings.view_transform = str(params["view_transform"])
        except TypeError as exc:
            raise BridgeError(f"Unknown view_transform: {exc}",
                              "invalid_parameter") from exc
        changed.append("view_transform")

    if params.get("camera"):
        scene.camera = common.get_object(params["camera"], expected_type="CAMERA")
        changed.append("camera")

    return {"changed": changed, "render": render_settings_report(scene)}


@action("get_render_settings")
def get_render_settings(params):
    return {"render": render_settings_report(),
            "available_engines": available_engines()}


def _timestamp_name(prefix="preview"):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{prefix}_{stamp}"


@action("render_preview")
def render_preview(params):
    """Render a preview image and return its absolute path.

    Defaults to a fast 512x512 EEVEE render. Pass 'objects' to auto-frame them
    with the scene camera (or a generated AI_PreviewCam). The saved file lives
    in workspace/previews and is meant to be opened and visually inspected.
    """
    scene = bpy.context.scene
    render = scene.render
    started = time.perf_counter()

    # --- resolve output path -------------------------------------------------
    filename = params.get("filename")
    if filename:
        stem = workspace.sanitize_name(str(filename).rsplit(".", 1)[0], "preview")
    else:
        label = params.get("label")
        stem = (workspace.sanitize_name(str(label), "preview") + "_" +
                datetime.datetime.now().strftime("%Y%m%d-%H%M%S")) if label \
            else _timestamp_name()
    try:
        output_path = workspace.resolve_output(stem + ".png", "previews")
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    # --- remember what we change so the user's scene is restored -------------
    saved = {
        "engine": render.engine,
        "resolution_x": render.resolution_x,
        "resolution_y": render.resolution_y,
        "resolution_percentage": render.resolution_percentage,
        "file_format": render.image_settings.file_format,
        "color_mode": render.image_settings.color_mode,
        "filepath": render.filepath,
        "film_transparent": render.film_transparent,
        "camera": scene.camera,
        "eevee_samples": getattr(scene.eevee, "taa_render_samples", None),
        "view_transform": scene.view_settings.view_transform,
    }
    restore = common.as_bool(params.get("restore_settings"), True)

    framing = None
    created_camera = None
    saved_camera_matrix = None
    framed_camera = None
    # Moving the artist's own camera to frame a preview would be rude, so it is
    # put back afterwards. A camera the bridge created stays where we aimed it.
    restore_camera = common.as_bool(params.get("restore_camera"), True)

    try:
        engine = _resolve_engine(params.get("engine")) or DEFAULT_ENGINE
        render.engine = engine

        size = params.get("size")
        width = int(params.get("resolution_x", size or 512))
        height = int(params.get("resolution_y", size or width))
        render.resolution_x = common.clamp(width, 16, 4096)
        render.resolution_y = common.clamp(height, 16, 4096)
        render.resolution_percentage = 100

        samples = common.clamp(int(params.get("samples", 32)), 1, 1024)
        if engine == "BLENDER_EEVEE":
            scene.eevee.taa_render_samples = samples
        elif engine == "CYCLES" and hasattr(scene, "cycles"):
            scene.cycles.samples = samples

        # Blender's default AgX view transform desaturates strongly: a
        # saturated brown reads as near-grey, which would mislead anyone
        # judging a material from the preview. 'Standard' shows the colours the
        # materials actually specify. The scene's own setting is restored below.
        view_transform = params.get("view_transform", "Standard")
        applied_view_transform = saved["view_transform"]
        if view_transform:
            try:
                scene.view_settings.view_transform = str(view_transform)
                applied_view_transform = str(view_transform)
            except TypeError:
                pass  # this build does not have it; keep the scene's

        render.image_settings.file_format = "PNG"
        transparent = common.as_bool(params.get("transparent"), False)
        render.film_transparent = transparent
        render.image_settings.color_mode = "RGBA" if transparent else "RGB"

        # --- camera ---------------------------------------------------------
        camera_name = params.get("camera")
        if camera_name:
            scene.camera = common.get_object(camera_name, expected_type="CAMERA")

        names = params.get("objects") or params.get("names")
        should_frame = bool(names) or common.as_bool(params.get("frame_all"), False)

        if scene.camera is None:
            existing = bpy.data.objects.get(PREVIEW_CAMERA_NAME)
            if existing is not None and existing.type == "CAMERA":
                scene.camera = existing
                if existing.name not in scene.objects:
                    bpy.context.scene.collection.objects.link(existing)
            else:
                created = create_camera({"name": PREVIEW_CAMERA_NAME,
                                         "set_active": True})
                created_camera = created["created"]
            should_frame = True

        if should_frame:
            if names:
                targets = common.get_objects(names)
            else:
                targets = [o for o in scene.objects
                           if o.type in ("MESH", "CURVE", "SURFACE", "FONT",
                                         "META") and common._visible(o)]
            if not targets:
                raise BridgeError(
                    "Nothing visible to frame. Create geometry first, or pass "
                    "frame_all=false to render from the camera as-is.",
                    "no_target_objects")
            framed_camera = scene.camera
            saved_camera_matrix = framed_camera.matrix_world.copy()
            framing = frame_camera(
                scene.camera, targets,
                direction=params.get("direction"),
                margin=float(params.get("margin", 1.15)))
            framing["framed_objects"] = [o.name for o in targets]

        if scene.camera is None:
            raise BridgeError(
                "No camera available to render from.", "no_camera")

        # --- render ----------------------------------------------------------
        render.filepath = str(output_path)
        try:
            bpy.ops.render.render(write_still=True)
        except RuntimeError as exc:
            raise BridgeError(f"Render failed: {exc}", "render_failed") from exc

        if not output_path.exists():
            raise BridgeError(
                f"Blender reported success but no file appeared at "
                f"{output_path}.", "render_failed")

        elapsed = time.perf_counter() - started
        result = {
            "image_path": str(output_path),
            "relative_path": workspace.relative_to_root(output_path),
            "file_size_bytes": workspace.file_size(output_path),
            "resolution": [render.resolution_x, render.resolution_y],
            "engine": engine,
            "samples": samples,
            "camera": scene.camera.name,
            "transparent": transparent,
            "view_transform": applied_view_transform,
            "render_seconds": common.r(elapsed, 2),
            "scene": scene.name,
            "framing": framing,
            "created_camera": created_camera,
            "hint": ("Open this PNG and look at it before reporting on the "
                     "asset."),
        }
        return result

    finally:
        if restore:
            try:
                render.engine = saved["engine"]
                render.resolution_x = saved["resolution_x"]
                render.resolution_y = saved["resolution_y"]
                render.resolution_percentage = saved["resolution_percentage"]
                render.image_settings.file_format = saved["file_format"]
                render.image_settings.color_mode = saved["color_mode"]
                render.filepath = saved["filepath"]
                render.film_transparent = saved["film_transparent"]
                if saved["eevee_samples"] is not None:
                    scene.eevee.taa_render_samples = saved["eevee_samples"]
                scene.view_settings.view_transform = saved["view_transform"]
                if (restore_camera and saved_camera_matrix is not None
                        and framed_camera is not None
                        and framed_camera.name != created_camera):
                    framed_camera.matrix_world = saved_camera_matrix
                if saved["camera"] is not None and params.get("camera"):
                    scene.camera = saved["camera"]
            except Exception:
                pass


@action("render_turntable")
def render_turntable(params):
    """Render the same subject from several angles -- the fastest way to spot
    modelling mistakes that a single view hides."""
    views = params.get("views") or ["front", "three_quarter", "left", "top"]
    if not isinstance(views, list) or not views:
        raise BridgeError("'views' must be a non-empty list of direction names.",
                          "invalid_parameter")
    if len(views) > 8:
        raise BridgeError("At most 8 views per call.", "invalid_parameter")

    label = workspace.sanitize_name(str(params.get("label") or "turntable"),
                                    "turntable")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")

    images = []
    for view in views:
        sub = dict(params)
        sub.pop("views", None)
        sub["direction"] = view
        sub["filename"] = f"{label}_{stamp}_{workspace.sanitize_name(str(view), 'view')}"
        sub["frame_all"] = True
        result = render_preview(sub)
        images.append({"direction": view, "image_path": result["image_path"],
                       "render_seconds": result["render_seconds"]})

    return {"images": images, "count": len(images), "views": views}


@action("list_previews")
def list_previews(params):
    """Most recent preview renders on disk."""
    directory = workspace.subdir("previews")
    limit = common.clamp(int(params.get("limit", 20)), 1, 200)
    files = []
    for path in directory.glob("*.png"):
        try:
            stat = path.stat()
        except OSError:
            continue
        files.append({
            "path": str(path),
            "name": path.name,
            "size_bytes": stat.st_size,
            "modified": datetime.datetime.fromtimestamp(
                stat.st_mtime).isoformat(timespec="seconds"),
            "_sort": stat.st_mtime,
        })
    files.sort(key=lambda f: f["_sort"], reverse=True)
    for entry in files:
        entry.pop("_sort", None)
    return {"directory": str(directory), "count": len(files),
            "previews": files[:limit]}
