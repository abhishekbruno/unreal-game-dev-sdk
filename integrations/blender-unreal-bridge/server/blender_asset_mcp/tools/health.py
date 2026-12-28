"""Connection and health tools."""

from __future__ import annotations

from .. import paths
from ._common import TIMEOUT_QUICK, mcp, send


@mcp.tool()
def ping() -> dict:
    """Check that this MCP server process is alive. Does not contact Blender."""
    return {"ok": True, "message": "Blender MCP server is alive."}


@mcp.tool()
def ping_blender() -> dict:
    """Check that Blender is running with the AI Bridge started.

    Call this first if any other Blender tool fails to connect.
    """
    return send("ping", timeout=TIMEOUT_QUICK)


@mcp.tool()
def get_blender_version() -> dict:
    """Blender version, build and Python version of the running instance."""
    return send("get_blender_version", timeout=TIMEOUT_QUICK)


@mcp.tool()
def get_bridge_status() -> dict:
    """Bridge health: version, host/port, scene name, open .blend path,
    workspace directories, command counters and the last error.

    Use this to diagnose connection problems or to find out where previews,
    checkpoints and exports are written.
    """
    result = send("get_bridge_status", timeout=TIMEOUT_QUICK)
    result["mcp_server_workspace"] = paths.describe()
    if result.get("ok"):
        blender_root = (result.get("workspace") or {}).get("root")
        server_root = result["mcp_server_workspace"]["root"]
        if blender_root and blender_root != server_root:
            result["workspace_mismatch"] = (
                f"Blender writes to {blender_root} but this MCP server expects "
                f"{server_root}. Paths returned by Blender are authoritative; "
                "set the workspace in the AI Bridge add-on preferences to "
                "align them.")
    return result


@mcp.tool()
def list_bridge_actions() -> dict:
    """List every action the Blender bridge accepts.

    Useful when a structured tool is missing: the action may still exist, and
    execute_blender_python can always fill the gap.
    """
    return send("list_actions", timeout=TIMEOUT_QUICK)
