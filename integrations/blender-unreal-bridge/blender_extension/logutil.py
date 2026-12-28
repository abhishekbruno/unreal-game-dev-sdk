"""Structured JSONL logging for bridge commands.

One line per command: timestamp, action, duration, success, error. Payloads are
summarised, never dumped -- mesh arrays and Python source are reduced to sizes
and hashes so the log stays readable and free of large blobs.
"""

import datetime
import hashlib
import json
import threading

from . import workspace

_lock = threading.Lock()
_failed_once = False

# Keys whose values must never be written out verbatim.
_BULKY = {"vertices", "edges", "faces", "code", "data", "uvs", "normals", "polygons"}
_MAX_SCALAR_REPR = 80


def _summarize_value(key, value):
    if key in _BULKY:
        if isinstance(value, str):
            digest = hashlib.sha1(value.encode("utf-8", "replace")).hexdigest()[:10]
            return f"<str len={len(value)} sha1={digest}>"
        if isinstance(value, (list, tuple)):
            return f"<list len={len(value)}>"
        return f"<{type(value).__name__}>"
    if isinstance(value, str):
        return value if len(value) <= _MAX_SCALAR_REPR else value[:_MAX_SCALAR_REPR] + "..."
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    if isinstance(value, (list, tuple)):
        if len(value) <= 6 and all(isinstance(v, (int, float, bool, str)) for v in value):
            return list(value)
        return f"<list len={len(value)}>"
    if isinstance(value, dict):
        return f"<dict keys={len(value)}>"
    return f"<{type(value).__name__}>"


def summarize_params(params: dict) -> dict:
    if not isinstance(params, dict):
        return {}
    out = {}
    for key, value in params.items():
        if key.startswith("_"):
            continue
        out[key] = _summarize_value(key, value)
    return out


def log_command(action, params, duration_ms, ok, error=None, error_type=None):
    """Append one structured record. Never raises."""
    global _failed_once
    record = {
        "ts": datetime.datetime.now().isoformat(timespec="milliseconds"),
        "action": action,
        "duration_ms": round(duration_ms, 2),
        "ok": bool(ok),
        "params": summarize_params(params),
    }
    if error:
        record["error"] = str(error)[:500]
    if error_type:
        record["error_type"] = error_type

    try:
        directory = workspace.subdir("logs")
        stamp = datetime.date.today().strftime("%Y%m%d")
        path = directory / f"bridge-{stamp}.log"
        line = json.dumps(record, default=str)
        with _lock:
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
    except Exception as exc:  # logging must never break a command
        if not _failed_once:
            _failed_once = True
            print(f"[AI Bridge] logging disabled ({exc})")


def log_event(message: str):
    """Log a non-command lifecycle event (start/stop/errors)."""
    log_command("_event", {"message": message}, 0.0, True)
