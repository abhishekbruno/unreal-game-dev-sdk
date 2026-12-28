"""Workspace paths as seen from the MCP server process.

Blender enforces its own path rules independently; this module exists so the
server can validate obvious mistakes early and tell the agent where files land.
"""

from __future__ import annotations

import os
from pathlib import Path

SUBDIRS = ("previews", "checkpoints", "exports", "logs", "temp")

_FORBIDDEN = set('<>:"|?*')


class WorkspaceError(ValueError):
    """A path that the workspace rules do not allow."""


def default_root() -> Path:
    # Must match default_root() in blender_extension/workspace.py, so the two
    # processes agree on the workspace without any configuration.
    return Path.home() / "blender-asset-mcp" / "workspace"


def workspace_root() -> Path:
    configured = os.environ.get("BLENDER_MCP_WORKSPACE", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return default_root()


def ensure_tree() -> Path:
    root = workspace_root()
    for name in SUBDIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


def subdir(name: str) -> Path:
    if name not in SUBDIRS:
        raise WorkspaceError(f"Unknown workspace subdirectory: {name}")
    path = workspace_root() / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def check_output_name(value: str, field: str = "filename") -> str:
    """Validate a client supplied output name before it crosses the bridge."""
    raw = (value or "").strip()
    if not raw:
        raise WorkspaceError(f"'{field}' is required.")
    normalised = raw.replace("\\", "/")
    if normalised.startswith("/") or (len(normalised) > 1 and normalised[1] == ":"):
        raise WorkspaceError(
            f"'{field}' must be a name relative to the workspace, not an "
            "absolute path.")
    if ".." in normalised.split("/"):
        raise WorkspaceError(f"'{field}' must not contain '..'.")
    if _FORBIDDEN & set(normalised.replace("/", "")):
        raise WorkspaceError(f"'{field}' contains characters that are not "
                             "allowed in a filename.")
    return raw


def describe() -> dict:
    root = workspace_root()
    return {
        "root": str(root),
        "previews": str(root / "previews"),
        "checkpoints": str(root / "checkpoints"),
        "exports": str(root / "exports"),
        "logs": str(root / "logs"),
        "exists": root.exists(),
    }
