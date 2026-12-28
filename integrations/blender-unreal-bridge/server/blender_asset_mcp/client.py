"""TCP client for the Blender AI Bridge.

Wire protocol (v1): one JSON object per line, in and out. Requests carry an
"action" plus parameters; responses always carry "ok", and failures carry
"error" and "error_type". The optional "_timeout" field tells Blender how long
it may spend on the command.

This module never imports bpy -- it runs inside the MCP server process.
"""

from __future__ import annotations

import json
import os
import socket

BLENDER_HOST = "127.0.0.1"
BLENDER_PORT = int(os.environ.get("BLENDER_MCP_PORT", "9876"))

# Must match the access token set in the AI Bridge add-on preferences, if any.
BLENDER_TOKEN = os.environ.get("BLENDER_MCP_TOKEN", "").strip()

# Per-category command budgets, in seconds.
TIMEOUT_DEFAULT = 30.0
TIMEOUT_QUICK = 15.0
TIMEOUT_RENDER = 600.0
TIMEOUT_EXPORT = 240.0
TIMEOUT_FILE = 240.0
TIMEOUT_PYTHON = 300.0
TIMEOUT_HEAVY = 120.0

_MAX_RESPONSE_BYTES = 64 * 1024 * 1024

NOT_RUNNING_HINT = (
    "Cannot reach Blender. Check that Blender is open, that the AI Bridge "
    "add-on is enabled, and that the bridge is started from the AI Bridge "
    "panel in the 3D viewport sidebar (press N)."
)


def send(action: str, timeout: float = TIMEOUT_DEFAULT, **params) -> dict:
    """Send one command to Blender and return the parsed response.

    Failures are returned as {"ok": False, "error": ..., "error_type": ...}
    rather than raised, so the agent always sees what went wrong.
    """
    command = {"action": action}
    for key, value in params.items():
        if value is not None:
            command[key] = value
    command["_timeout"] = float(timeout)
    if BLENDER_TOKEN:
        command["_token"] = BLENDER_TOKEN

    payload = json.dumps(command).encode("utf-8") + b"\n"

    try:
        with socket.create_connection((BLENDER_HOST, BLENDER_PORT),
                                      timeout=10.0) as sock:
            sock.settimeout(timeout + 15.0)
            sock.sendall(payload)

            chunks = bytearray()
            while b"\n" not in chunks:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.extend(chunk)
                if len(chunks) > _MAX_RESPONSE_BYTES:
                    return {
                        "ok": False,
                        "error": "Response from Blender was too large.",
                        "error_type": "response_too_large",
                        "action": action,
                    }

    except ConnectionRefusedError:
        return {"ok": False, "error": NOT_RUNNING_HINT,
                "error_type": "bridge_unreachable", "action": action}
    except socket.timeout:
        return {
            "ok": False,
            "error": (f"Blender did not answer '{action}' within "
                      f"{timeout:g}s. A long render or heavy modifier may "
                      "still be running -- check Blender's window."),
            "error_type": "timeout",
            "action": action,
        }
    except OSError as exc:
        return {"ok": False, "error": f"{NOT_RUNNING_HINT} ({exc})",
                "error_type": "bridge_unreachable", "action": action}

    if not chunks.strip():
        return {"ok": False,
                "error": "Blender closed the connection without replying.",
                "error_type": "empty_response", "action": action}

    try:
        response = json.loads(chunks.decode("utf-8").strip())
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"ok": False,
                "error": f"Could not parse Blender's reply: {exc}",
                "error_type": "protocol_error", "action": action}

    if not isinstance(response, dict):
        return {"ok": False,
                "error": f"Unexpected reply type: {type(response).__name__}",
                "error_type": "protocol_error", "action": action}

    response.setdefault("ok", False)
    if not response["ok"]:
        response.setdefault("action", action)
    return response


def is_reachable() -> bool:
    """Cheap connectivity probe, used by tools that want to give better hints."""
    try:
        with socket.create_connection((BLENDER_HOST, BLENDER_PORT), timeout=2.0):
            return True
    except OSError:
        return False
