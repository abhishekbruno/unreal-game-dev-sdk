"""Export tools. Everything lands inside workspace/exports."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from .. import paths
from ._common import TIMEOUT_EXPORT, TIMEOUT_QUICK, Names, mcp, send


def _check(filename: str):
    try:
        paths.check_output_name(filename)
    except paths.WorkspaceError as exc:
        return {"ok": False, "error": str(exc), "error_type": "invalid_parameter"}
    return None


@mcp.tool()
def export_glb(
    filename: Annotated[
        str, Field(description="Filename stem; .glb is added for you")],
    objects: Names = None,
    apply_modifiers: bool = True,
    export_materials: bool = True,
    export_uvs: bool = True,
    export_normals: bool = True,
    export_tangents: Annotated[
        bool,
        Field(description="Needed by some engines for normal maps")] = False,
    export_animations: bool = False,
    y_up: Annotated[
        bool,
        Field(description="Convert Blender's Z-up to glTF's Y-up. Keep true "
                          "unless you know the target wants Z-up.")] = True,
    draco: Annotated[
        bool, Field(description="Draco mesh compression")] = False,
    selected_only: Annotated[
        bool,
        Field(description="When `objects` is omitted: export the selection "
                          "rather than the whole scene")] = True,
    overwrite: bool = True,
) -> dict:
    """Export to a single self-contained .glb file.

    The usual choice for game engines and web viewers: geometry, materials and
    textures in one file. Returns the absolute path and file size.
    """
    bad = _check(filename)
    if bad:
        return bad
    return send("export_glb", timeout=TIMEOUT_EXPORT, filename=filename,
                objects=objects, apply_modifiers=apply_modifiers,
                export_materials=export_materials, export_uvs=export_uvs,
                export_normals=export_normals, export_tangents=export_tangents,
                export_animations=export_animations, y_up=y_up, draco=draco,
                selected_only=selected_only, overwrite=overwrite)


@mcp.tool()
def export_gltf(
    filename: Annotated[str, Field(description="Filename stem; .gltf is added")],
    objects: Names = None,
    apply_modifiers: bool = True,
    export_materials: bool = True,
    export_uvs: bool = True,
    export_normals: bool = True,
    export_tangents: bool = False,
    export_animations: bool = False,
    y_up: bool = True,
    selected_only: bool = True,
    overwrite: bool = True,
) -> dict:
    """Export to .gltf with separate .bin and texture files.

    Use export_glb unless you specifically need the textures as loose files.
    """
    bad = _check(filename)
    if bad:
        return bad
    return send("export_gltf", timeout=TIMEOUT_EXPORT, filename=filename,
                objects=objects, apply_modifiers=apply_modifiers,
                export_materials=export_materials, export_uvs=export_uvs,
                export_normals=export_normals, export_tangents=export_tangents,
                export_animations=export_animations, y_up=y_up,
                selected_only=selected_only, overwrite=overwrite)


@mcp.tool()
def export_fbx(
    filename: Annotated[str, Field(description="Filename stem; .fbx is added")],
    objects: Names = None,
    apply_modifiers: bool = True,
    object_types: Annotated[
        list[Literal["MESH", "EMPTY", "ARMATURE", "CAMERA", "LIGHT", "OTHER"]] | None,
        Field(default=None,
              description="Defaults to MESH, EMPTY and ARMATURE")] = None,
    mesh_smooth_type: Annotated[
        Literal["OFF", "FACE", "EDGE", "SMOOTH_GROUP"],
        Field(description="FACE suits Unreal; EDGE suits Unity")] = "FACE",
    triangulate: bool = False,
    export_animations: bool = False,
    export_tangents: bool = False,
    scale: Annotated[float, Field(gt=0)] = 1.0,
    axis_forward: Literal["X", "Y", "Z", "-X", "-Y", "-Z"] = "-Z",
    axis_up: Literal["X", "Y", "Z", "-X", "-Y", "-Z"] = "Y",
    path_mode: Annotated[
        Literal["AUTO", "ABSOLUTE", "RELATIVE", "MATCH", "STRIP", "COPY"],
        Field(description="COPY places texture files next to the .fbx")] = "COPY",
    embed_textures: bool = False,
    selected_only: bool = True,
    overwrite: bool = True,
) -> dict:
    """Export to .fbx for Unreal or Unity pipelines.

    Defaults to meshes/empties/armatures with modifiers applied. Returns the
    absolute path, file size and the triangle count that was exported.
    """
    bad = _check(filename)
    if bad:
        return bad
    return send("export_fbx", timeout=TIMEOUT_EXPORT, filename=filename,
                objects=objects, apply_modifiers=apply_modifiers,
                object_types=object_types, mesh_smooth_type=mesh_smooth_type,
                triangulate=triangulate, export_animations=export_animations,
                export_tangents=export_tangents, scale=scale,
                axis_forward=axis_forward, axis_up=axis_up,
                path_mode=path_mode, embed_textures=embed_textures,
                selected_only=selected_only, overwrite=overwrite)


@mcp.tool()
def export_obj(
    filename: Annotated[str, Field(description="Filename stem; .obj is added")],
    objects: Names = None,
    apply_modifiers: bool = True,
    export_materials: bool = True,
    export_uvs: bool = True,
    export_normals: bool = True,
    triangulate: bool = False,
    selected_only: bool = True,
) -> dict:
    """Export to .obj. Simple static geometry only -- no animation, no PBR."""
    bad = _check(filename)
    if bad:
        return bad
    return send("export_obj", timeout=TIMEOUT_EXPORT, filename=filename,
                objects=objects, apply_modifiers=apply_modifiers,
                export_materials=export_materials, export_uvs=export_uvs,
                export_normals=export_normals, triangulate=triangulate,
                selected_only=selected_only)


@mcp.tool()
def list_exports() -> dict:
    """Files in the workspace exports directory, newest first."""
    return send("list_exports", timeout=TIMEOUT_QUICK)
