"""Action registry and main-thread dispatcher.

Handlers are plain functions taking a params dict and returning a JSON
serialisable dict (the "ok" flag is added by the dispatcher). They ALWAYS run on
Blender's main thread, driven by the timer pump in bridge.py -- never from the
socket thread.
"""

import time
import traceback

import bpy

from . import logutil

ACTIONS = {}


def settle():
    """Flush pending depsgraph updates after a command.

    Interactive Blender re-evaluates the dependency graph between operators.
    Commands arriving over the bridge must do the same: letting tagged updates
    pile up across commands leaves the graph holding references to datablocks a
    later command already freed, which crashes inside
    deg_update_eval_copy_datablock. Cheap when nothing is tagged.
    """
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass


class BridgeError(Exception):
    """A clean, expected failure that should be reported to the MCP client."""

    def __init__(self, message, code="bridge_error", **details):
        super().__init__(message)
        self.code = code
        self.details = details


def action(name, **meta):
    """Register a handler under a protocol action name."""

    def decorator(func):
        if name in ACTIONS:
            raise RuntimeError(f"Duplicate bridge action: {name}")
        func.bridge_action = name
        func.bridge_meta = meta
        ACTIONS[name] = func
        return func

    return decorator


def list_actions():
    return sorted(ACTIONS)


def dispatch(command: dict) -> dict:
    """Execute one command on the main thread and return a response envelope."""
    if not isinstance(command, dict):
        return {"ok": False, "error": "Command must be a JSON object.",
                "error_type": "protocol_error"}

    name = command.get("action")
    if not name:
        return {"ok": False, "error": "Missing 'action' field.",
                "error_type": "protocol_error"}

    handler = ACTIONS.get(name)
    if handler is None:
        return {
            "ok": False,
            "error": f"Unknown action: {name}",
            "error_type": "unknown_action",
            "available_actions": list_actions(),
        }

    params = {k: v for k, v in command.items() if k != "action"}
    started = time.perf_counter()
    try:
        result = handler(params)
        settle()
        duration = (time.perf_counter() - started) * 1000.0
        if result is None:
            result = {}
        if not isinstance(result, dict):
            result = {"result": result}
        response = {"ok": True}
        response.update(result)
        response["_duration_ms"] = round(duration, 2)
        logutil.log_command(name, params, duration, True)
        return response

    except BridgeError as exc:
        settle()
        duration = (time.perf_counter() - started) * 1000.0
        logutil.log_command(name, params, duration, False, str(exc), exc.code)
        response = {
            "ok": False,
            "error": str(exc),
            "error_type": exc.code,
            "action": name,
            "_duration_ms": round(duration, 2),
        }
        response.update(exc.details)
        return response

    except Exception as exc:
        settle()
        duration = (time.perf_counter() - started) * 1000.0
        tb = traceback.format_exc(limit=8)
        logutil.log_command(name, params, duration, False, str(exc),
                            type(exc).__name__)
        return {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "error_type": type(exc).__name__,
            "action": name,
            "traceback": tb[-3000:],
            "_duration_ms": round(duration, 2),
        }
