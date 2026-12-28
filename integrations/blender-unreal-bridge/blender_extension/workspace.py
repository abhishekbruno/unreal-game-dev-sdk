"""Workspace resolution and path validation for the AI Bridge.

Every filesystem write performed on behalf of an MCP client is constrained to
the configured workspace directory. Reads are additionally allowed from the
directory of the currently open .blend file (so existing textures can be
loaded), and from anywhere only if the user explicitly opts in via the add-on
preferences.
"""

import os
from pathlib import Path

import bpy

from . import const

SUBDIRS = ("previews", "checkpoints", "exports", "logs", "temp")

_FORBIDDEN = set('<>:"|?*')


class PathError(Exception):
    """Raised when a requested path is outside the allowed area."""


def _prefs():
    try:
        addon = bpy.context.preferences.addons.get(const.PACKAGE)
    except Exception:
        return None
    return getattr(addon, "preferences", None) if addon else None


def default_root() -> Path:
    # Must match default_root() in the MCP server's paths.py.
    return Path.home() / "blender-asset-mcp" / "workspace"


def root() -> Path:
    """Absolute workspace root. Never raises."""
    prefs = _prefs()
    configured = ""
    if prefs is not None:
        configured = (getattr(prefs, "workspace_root", "") or "").strip()
    if configured:
        try:
            return Path(bpy.path.abspath(configured)).resolve()
        except Exception:
            pass
    return default_root()


def allow_outside_reads() -> bool:
    prefs = _prefs()
    return bool(prefs and getattr(prefs, "allow_outside_reads", False))


def ensure_tree() -> Path:
    """Create the workspace tree if missing and return the root."""
    base = root()
    for name in ("",) + SUBDIRS:
        try:
            (base / name if name else base).mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
    return base


def subdir(name: str) -> Path:
    """Return (and create) one of the well known workspace subdirectories."""
    if name not in SUBDIRS:
        raise PathError(f"Unknown workspace subdirectory: {name}")
    path = root() / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def sanitize_name(value: str, fallback: str = "untitled", max_length: int = 64) -> str:
    """Turn an arbitrary label into a safe filename stem."""
    value = (value or "").strip()
    cleaned = []
    for ch in value:
        if ch.isalnum() or ch in "-_. ":
            cleaned.append(ch)
        else:
            cleaned.append("_")
    out = "".join(cleaned).strip(" .")
    out = "_".join(out.split())
    while "__" in out:
        out = out.replace("__", "_")
    out = out[:max_length].strip("_. ")
    return out or fallback


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def resolve_output(relative: str, category: str, default_ext: str = "") -> Path:
    """Resolve a client supplied output path inside a workspace subdirectory.

    Only relative paths are accepted; absolute paths, drive letters, `..`
    segments and reserved characters are rejected.
    """
    base = subdir(category)
    raw = (relative or "").strip().replace("\\", "/")
    if not raw:
        raise PathError("An output filename is required.")
    if raw.startswith("/") or (len(raw) > 1 and raw[1] == ":"):
        raise PathError(
            f"Absolute paths are not allowed. Give a name relative to the "
            f"workspace '{category}' directory."
        )
    parts = []
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise PathError("Path traversal ('..') is not allowed.")
        if _FORBIDDEN & set(part):
            raise PathError(f"Invalid characters in path segment: {part!r}")
        parts.append(part)
    if not parts:
        raise PathError("An output filename is required.")

    candidate = base.joinpath(*parts)
    if default_ext and candidate.suffix.lower() != default_ext.lower():
        candidate = candidate.with_name(candidate.name + default_ext)

    if not _is_within(candidate.parent if candidate.parent.exists() else candidate, base):
        raise PathError("Resolved path escapes the workspace.")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    return candidate


def resolve_input(path_value: str) -> Path:
    """Resolve a client supplied path that will be READ.

    Allowed: anything inside the workspace, anything next to the open .blend
    file, or -- only when the user enabled it in preferences -- any path.
    """
    raw = (path_value or "").strip()
    if not raw:
        raise PathError("A file path is required.")
    try:
        candidate = Path(bpy.path.abspath(raw)).resolve()
    except Exception as exc:
        raise PathError(f"Could not resolve path: {exc}") from exc

    if not candidate.is_absolute():
        candidate = (root() / candidate).resolve()

    if _is_within(candidate, root()):
        return candidate

    blend = bpy.data.filepath
    if blend:
        blend_dir = Path(blend).resolve().parent
        if _is_within(candidate, blend_dir):
            return candidate

    if allow_outside_reads():
        return candidate

    raise PathError(
        "Path is outside the workspace. Place the file under "
        f"{root()} (or next to the open .blend file), or enable "
        "'Allow reads outside workspace' in the AI Bridge preferences."
    )


def describe() -> dict:
    base = root()
    return {
        "root": str(base),
        "exists": base.exists(),
        "previews": str(base / "previews"),
        "checkpoints": str(base / "checkpoints"),
        "exports": str(base / "exports"),
        "logs": str(base / "logs"),
        "allow_outside_reads": allow_outside_reads(),
    }


def relative_to_root(path) -> str:
    try:
        return str(Path(path).resolve().relative_to(root().resolve()))
    except Exception:
        return str(path)


def file_size(path) -> int:
    try:
        return os.path.getsize(path)
    except Exception:
        return 0
