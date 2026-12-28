"""Saving, checkpoints and undo.

Checkpoints are always written as *copies* into workspace/checkpoints. Blender's
"save a copy" mode leaves bpy.data.filepath pointing at the user's own file, so
creating a checkpoint can never overwrite or re-target their work.
"""

import datetime

import bpy

from .. import workspace
from ..dispatch import action, BridgeError
from . import common


def _blend_state():
    return {
        "blend_filepath": bpy.data.filepath or None,
        "is_dirty": bool(bpy.data.is_dirty),
        "scene": bpy.context.scene.name,
    }


@action("save_blend")
def save_blend(params):
    """Save the currently open .blend file in place.

    Fails clearly if the file has never been saved -- use save_blend_as then.
    """
    if not bpy.data.filepath:
        raise BridgeError(
            "This blend file has never been saved, so there is no path to save "
            "to. Use save_blend_as with a filename, or save it once in Blender.",
            "no_blend_path")
    try:
        bpy.ops.wm.save_mainfile()
    except RuntimeError as exc:
        raise BridgeError(f"Save failed: {exc}", "save_failed") from exc
    return {"saved": bpy.data.filepath, **_blend_state()}


@action("save_blend_as")
def save_blend_as(params):
    """Save a copy of the scene into workspace/checkpoints (or a chosen
    workspace subdirectory).

    By default this saves a COPY, so the file you have open in Blender stays the
    active document. Pass switch_to_new=true to make Blender adopt the new path.
    """
    filename = params.get("filename") or params.get("name")
    if not filename:
        raise BridgeError("'filename' is required.", "invalid_parameter")

    category = str(params.get("category", "checkpoints"))
    if category not in workspace.SUBDIRS:
        raise BridgeError(f"category must be one of {list(workspace.SUBDIRS)}.",
                          "invalid_parameter")

    stem = workspace.sanitize_name(str(filename).rsplit(".blend", 1)[0], "scene")
    try:
        path = workspace.resolve_output(stem + ".blend", category)
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    if path.exists() and not common.as_bool(params.get("overwrite"), False):
        raise BridgeError(f"{path} already exists. Pass overwrite=true to "
                          "replace it.", "file_exists")

    as_copy = not common.as_bool(params.get("switch_to_new"), False)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=as_copy,
                                    compress=common.as_bool(
                                        params.get("compress"), True))
    except RuntimeError as exc:
        raise BridgeError(f"Save failed: {exc}", "save_failed") from exc

    return {
        "path": str(path),
        "relative_path": workspace.relative_to_root(path),
        "size_bytes": workspace.file_size(path),
        "saved_as_copy": as_copy,
        **_blend_state(),
    }


@action("create_checkpoint")
def create_checkpoint(params):
    """Save a timestamped checkpoint copy before risky work.

    Filename is "<timestamp>_<label>.blend" in workspace/checkpoints. The user's
    own .blend file is never touched.
    """
    label = workspace.sanitize_name(str(params.get("label") or "checkpoint"),
                                    "checkpoint", max_length=48)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = f"{stamp}_{label}.blend"

    try:
        path = workspace.resolve_output(filename, "checkpoints")
    except workspace.PathError as exc:
        raise BridgeError(str(exc), "path_not_allowed") from exc

    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, compress=True)
    except RuntimeError as exc:
        raise BridgeError(
            f"Could not write the checkpoint: {exc}", "checkpoint_failed") from exc

    if not path.exists():
        raise BridgeError("Blender reported success but no checkpoint file "
                          "appeared.", "checkpoint_failed")

    return {
        "checkpoint": str(path),
        "relative_path": workspace.relative_to_root(path),
        "label": label,
        "timestamp": stamp,
        "size_bytes": workspace.file_size(path),
        "original_blend": bpy.data.filepath or None,
    }


@action("list_checkpoints")
def list_checkpoints(params):
    directory = workspace.subdir("checkpoints")
    limit = common.clamp(int(params.get("limit", 25)), 1, 200)
    entries = []
    for path in directory.glob("*.blend"):
        try:
            stat = path.stat()
        except OSError:
            continue
        entries.append({
            "path": str(path),
            "name": path.name,
            "size_bytes": stat.st_size,
            "modified": datetime.datetime.fromtimestamp(
                stat.st_mtime).isoformat(timespec="seconds"),
            "_sort": stat.st_mtime,
        })
    entries.sort(key=lambda e: e["_sort"], reverse=True)
    for entry in entries:
        entry.pop("_sort", None)
    return {"directory": str(directory), "count": len(entries),
            "checkpoints": entries[:limit]}


@action("restore_checkpoint")
def restore_checkpoint(params):
    """Load a checkpoint, discarding unsaved changes in the current session.

    Requires confirm=true because everything not saved is lost.
    """
    name = params.get("checkpoint") or params.get("name")
    if not name:
        raise BridgeError("'checkpoint' is required (a filename from "
                          "list_checkpoints).", "invalid_parameter")
    if not common.as_bool(params.get("confirm"), False):
        raise BridgeError(
            "Restoring replaces the current session's unsaved work. Call again "
            "with confirm=true.", "confirmation_required")

    directory = workspace.subdir("checkpoints")
    path = directory / str(name).replace("\\", "/").split("/")[-1]
    if not path.exists():
        raise BridgeError(f"No checkpoint named '{path.name}'.",
                          "file_not_found")

    try:
        bpy.ops.wm.open_mainfile(filepath=str(path))
    except RuntimeError as exc:
        raise BridgeError(f"Could not open the checkpoint: {exc}",
                          "open_failed") from exc

    return {"restored": str(path), **_blend_state()}


@action("undo")
def undo(params):
    """Step backwards in Blender's undo stack.

    Undo is driven by Blender's UI history, so it reverses whatever the *user*
    or the bridge did last. It is best-effort from a background command: check
    the returned scene state, and prefer checkpoints for anything important.
    """
    performed, errors = step_undo_stack("undo",
                                        int(params.get("steps", 1)))
    if performed == 0:
        raise BridgeError(
            "Undo did not run. Blender's undo stack needs a window context and "
            f"may be empty. ({errors[0] if errors else 'no further detail'})",
            "undo_failed")

    return {"steps_undone": performed, "requested": int(params.get("steps", 1)),
            "errors": errors, "scene": _scene_digest()}


def step_undo_stack(direction, steps):
    """Step Blender's undo stack. Returns (steps_performed, errors).

    Refuses outright without a window: bpy.ops.ed.undo in a windowless session
    is not a clean failure, it can crash Blender.
    """
    steps = common.clamp(int(steps), 1, 50)
    if not common.has_window():
        return 0, ["Blender has no window, so the undo stack is unavailable. "
                   "Use checkpoints to roll back instead."]

    operator = bpy.ops.ed.undo if direction == "undo" else bpy.ops.ed.redo
    performed = 0
    errors = []
    for _ in range(steps):
        try:
            with common.view3d_context():
                operator()
            performed += 1
        except RuntimeError as exc:
            errors.append(str(exc))
            break
    return performed, errors


@action("redo")
def redo(params):
    steps = int(params.get("steps", 1))
    performed, errors = step_undo_stack("redo", steps)
    if performed == 0:
        raise BridgeError(
            "Redo did not run (nothing to redo, or no window context). "
            f"({errors[0] if errors else 'no further detail'})", "redo_failed")

    return {"steps_redone": performed, "requested": steps,
            "errors": errors, "scene": _scene_digest()}


@action("push_undo")
def push_undo(params):
    """Insert an undo checkpoint with a label."""
    message = str(params.get("label") or params.get("message") or "AI Bridge")
    ok = common.push_undo(message)
    return {"pushed": ok, "label": message}


def _scene_digest():
    scene = bpy.context.scene
    return {
        "object_count": len(scene.objects),
        "objects": sorted(o.name for o in scene.objects)[:60],
        "active": (bpy.context.view_layer.objects.active.name
                   if bpy.context.view_layer.objects.active else None),
    }


@action("get_workspace_info")
def get_workspace_info(params):
    workspace.ensure_tree()
    return {"workspace": workspace.describe(), **_blend_state()}
