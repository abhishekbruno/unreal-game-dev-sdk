"""Gateway between the pipeline layer and the existing Blender MCP tools.

The pipeline never speaks the Blender TCP protocol itself. It calls the same
typed MCP tool functions the agent calls, so request validation, timeouts and
error shapes are identical to a direct tool call. This also makes the pipeline
testable: the existing tests stub the ``send`` function in the tool modules,
and a fake gateway can be injected for orchestration tests.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

# tool name -> (module, attribute) inside blender_asset_mcp.tools
_BLENDER_TOOLS: dict[str, tuple[str, str]] = {
    "analyze_game_asset": ("validation", "analyze_game_asset"),
    "validate_game_asset": ("validation", "validate_game_asset"),
    "create_lod": ("validation", "create_lod"),
    "list_collision_objects": ("validation", "list_collision_objects"),
    "create_box_collision": ("validation", "create_box_collision"),
    "create_convex_collision": ("validation", "create_convex_collision"),
    "export_fbx": ("export", "export_fbx"),
    "export_glb": ("export", "export_glb"),
    "export_gltf": ("export", "export_gltf"),
    "export_obj": ("export", "export_obj"),
    "list_exports": ("export", "list_exports"),
    "get_scene_info": ("scene", "get_scene_info"),
    "list_objects": ("scene", "list_objects"),
    "get_object": ("scene", "get_object"),
    "get_mesh_data": ("scene", "get_mesh_data"),
    "ping_blender": ("health", "ping_blender"),
    "get_blender_version": ("health", "get_blender_version"),
    "get_bridge_status": ("health", "get_bridge_status"),
    "apply_transforms": ("transforms", "apply_transforms"),
    "set_origin": ("transforms", "set_origin"),
    "set_transform": ("transforms", "set_transform"),
    "smart_uv_project": ("uv", "smart_uv_project"),
    "unwrap_selected": ("uv", "unwrap_selected"),
    "create_material": ("materials", "create_material"),
    "assign_material": ("materials", "assign_material"),
    "remove_material": ("materials", "remove_material"),
    "triangulate_mesh": ("meshes", "triangulate_mesh"),
    "mesh_cleanup": ("meshes", "mesh_cleanup"),
    "add_decimate": ("modifiers", "add_decimate"),
    "apply_all_modifiers": ("modifiers", "apply_all_modifiers"),
    "rename_object": ("objects", "rename_object"),
}


class BlenderToolError(KeyError):
    """The requested tool name is not part of the allowlisted mapping."""


@runtime_checkable
class BlenderGateway(Protocol):
    """Minimal interface used by the pipeline orchestrator."""

    def call(self, tool: str, **params: Any) -> dict:  # pragma: no cover - protocol
        ...


class ExistingMcpBlenderGateway:
    """Calls the existing Blender Asset MCP tool functions in-process."""

    def __init__(self) -> None:
        import importlib

        self._modules = {
            name: importlib.import_module(f"blender_asset_mcp.tools.{name}")
            for name in {module for module, _ in _BLENDER_TOOLS.values()}
        }

    def resolve(self, tool: str):
        try:
            module_name, attribute = _BLENDER_TOOLS[tool]
        except KeyError as exc:
            raise BlenderToolError(
                f"Tool {tool!r} is not exposed to the pipeline. Allowed tools: "
                f"{', '.join(sorted(_BLENDER_TOOLS))}.") from exc
        return getattr(self._modules[module_name], attribute)

    def call(self, tool: str, **params: Any) -> dict:
        try:
            function = self.resolve(tool)
        except BlenderToolError as exc:
            return {"ok": False, "error": str(exc), "error_type": "unknown_tool"}
        try:
            result = function(**params)
        except TypeError as exc:
            return {"ok": False, "error": f"Invalid parameters for {tool}: {exc}",
                    "error_type": "invalid_parameter"}
        except Exception as exc:  # noqa: BLE001 - the pipeline must never crash on a tool
            return {"ok": False,
                    "error": f"{tool} raised {type(exc).__name__}: {exc}",
                    "error_type": "tool_exception"}
        if not isinstance(result, dict):
            return {"ok": False,
                    "error": f"{tool} returned {type(result).__name__}, expected an object",
                    "error_type": "protocol_error"}
        return result


__all__ = [
    "BlenderGateway",
    "BlenderToolError",
    "ExistingMcpBlenderGateway",
]
