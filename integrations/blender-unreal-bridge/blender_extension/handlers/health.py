"""Connection and health actions."""

import platform
import sys

import bpy

from .. import bridge, const, workspace
from ..dispatch import action, list_actions


@action("ping")
def ping(params):
    """Back-compatible liveness check (shape unchanged since bridge 0.1)."""
    return {
        "message": "Blender AI Bridge is alive",
        "blender_version": bpy.app.version_string,
        "bridge_version": const.BRIDGE_VERSION,
    }


@action("get_blender_version")
def get_blender_version(params):
    return {
        "version_string": bpy.app.version_string,
        "version": list(bpy.app.version),
        "build_branch": bpy.app.build_branch.decode(errors="replace")
        if isinstance(bpy.app.build_branch, bytes) else str(bpy.app.build_branch),
        "build_hash": bpy.app.build_hash.decode(errors="replace")
        if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "background": bool(bpy.app.background),
    }


@action("get_bridge_status")
def get_bridge_status(params):
    status = bridge.status()
    status.update({
        "blender_version": bpy.app.version_string,
        "scene": bpy.context.scene.name,
        "blend_filepath": bpy.data.filepath or None,
        "blend_is_dirty": bool(bpy.data.is_dirty),
        "workspace": workspace.describe(),
        "action_count": len(list_actions()),
    })
    return status


@action("list_actions")
def list_actions_handler(params):
    return {"actions": list_actions()}
