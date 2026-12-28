"""The Python escape hatch and agent operation grouping."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from ._common import TIMEOUT_DEFAULT, TIMEOUT_FILE, TIMEOUT_PYTHON, mcp, send


@mcp.tool()
def execute_blender_python(
    code: Annotated[
        str,
        Field(description="Python source. bpy, bmesh, mathutils, math, random, "
                          "Vector, Matrix, Euler, Quaternion, C (context) and "
                          "D (data) are already in scope.")],
    return_expression: Annotated[
        str | None,
        Field(default=None,
              description="Expression evaluated after the code runs; its value "
                          "is returned as result_repr")] = None,
    ignore_errors: Annotated[
        bool,
        Field(description="Report an exception in the result instead of "
                          "failing the call")] = False,
) -> dict:
    """Run Python inside Blender on the main thread. The escape hatch.

    Use this when the structured tools cannot express what you need: bmesh
    surgery, geometry nodes, uncommon operators, bulk edits. Prefer the
    structured tools when they fit -- they validate inputs and return tidy
    results.

    Captures stdout and stderr, returns the traceback on failure, and reports
    which objects appeared or disappeared. Assign to a variable named `result`
    (or pass return_expression) to send a value back.

    This is TRUSTED LOCAL EXECUTION: the code has the same reach as Blender's
    own scripting console, in the user's live session. There is no shell tool,
    no subprocess and no outbound network in this bridge -- do not try to add
    them here.
    """
    return send("execute_blender_python", timeout=TIMEOUT_PYTHON, code=code,
                return_expression=return_expression,
                ignore_errors=ignore_errors)


@mcp.tool()
def evaluate_blender_expression(
    expression: Annotated[
        str,
        Field(description="A single Python expression, e.g. "
                          "len(bpy.data.objects)")],
) -> dict:
    """Evaluate one Python expression in Blender and return its repr.

    A quick lookup that does not need a whole script.
    """
    return send("evaluate_blender_expression", timeout=TIMEOUT_PYTHON,
                expression=expression)


@mcp.tool()
def begin_operation(
    label: Annotated[
        str,
        Field(description="What this group of commands is doing, e.g. "
                          "'build wooden crate'")],
    checkpoint: Annotated[
        bool,
        Field(description="Save a checkpoint now. This is what makes "
                          "cancel_operation reliable.")] = True,
    require_checkpoint: Annotated[
        bool,
        Field(description="Fail if the checkpoint cannot be written, instead "
                          "of continuing without one")] = False,
    force: Annotated[
        bool, Field(description="Replace an operation that is already open")] = False,
) -> dict:
    """Open a named operation: an undo boundary plus a checkpoint.

    Wrap multi-step asset work in begin_operation / end_operation so it reads as
    one task in Blender's history and can be abandoned in one call.
    """
    return send("begin_operation", timeout=TIMEOUT_FILE, label=label,
                checkpoint=checkpoint, require_checkpoint=require_checkpoint,
                force=force)


@mcp.tool()
def end_operation() -> dict:
    """Close the open operation and summarise what changed.

    Returns which objects were created and removed, and how long it took.
    """
    return send("end_operation", timeout=TIMEOUT_DEFAULT)


@mcp.tool()
def cancel_operation(
    restore_checkpoint: Annotated[
        bool | None,
        Field(default=None,
              description="Restore from the operation's checkpoint. Defaults to "
                          "true when one exists -- the only reliable rollback.")] = None,
    undo_steps: Annotated[
        int,
        Field(ge=1, le=50,
              description="Undo steps to try when there is no checkpoint")] = 8,
) -> dict:
    """Abandon the open operation and roll back.

    With a checkpoint this reloads it, which DISCARDS everything done since
    begin_operation -- including any of the user's own edits in that window.
    Without one it falls back to stepping the undo stack, which is best effort;
    the response says which path was taken.
    """
    return send("cancel_operation", timeout=TIMEOUT_FILE,
                restore_checkpoint=restore_checkpoint, undo_steps=undo_steps)


@mcp.tool()
def get_operation_status() -> dict:
    """Whether an operation is open, its label, elapsed time and checkpoint."""
    return send("get_operation_status", timeout=TIMEOUT_DEFAULT)
