"""Pipeline tools: validate -> export -> package -> Unreal import -> verify.

These tools compose the existing Blender tools into the production asset
handoff. They never replace or duplicate the single-purpose Blender tools and
never talk to Unreal directly: import execution is requested through the
existing Unreal MCP gateway when one is configured and allowed, otherwise the
pipeline returns an operator-ready import request + Unreal Python script.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from ..pipeline.config import ConfigError
from ..pipeline.directories import LibraryError
from ..pipeline.export_pipeline import ExportFormatError
from ..pipeline.feedback import ReportError
from ..pipeline.manifest import ManifestError
from ..pipeline.pipeline import AssetPipeline
from ..pipeline.profiles import ProfileError
from ..pipeline.unreal_import import ImportPlanError
from ._common import mcp

AssetName = Annotated[
    str,
    Field(min_length=2, max_length=64,
          description="Asset name in lowercase snake_case, e.g. 'wooden_crate_01'",
          pattern=r"^[a-z][a-z0-9_]{1,63}$"),
]
AssetType = Annotated[
    str,
    Field(description="'environment', 'character' (skeletal) or 'prop'"),
]
ProfileName = Annotated[
    str | None,
    Field(default=None,
          description="Quality profile: prototype, standard, high or cinematic "
                      "(defaults to the pipeline config, usually 'standard')"),
]
ObjectNames = Annotated[
    list[str] | None,
    Field(default=None,
          description="Blender object names; omit to analyse/export the "
                      "current selection, else the whole scene"),
]


def _pipeline() -> AssetPipeline:
    return AssetPipeline()


def _dispatch(method: str, **kwargs) -> dict:
    """Call an AssetPipeline method and turn domain errors into tool results."""
    try:
        engine = _pipeline()
        return getattr(engine, method)(**kwargs)
    except ImportPlanError as exc:
        return {"ok": False, "status": "not_ready", "error_type": "import_plan_error",
                "error": str(exc)}
    except ReportError as exc:
        return {"ok": False, "status": "invalid_report",
                "error_type": "invalid_report", "error": str(exc)}
    except (LibraryError, ConfigError, ProfileError, ExportFormatError,
            ManifestError, ValueError) as exc:
        return {"ok": False, "status": "invalid_request",
                "error_type": "invalid_parameter", "error": str(exc)}


@mcp.tool()
def pipeline_status(
    check_blender: Annotated[
        bool,
        Field(description="Ping Blender through the bridge (default false)")] = False,
    check_unreal: Annotated[
        bool,
        Field(description="Probe the configured existing Unreal MCP gateway "
                          "and list its tools (default false)")] = False,
) -> dict:
    """Show the asset pipeline configuration, quality profiles and library
    counts, and optionally check whether Blender and the configured Unreal MCP
    gateway are reachable. Read-only; safe to call first.
    """
    return _dispatch("status", check_blender=check_blender, check_unreal=check_unreal)


@mcp.tool()
def pipeline_validate_asset(
    asset_name: AssetName,
    asset_type: AssetType,
    profile: ProfileName = None,
    objects: ObjectNames = None,
) -> dict:
    """Validate a Blender asset for Unreal handoff without exporting.

    Calls the existing analyze_game_asset and validate_game_asset tools, then
    checks the quality profile's budgets (triangles, vertices, materials,
    texture resolution, LODs), transforms, UVs, PBR material assignment,
    texture files and naming conventions. Writes the manifest and a Blender
    validation report under <asset>/Validation. Returns failing_rules and
    correction_requests when blocked, and reports 'blocked' honestly when
    Blender is unreachable.
    """
    return _dispatch("validate_asset", asset_name=asset_name, asset_type=asset_type,
                     profile_name=profile, objects=objects)


@mcp.tool()
def pipeline_export_asset(
    asset_name: AssetName,
    asset_type: AssetType,
    profile: ProfileName = None,
    asset_format: Annotated[
        str,
        Field(description="Mesh export format: 'fbx' (primary for Unreal), "
                          "'glb' or 'gltf'")] = "fbx",
    objects: ObjectNames = None,
    export_animations: Annotated[
        bool | None,
        Field(default=None,
              description="Override animation export; defaults to true for "
                          "characters and false otherwise")] = None,
    export_tangents: Annotated[
        bool | None,
        Field(default=None,
              description="Override tangent export; defaults to true when a "
                          "normal map is referenced")] = None,
    overwrite: Annotated[
        bool, Field(description="Overwrite an existing export file")] = True,
) -> dict:
    """Validate, export and package a Blender asset for Unreal.

    Refuses to export when Blender-side validation fails or Blender is
    unreachable. Otherwise exports through the existing export_fbx / export_glb
    / export_gltf tools with Unreal-friendly options, verifies the exported
    file header, copies it into Assets/<Category>/<asset>/Meshes, copies and
    header-checks PNG/JPEG textures into Textures, writes material descriptors
    into Materials, and updates the manifest with a content fingerprint. The
    next step is pipeline_plan_unreal_import or pipeline_request_unreal_import.
    """
    return _dispatch("export_asset", asset_name=asset_name, asset_type=asset_type,
                     profile_name=profile, asset_format=asset_format,
                     objects=objects, export_animations=export_animations,
                     export_tangents=export_tangents, overwrite=overwrite)


@mcp.tool()
def pipeline_plan_unreal_import(
    asset_name: AssetName,
    asset_type: AssetType,
    profile: ProfileName = None,
    ue_version: Annotated[
        str | None,
        Field(default=None,
              description="Target Unreal version for Nanite eligibility, e.g. "
                          "'5.8.4'; optional")] = None,
    rendering_api: Annotated[
        str | None,
        Field(default=None,
              description="Target rendering API, e.g. 'dx12' or 'vulkan'; "
                          "optional")] = None,
    nanite: Annotated[
        bool,
        Field(description="Explicitly request Nanite for an eligible static "
                          "mesh (never enabled automatically)")] = False,
    parent_materials: Annotated[
        dict[str, str] | None,
        Field(default=None,
              description="Optional map of material name -> existing "
                          "parent material content path (/Game/...); no parent "
                          "materials are invented")] = None,
    allow_overwrite: Annotated[
        bool,
        Field(description="Allow replacing assets inside this asset's own "
                          "destination folder")] = True,
    force_reimport: Annotated[
        bool,
        Field(description="Re-import even when the fingerprint already "
                          "matches the imported fingerprint")] = False,
    build_lods: Annotated[
        bool,
        Field(description="Ask Unreal to build static-mesh LODs from the "
                          "profile's LOD budget")] = True,
) -> dict:
    """Generate the Unreal import request and Unreal Python script for an
    exported asset, without contacting Unreal.

    Reads the manifest and packaged files, maps them to a destination under
    /Game/<content root>/<Category>/<asset_name>/{Meshes,Textures,Materials},
    and writes <asset>.unreal_import.json plus a guarded, self-contained
    <asset>.unreal_import.py that refuses dirty destinations, imports FBX/GLB
    and textures, configures sRGB/compression, LODs, collision fallback and
    opt-in Nanite, saves only assets it owns, and writes a verification report.
    Idempotent: when the deliverable fingerprint already matches the verified
    import, the request is marked 'verified' and the script skips unchanged.
    """
    return _dispatch("plan_unreal_import", asset_name=asset_name,
                     asset_type=asset_type, profile_name=profile,
                     ue_version=ue_version, rendering_api=rendering_api,
                     nanite_requested=nanite, parent_materials=parent_materials,
                     allow_overwrite=allow_overwrite,
                     force_reimport=force_reimport, build_lods=build_lods)


@mcp.tool()
def pipeline_request_unreal_import(
    asset_name: AssetName,
    asset_type: AssetType,
    profile: ProfileName = None,
    ue_version: Annotated[
        str | None,
        Field(default=None,
              description="Target Unreal version for Nanite eligibility; "
                          "optional")] = None,
    rendering_api: Annotated[
        str | None,
        Field(default=None,
              description="Target rendering API for Nanite eligibility; "
                          "optional")] = None,
    nanite: Annotated[
        bool,
        Field(description="Explicitly request Nanite for an eligible static "
                          "mesh (never enabled automatically)")] = False,
    parent_materials: Annotated[
        dict[str, str] | None,
        Field(default=None,
              description="Optional map of material name -> existing parent "
                          "material content path (/Game/...)")] = None,
    allow_overwrite: Annotated[
        bool,
        Field(description="Allow replacing assets inside this asset's own "
                          "destination folder")] = True,
    force_reimport: Annotated[
        bool,
        Field(description="Re-import even when the fingerprint already "
                          "matches the imported fingerprint")] = False,
    build_lods: Annotated[
        bool,
        Field(description="Ask Unreal to build static-mesh LODs from the "
                          "profile's LOD budget")] = True,
) -> dict:
    """Plan the import, then request it through the *existing* Unreal MCP.

    Probes the configured Unreal MCP gateway for an import tool. If the gateway
    allows an import call with a request payload/path argument, the tool is
    called once and any verification report produced by the generated script is
    ingested automatically. If no gateway is configured, or its fail-closed
    policy exposes no import capability, the import request and script are
    still written and the result honestly reports 'not_configured' or
    'blocked_by_gateway' with executed=false; nothing is sent to Unreal.
    """
    return _dispatch("request_unreal_import", asset_name=asset_name,
                     asset_type=asset_type, profile_name=profile,
                     ue_version=ue_version, rendering_api=rendering_api,
                     nanite_requested=nanite, parent_materials=parent_materials,
                     allow_overwrite=allow_overwrite,
                     force_reimport=force_reimport, build_lods=build_lods)


@mcp.tool()
def pipeline_record_import_result(
    asset_name: AssetName,
    asset_type: AssetType,
    report: Annotated[
        dict | None,
        Field(default=None,
              description="Verification report object produced by the Unreal "
                          "import script (status/imported/issues/...)")] = None,
    report_path: Annotated[
        str | None,
        Field(default=None,
              description="Path to the verification report JSON; defaults to "
                          "Manifests/<asset>.unreal_report.json")] = None,
) -> dict:
    """Record and verify the Unreal-side import result for an asset.

    Pass the report JSON produced inside Unreal (inline or by path). The tool
    cross-checks it against the manifest and import request: mesh/texture
    existence, material instances, collision, LOD counts, fingerprint match and
    save failures. Returns 'verified' (with optional warnings), 'failed' (with
    issues owned by Blender, Unreal or the environment) or 'blocked', plus
    correction requests naming the MCP that should act next.
    """
    return _dispatch("ingest_import_report", asset_name=asset_name,
                     asset_type=asset_type, report=report,
                     report_path=report_path)


@mcp.tool()
def pipeline_run_feedback_loop(
    asset_name: AssetName,
    asset_type: AssetType,
    profile: ProfileName = None,
    asset_format: Annotated[
        str,
        Field(description="Mesh export format: 'fbx' (primary), 'glb' or "
                          "'gltf'")] = "fbx",
    objects: ObjectNames = None,
    max_retries: Annotated[
        int | None,
        Field(default=None, ge=0, le=5,
              description="Additional attempts after the first (0..5); defaults "
                          "to the pipeline config (usually 2)")] = None,
    auto_fix: Annotated[
        bool,
        Field(description="Automatically apply only safe Blender fixes "
                          "(apply transforms, smart UV project) between "
                          "attempts")] = False,
    execute_unreal: Annotated[
        bool,
        Field(description="Request the import through the configured existing "
                          "Unreal MCP gateway after export (false only plans "
                          "the import artifacts)")] = True,
    ue_version: Annotated[
        str | None,
        Field(default=None,
              description="Target Unreal version for Nanite eligibility, e.g. "
                          "'5.8.4'; optional")] = None,
    rendering_api: Annotated[
        str | None,
        Field(default=None,
              description="Target rendering API for Nanite eligibility, e.g. "
                          "'dx12'; optional")] = None,
    nanite: Annotated[bool, Field(description="Explicit opt-in for Nanite on eligible static meshes")] = False,
    parent_materials: Annotated[
        dict[str, str] | None,
        Field(default=None,
              description="Optional material name -> /Game/... parent material")] = None,
    allow_overwrite: Annotated[bool, Field(description="Allow replacing assets inside the asset's own destination folder")] = True,
    force_reimport: Annotated[bool, Field(description="Re-import even when the fingerprint is unchanged")] = False,
    build_lods: Annotated[bool, Field(description="Ask Unreal to build static-mesh LODs")] = True,
    export_animations: Annotated[
        bool | None,
        Field(default=None,
              description="Override animation export; defaults to true for "
                          "characters and false otherwise")] = None,
    export_tangents: Annotated[
        bool | None,
        Field(default=None,
              description="Override tangent export; defaults to true when a "
                          "normal map is referenced")] = None,
    overwrite: Annotated[bool, Field(description="Overwrite an existing export file")] = True,
) -> dict:
    """Run the bounded two-way feedback loop: validate -> export -> request
    Unreal import -> verify -> correct.

    Each attempt exports the asset and requests the Unreal import through the
    existing gateway. Blocking issues are classified by owner (Blender, Unreal
    or environment) into correction requests; with auto_fix=true the safe
    subset (apply_transforms, smart_uv_project on the exact objects Blender
    reported) is applied before retrying. The retry budget is hard-capped at 5
    extra attempts so the loop can never run forever. If no live Unreal import
    is possible the loop stops at 'awaiting_verification' and explains the next
    step instead of pretending the import happened.
    """
    return _dispatch("run_feedback_loop", asset_name=asset_name,
                     asset_type=asset_type, profile_name=profile,
                     asset_format=asset_format, objects=objects,
                     max_retries=max_retries, auto_fix=auto_fix,
                     execute_unreal=execute_unreal, ue_version=ue_version,
                     rendering_api=rendering_api, nanite_requested=nanite,
                     parent_materials=parent_materials,
                     allow_overwrite=allow_overwrite,
                     force_reimport=force_reimport, build_lods=build_lods,
                     export_animations=export_animations,
                     export_tangents=export_tangents, overwrite=overwrite)


@mcp.tool()
def pipeline_get_manifest(
    asset_name: AssetName,
    asset_type: Annotated[
        str | None,
        Field(default=None,
              description="Optional category hint; omit to search all "
                          "categories")] = None,
) -> dict:
    """Return the machine-readable manifest for an asset (identity, quality
    profile, packaged files, per-stage validation status, content fingerprint,
    Unreal import status/issues and history). Read-only.
    """
    return _dispatch("get_manifest", asset_name=asset_name, asset_type=asset_type)


@mcp.tool()
def pipeline_list_assets(
    category: Annotated[
        str | None,
        Field(default=None,
              description="'Environment', 'Characters' or 'Props'; omit for "
                          "all categories")] = None,
) -> dict:
    """List assets in the pipeline library with their validation overall,
    Unreal import status and fingerprint. Read-only.
    """
    return _dispatch("list_assets", category=category)
