"""Save, checkpoint and undo tools."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from .. import paths
from ._common import TIMEOUT_DEFAULT, TIMEOUT_FILE, TIMEOUT_QUICK, mcp, send


@mcp.tool()
def get_workspace_info() -> dict:
    """Where the bridge writes previews, checkpoints, exports and logs, plus the
    currently open .blend file and whether it has unsaved changes."""
    result = send("get_workspace_info", timeout=TIMEOUT_QUICK)
    result["mcp_server_view"] = paths.describe()
    return result


@mcp.tool()
def save_blend() -> dict:
    """Save the user's open .blend file in place.

    Only do this when the user asks. Fails if the file has never been saved --
    use save_blend_as then.
    """
    return send("save_blend", timeout=TIMEOUT_FILE)


@mcp.tool()
def save_blend_as(
    filename: Annotated[str, Field(description="Filename stem, no path")],
    category: Annotated[
        Literal["checkpoints", "exports", "temp"],
        Field(description="Workspace subdirectory to save into")] = "checkpoints",
    switch_to_new: Annotated[
        bool,
        Field(description="Make Blender adopt the new file as the open "
                          "document. Off by default, so this saves a copy and "
                          "leaves the user's file active.")] = False,
    overwrite: bool = False,
    compress: bool = True,
) -> dict:
    """Save a copy of the scene into the workspace.

    Never writes outside the workspace and, by default, never changes which file
    Blender considers open.
    """
    try:
        paths.check_output_name(filename)
    except paths.WorkspaceError as exc:
        return {"ok": False, "error": str(exc), "error_type": "invalid_parameter"}
    return send("save_blend_as", timeout=TIMEOUT_FILE, filename=filename,
                category=category, switch_to_new=switch_to_new,
                overwrite=overwrite, compress=compress)


@mcp.tool()
def create_checkpoint(
    label: Annotated[
        str,
        Field(description="Short description of what you are about to do, e.g. "
                          "'before boolean cuts'")] = "checkpoint",
) -> dict:
    """Save a timestamped checkpoint copy before risky work.

    Writes <timestamp>_<label>.blend into workspace/checkpoints. The user's own
    .blend file is never touched or re-targeted. Do this before applying
    modifiers, deleting objects, or any multi-step change you might need to back
    out of. begin_operation makes one automatically.
    """
    return send("create_checkpoint", timeout=TIMEOUT_FILE, label=label)


@mcp.tool()
def list_checkpoints(limit: Annotated[int, Field(ge=1, le=200)] = 25) -> dict:
    """Checkpoints on disk, newest first."""
    return send("list_checkpoints", timeout=TIMEOUT_QUICK, limit=limit)


@mcp.tool()
def restore_checkpoint(
    checkpoint: Annotated[
        str, Field(description="Checkpoint filename from list_checkpoints")],
    confirm: Annotated[
        bool,
        Field(description="Must be true; restoring discards unsaved work")] = False,
) -> dict:
    """Load a checkpoint, replacing the current session.

    DESTRUCTIVE: everything unsaved in Blender right now is lost. Confirm with
    the user before calling this with confirm=true.
    """
    return send("restore_checkpoint", timeout=TIMEOUT_FILE,
                checkpoint=checkpoint, confirm=confirm)


@mcp.tool()
def undo(steps: Annotated[int, Field(ge=1, le=50)] = 1) -> dict:
    """Step back through Blender's undo history.

    Undo reflects Blender's UI history, so it reverses whatever happened last --
    including the user's own edits. For rolling back your own work reliably,
    prefer checkpoints.
    """
    return send("undo", timeout=TIMEOUT_DEFAULT, steps=steps)


@mcp.tool()
def redo(steps: Annotated[int, Field(ge=1, le=50)] = 1) -> dict:
    """Step forward through Blender's undo history."""
    return send("redo", timeout=TIMEOUT_DEFAULT, steps=steps)


@mcp.tool()
def push_undo(
    label: Annotated[str, Field(description="Name for this undo step")] = "AI Bridge",
) -> dict:
    """Insert a named undo checkpoint so the user can step back to here."""
    return send("push_undo", timeout=TIMEOUT_QUICK, label=label)
