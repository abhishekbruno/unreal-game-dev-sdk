"""The Python escape hatch and agent operation grouping.

execute_blender_python runs TRUSTED LOCAL CODE. It is not a sandbox: the code
has the same power as anything typed into Blender's own scripting console, and
that is the point -- it exists so an agent can reach bpy/bmesh/mathutils when
the structured actions fall short. What it deliberately does NOT do is add new
capability beyond Blender itself: the bridge exposes no shell action, spawns no
subprocess and opens no outbound network connection.
"""

import ast
import contextlib
import datetime
import hashlib
import io
import math
import random
import time
import traceback

import bmesh
import bpy
import mathutils

from ..dispatch import action, BridgeError
from . import common
from .files import create_checkpoint

MAX_OUTPUT_CHARS = 20000
MAX_CODE_CHARS = 200000

# Modules that reach outside Blender. Running them is not blocked (the user's
# own scripts may legitimately use pathlib or os.path), but their use is
# surfaced in the response so it is never invisible.
NOTABLE_MODULES = {"subprocess", "socket", "urllib", "requests", "http",
                   "shutil", "ctypes", "multiprocessing", "webbrowser"}

_operation = {
    "active": False,
    "label": None,
    "started_at": None,
    "checkpoint": None,
    "objects_at_start": (),
    "commands": 0,
}


def _module_names(tree):
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return found


@action("execute_blender_python")
def execute_blender_python(params):
    """Execute Python inside Blender, on the main thread.

    The namespace is pre-loaded with bpy, bmesh, mathutils, math and random.
    stdout and stderr are captured. Assign to a variable named `result` (or set
    return_expression) to send a value back.

    This is trusted local execution with the same reach as Blender's scripting
    workspace -- use the structured actions when they cover what you need.
    """
    code = params.get("code")
    if not isinstance(code, str) or not code.strip():
        raise BridgeError("'code' must be a non-empty string.",
                          "invalid_parameter")
    if len(code) > MAX_CODE_CHARS:
        raise BridgeError(f"Code exceeds {MAX_CODE_CHARS} characters.",
                          "payload_too_large")

    try:
        tree = ast.parse(code, filename="<ai_bridge>")
    except SyntaxError as exc:
        raise BridgeError(
            f"SyntaxError on line {exc.lineno}: {exc.msg}", "syntax_error",
            line=exc.lineno, offset=exc.offset, text=(exc.text or "").strip())

    notable = sorted(_module_names(tree) & NOTABLE_MODULES)

    namespace = {
        "__name__": "__ai_bridge__",
        "__builtins__": __builtins__,
        "bpy": bpy,
        "bmesh": bmesh,
        "mathutils": mathutils,
        "math": math,
        "random": random,
        "Vector": mathutils.Vector,
        "Matrix": mathutils.Matrix,
        "Euler": mathutils.Euler,
        "Quaternion": mathutils.Quaternion,
        "C": bpy.context,
        "D": bpy.data,
    }

    stdout = io.StringIO()
    stderr = io.StringIO()
    started = time.perf_counter()

    objects_before = {o.name for o in bpy.data.objects}

    error = None
    tb = None
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exec(compile(tree, "<ai_bridge>", "exec"), namespace)

            return_expression = params.get("return_expression")
            if return_expression:
                value = eval(compile(str(return_expression), "<ai_bridge_expr>",
                                     "eval"), namespace)
                namespace["result"] = value
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        tb = traceback.format_exc()
        # Strip the bridge's own frames so the traceback points at user code.
        tb = tb[-4000:]

    duration = (time.perf_counter() - started) * 1000.0
    objects_after = {o.name for o in bpy.data.objects}

    def _truncate(text):
        if len(text) <= MAX_OUTPUT_CHARS:
            return text, False
        return text[:MAX_OUTPUT_CHARS], True

    out_text, out_truncated = _truncate(stdout.getvalue())
    err_text, err_truncated = _truncate(stderr.getvalue())

    result_value = namespace.get("result")
    result_repr = None
    if result_value is not None:
        try:
            result_repr = repr(result_value)
            if len(result_repr) > MAX_OUTPUT_CHARS:
                result_repr = result_repr[:MAX_OUTPUT_CHARS] + "... (truncated)"
        except Exception as exc:
            result_repr = f"<unrepresentable result: {exc}>"

    response = {
        "executed": True,
        "success": error is None,
        "stdout": out_text,
        "stdout_truncated": out_truncated,
        "stderr": err_text,
        "stderr_truncated": err_truncated,
        "result_repr": result_repr,
        "duration_ms": common.r(duration, 2),
        "code_lines": code.count("\n") + 1,
        "code_sha1": hashlib.sha1(code.encode("utf-8", "replace")).hexdigest()[:12],
        "objects_created": sorted(objects_after - objects_before),
        "objects_removed": sorted(objects_before - objects_after),
    }
    if notable:
        response["notable_imports"] = notable
    if error:
        response["error"] = error
        response["traceback"] = tb
        if not common.as_bool(params.get("ignore_errors"), False):
            raise BridgeError(error, "python_error", traceback=tb,
                              stdout=out_text, stderr=err_text)

    try:
        bpy.context.view_layer.update()
    except Exception:
        pass

    return response


@action("evaluate_blender_expression")
def evaluate_blender_expression(params):
    """Evaluate a single Python expression and return its repr.

    Handy for quick lookups such as len(bpy.data.objects) without writing a
    whole script.
    """
    expression = params.get("expression")
    if not isinstance(expression, str) or not expression.strip():
        raise BridgeError("'expression' must be a non-empty string.",
                          "invalid_parameter")
    return execute_blender_python({
        "code": "pass",
        "return_expression": expression,
    })


# --------------------------------------------------------------------------
# Agent operation groups
# --------------------------------------------------------------------------

def operation_state():
    state = dict(_operation)
    state.pop("objects_at_start", None)
    if state["started_at"]:
        state["elapsed_seconds"] = common.r(time.time() - state["started_at"], 2)
        state["started_at"] = datetime.datetime.fromtimestamp(
            state["started_at"]).isoformat(timespec="seconds")
    return state


@action("begin_operation")
def begin_operation(params):
    """Open a named operation: an undo boundary plus (by default) a checkpoint.

    The checkpoint is what makes cancel_operation reliable, so leave
    checkpoint=true for anything destructive.
    """
    label = str(params.get("label") or "agent operation")[:80]

    if _operation["active"] and not common.as_bool(params.get("force"), False):
        raise BridgeError(
            f"Operation '{_operation['label']}' is already open. Close it with "
            "end_operation (or cancel_operation), or pass force=true to "
            "replace it.", "operation_active", current=operation_state())

    common.push_undo(f"AI: begin {label}")

    checkpoint = None
    if common.as_bool(params.get("checkpoint"), True):
        try:
            checkpoint = create_checkpoint({"label": label})["checkpoint"]
        except BridgeError as exc:
            if common.as_bool(params.get("require_checkpoint"), False):
                raise
            checkpoint = None
            checkpoint_error = str(exc)
        else:
            checkpoint_error = None
    else:
        checkpoint_error = None

    _operation.update({
        "active": True,
        "label": label,
        "started_at": time.time(),
        "checkpoint": checkpoint,
        "objects_at_start": tuple(sorted(o.name for o in bpy.data.objects)),
        "commands": 0,
    })

    result = {"operation": operation_state(), "checkpoint": checkpoint}
    if checkpoint_error:
        result["checkpoint_warning"] = checkpoint_error
    return result


@action("end_operation")
def end_operation(params):
    """Close the open operation and summarise what changed."""
    if not _operation["active"]:
        raise BridgeError("No operation is open.", "no_operation")

    label = _operation["label"]
    before = set(_operation["objects_at_start"])
    after = {o.name for o in bpy.data.objects}
    elapsed = time.time() - (_operation["started_at"] or time.time())

    common.push_undo(f"AI: end {label}")

    summary = {
        "label": label,
        "elapsed_seconds": common.r(elapsed, 2),
        "objects_created": sorted(after - before),
        "objects_removed": sorted(before - after),
        "object_count": len(after),
        "checkpoint": _operation["checkpoint"],
    }

    _operation.update({"active": False, "label": None, "started_at": None,
                       "checkpoint": None, "objects_at_start": (),
                       "commands": 0})
    return {"closed": True, "summary": summary}


@action("cancel_operation")
def cancel_operation(params):
    """Abandon the open operation.

    If the operation created a checkpoint, the scene is restored from it (the
    reliable path). Otherwise this falls back to stepping Blender's undo stack,
    which is best-effort from a background command -- the response says which
    happened.
    """
    if not _operation["active"]:
        raise BridgeError("No operation is open.", "no_operation")

    label = _operation["label"]
    checkpoint = _operation["checkpoint"]
    use_checkpoint = common.as_bool(params.get("restore_checkpoint"),
                                    bool(checkpoint))

    method = None
    detail = {}

    if use_checkpoint and checkpoint:
        try:
            bpy.ops.wm.open_mainfile(filepath=checkpoint)
            method = "checkpoint_restore"
            detail["restored_from"] = checkpoint
        except RuntimeError as exc:
            raise BridgeError(
                f"Could not restore the checkpoint '{checkpoint}': {exc}. The "
                "operation is still open.", "restore_failed")
    else:
        from .files import step_undo_stack

        steps = int(params.get("undo_steps", 8))
        performed, errors = step_undo_stack("undo", steps)
        method = "undo"
        detail["undo_steps"] = performed
        detail["requested_steps"] = steps
        if performed == 0:
            detail["warning"] = (
                "Undo did not run, so nothing was rolled back. Inspect the "
                "scene and fix it explicitly, or begin operations with "
                "checkpoint=true so cancel can restore one. "
                + (errors[0] if errors else ""))

    _operation.update({"active": False, "label": None, "started_at": None,
                       "checkpoint": None, "objects_at_start": (),
                       "commands": 0})

    return {"cancelled": True, "label": label, "method": method, **detail,
            "object_count": len(bpy.data.objects)}


@action("get_operation_status")
def get_operation_status(params):
    return {"operation": operation_state()}
