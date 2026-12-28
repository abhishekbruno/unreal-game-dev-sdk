"""Localhost TCP bridge.

Threading contract
------------------
* The listener thread and per-connection threads NEVER touch bpy. They only
  parse JSON and hand work to a queue.
* A Blender timer (`_pump`) runs on the main thread, drains the queue and calls
  dispatch.dispatch(), which is the only place bpy is used.
* The timer is registered as persistent so it survives loading a .blend file.

Wire protocol (v1, unchanged from 0.1): one JSON object per line in, one JSON
object per line out. Requests are {"action": "...", ...}. Responses always carry
an "ok" boolean; failures carry "error" and "error_type".
"""

import json
import queue
import socket
import threading
import time

import bpy

from . import const, logutil, protocol
from .dispatch import dispatch

STATE = {
    "running": False,
    "host": const.HOST,
    "port": const.PORT,
    "started_at": None,
    "command_count": 0,
    "last_command": "",
    "last_command_ok": None,
    "last_error": "",
    "listen_error": "",
    # Read from the add-on preferences in start(), on the main thread, so the
    # socket threads never need to touch bpy to check it.
    "token": "",
}

_command_queue = queue.Queue()
_server_socket = None
_listener_thread = None
_pump_registered = False


# --------------------------------------------------------------------------
# Main thread pump
# --------------------------------------------------------------------------

def _pump():
    """Timer callback. Runs on Blender's main thread."""
    deadline = time.perf_counter() + 0.25  # never hog the UI thread
    while True:
        try:
            request = _command_queue.get_nowait()
        except queue.Empty:
            break

        try:
            response = dispatch(request["command"])
        except Exception as exc:  # dispatch already guards, this is belt & braces
            response = {"ok": False, "error": str(exc),
                        "error_type": type(exc).__name__}

        request["result"] = response
        request["event"].set()

        STATE["command_count"] += 1
        STATE["last_command"] = str(request["command"].get("action", "?"))[:64]
        STATE["last_command_ok"] = bool(response.get("ok"))
        if response.get("ok"):
            STATE["last_error"] = ""
        else:
            STATE["last_error"] = str(response.get("error", ""))[:200]

        _tag_redraw()

        if time.perf_counter() > deadline:
            break

    if STATE["running"]:
        return const.PUMP_INTERVAL
    return None


def _tag_redraw():
    try:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    except Exception:
        pass


def _ensure_pump():
    global _pump_registered
    try:
        if bpy.app.timers.is_registered(_pump):
            _pump_registered = True
            return
    except Exception:
        pass
    # persistent=True keeps the bridge alive across File > Open / checkpoint
    # restores, which would otherwise silently drop the timer.
    bpy.app.timers.register(_pump, first_interval=0.05, persistent=True)
    _pump_registered = True


def _drop_pump():
    global _pump_registered
    try:
        if bpy.app.timers.is_registered(_pump):
            bpy.app.timers.unregister(_pump)
    except Exception:
        pass
    _pump_registered = False


# --------------------------------------------------------------------------
# Socket side (no bpy access below this line)
# --------------------------------------------------------------------------

def _read_line(connection) -> bytes:
    chunks = bytearray()
    while b"\n" not in chunks:
        chunk = connection.recv(65536)
        if not chunk:
            break
        chunks.extend(chunk)
        if len(chunks) > const.MAX_REQUEST_BYTES:
            raise ValueError(
                f"Request exceeds {const.MAX_REQUEST_BYTES} bytes."
            )
    return bytes(chunks)


def _send(connection, payload: dict):
    try:
        data = json.dumps(payload, default=str).encode("utf-8")
    except Exception as exc:
        data = json.dumps({
            "ok": False,
            "error": f"Result was not JSON serialisable: {exc}",
            "error_type": "serialization_error",
        }).encode("utf-8")
    connection.sendall(data + b"\n")


def _handle_client(connection):
    try:
        connection.settimeout(30.0)
        raw = _read_line(connection)
        if not raw.strip():
            return
        if protocol.looks_like_http(raw):
            # Most likely a web page probing localhost. Say nothing useful.
            return

        try:
            command = json.loads(raw.decode("utf-8").strip())
        except Exception as exc:
            _send(connection, {"ok": False, "error": f"Invalid JSON: {exc}",
                               "error_type": "protocol_error"})
            return

        if isinstance(command, dict):
            denied = protocol.check_token(command, STATE["token"])
            if denied is not None:
                _send(connection, denied)
                return

        timeout = const.DEFAULT_COMMAND_TIMEOUT
        if isinstance(command, dict):
            try:
                requested = float(command.pop("_timeout", timeout))
                timeout = max(1.0, min(requested, const.MAX_COMMAND_TIMEOUT))
            except Exception:
                pass

        if not STATE["running"]:
            _send(connection, {"ok": False,
                               "error": "AI Bridge is stopping.",
                               "error_type": "bridge_stopped"})
            return

        request = {"command": command, "event": threading.Event(), "result": None}
        _command_queue.put(request)

        # Generous socket timeout so the wait below is what actually governs.
        connection.settimeout(timeout + 30.0)

        if not request["event"].wait(timeout=timeout):
            _send(connection, {
                "ok": False,
                "error": (
                    f"Blender did not finish the command within {timeout:g}s. "
                    "It may still be running; check Blender's window."
                ),
                "error_type": "timeout",
            })
            return

        _send(connection, request["result"])

    except Exception as exc:
        try:
            _send(connection, {"ok": False, "error": str(exc),
                               "error_type": type(exc).__name__})
        except Exception:
            pass
    finally:
        try:
            connection.close()
        except Exception:
            pass


def _listen():
    global _server_socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Bind to loopback only. This is deliberate and must not be changed.
        sock.bind((const.HOST, const.PORT))
        sock.listen(8)
        sock.settimeout(0.5)
        _server_socket = sock
        print(f"[AI Bridge] listening on {const.HOST}:{const.PORT}")

        while STATE["running"]:
            try:
                connection, peer = sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            if peer[0] != "127.0.0.1":
                try:
                    connection.close()
                except Exception:
                    pass
                continue

            threading.Thread(target=_handle_client, args=(connection,),
                             daemon=True).start()

    except Exception as exc:
        STATE["listen_error"] = str(exc)
        STATE["running"] = False
        print(f"[AI Bridge] listener error: {exc}")
    finally:
        if _server_socket is not None:
            try:
                _server_socket.close()
            except Exception:
                pass
            _server_socket = None


# --------------------------------------------------------------------------
# Lifecycle
# --------------------------------------------------------------------------

def _configured_token() -> str:
    try:
        addon = bpy.context.preferences.addons.get(const.PACKAGE)
        prefs = getattr(addon, "preferences", None) if addon else None
        return (getattr(prefs, "auth_token", "") or "").strip()
    except Exception:
        return ""


def start():
    global _listener_thread
    if STATE["running"]:
        return False, "AI Bridge is already running."

    STATE["running"] = True
    STATE["listen_error"] = ""
    STATE["token"] = _configured_token()
    STATE["started_at"] = time.time()

    _ensure_pump()
    _listener_thread = threading.Thread(target=_listen, daemon=True,
                                        name="AIBridgeListener")
    _listener_thread.start()

    # Give the listener a moment so a bind failure is reported immediately.
    time.sleep(0.15)
    if STATE["listen_error"]:
        STATE["running"] = False
        _drop_pump()
        return False, STATE["listen_error"]

    try:
        from . import workspace
        workspace.ensure_tree()
    except Exception:
        pass

    logutil.log_event(f"bridge started on {const.HOST}:{const.PORT}")
    return True, f"AI Bridge started on {const.HOST}:{const.PORT}"


def stop():
    global _server_socket
    if not STATE["running"]:
        return False, "AI Bridge is not running."

    STATE["running"] = False
    if _server_socket is not None:
        try:
            _server_socket.close()
        except Exception:
            pass
        _server_socket = None

    # Release anyone blocked on the queue.
    while True:
        try:
            pending = _command_queue.get_nowait()
        except queue.Empty:
            break
        pending["result"] = {"ok": False, "error": "AI Bridge stopped.",
                             "error_type": "bridge_stopped"}
        pending["event"].set()

    _drop_pump()
    logutil.log_event("bridge stopped")
    return True, "AI Bridge stopped."


def status() -> dict:
    uptime = None
    if STATE["running"] and STATE["started_at"]:
        uptime = round(time.time() - STATE["started_at"], 1)
    return {
        "running": STATE["running"],
        "host": STATE["host"],
        "port": STATE["port"],
        "bridge_version": const.BRIDGE_VERSION,
        "protocol_version": const.PROTOCOL_VERSION,
        "uptime_seconds": uptime,
        "command_count": STATE["command_count"],
        "last_command": STATE["last_command"],
        "last_command_ok": STATE["last_command_ok"],
        "last_error": STATE["last_error"],
        "listen_error": STATE["listen_error"],
        "queue_depth": _command_queue.qsize(),
        "token_required": bool(STATE["token"]),
    }
