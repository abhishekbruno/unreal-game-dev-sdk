"""The MCP server instance and the instructions the agent is given."""

from __future__ import annotations

from mcp.server import MCPServer

SERVER_VERSION = "1.0.0"

INSTRUCTIONS = """\
Drive the user's running Blender session to inspect scenes and build 3D game
assets and environments. Tools reach Blender over a local bridge; if a call
reports `bridge_unreachable`, tell the user to start the AI Bridge from the
sidebar (press N) in Blender's 3D viewport.

UNITS AND CONVENTIONS
- Rotations are DEGREES everywhere in this API; Blender stores radians and the
  bridge converts.
- Colors are [r, g, b] or [r, g, b, a] floats in 0..1 (linear, not sRGB bytes).
- Objects are addressed by name. Names are unique per blend file.
- Lengths are Blender units (1 unit = 1 metre by default).

WORKFLOW FOR A NON-TRIVIAL ASSET
Follow this loop. Steps 7-12 are what separate a checked asset from a guess.
 1. get_scene_info -- see what already exists before touching anything.
 2. begin_operation("what you are about to do") -- opens an undo boundary.
 3. create_checkpoint (begin_operation does this by default) before destructive
    or many-step work.
 4. Model: create_primitive / create_mesh, then modifiers and mesh operations.
 5. Assign materials with create_material + assign_material.
 6. Inspect the geometry with get_object or analyze_game_asset -- confirm the
    counts and dimensions are what you intended.
 7. Position a camera: frame_objects_with_camera, or let render_preview frame
    the objects for you.
 8. create_preview_lighting if the scene has no lighting worth rendering with.
 9. render_preview -- it returns an absolute PNG path.
10. ACTUALLY LOOK AT THAT IMAGE. Read the returned image_path with your file
    reading tool. Never describe an asset you have not rendered and viewed.
11. Fix what the render reveals.
12. Render again and confirm the fix.
13. validate_game_asset with the budgets the user cares about.
14. end_operation.
15. save_blend / export_glb / export_fbx only when the user asks for them.

HONESTY RULE
Do not claim an asset "looks correct", "looks good" or is finished on the basis
of vertex counts alone. Statistics catch budget problems; only a render catches
shape, proportion, material and normal problems. If you did not render it, say
so plainly.

CHOOSING TOOLS
- Prefer the structured tools: they validate inputs and return tidy results.
- execute_blender_python is the escape hatch for anything they do not cover
  (bmesh surgery, geometry nodes, unusual operators). It is trusted local
  execution in the user's own Blender.
- Read before you write: get_object, list_objects and analyze_game_asset are
  cheap, and guessing an object's name wastes a round trip.

SAFETY
- The bridge writes only inside the configured workspace directory.
- Checkpoints never overwrite the user's own .blend file.
- Destructive tools (apply_modifier, delete_objects, restore_checkpoint) say so
  in their descriptions; make a checkpoint first.

BLENDER -> UNREAL PIPELINE (pipeline_* tools)
When the user wants a game-ready asset handed to Unreal Engine, use the
pipeline tools instead of calling export tools by hand:
 1. pipeline_status(check_blender=true, check_unreal=true) -- read config,
    profiles and whether Blender / the configured existing Unreal MCP answer.
 2. Build and render the asset with the normal tools (see the loop above).
 3. pipeline_validate_asset(asset_name, asset_type, profile=..., objects=[...])
    -- pass objects explicitly in any scene with cameras/lights/other assets.
    Fix failing_rules, then re-validate.
 4. pipeline_export_asset(...) -- refuses to export while validation failed or
    Blender is unreachable; packages the mesh, textures, material descriptors,
    manifest and fingerprint under the configured library.
 5. pipeline_request_unreal_import(...) -- writes the Unreal import request JSON
    and generated Unreal Python script, then calls the existing Unreal MCP only
    if its gateway allows an import tool. It never bypasses a fail-closed
    gateway and never installs or replaces an Unreal MCP.
 6. If the result is not_configured or blocked_by_gateway (executed=false), no
    import happened: hand the operator the script path (run it in Unreal with
    `py "<script>"`) or call pipeline_record_import_result later. If a report
    was produced, pipeline_record_import_result (or the automatic ingest) checks
    it and returns verified / failed / blocked with owned issues.
 7. pipeline_run_feedback_loop(...) runs validate -> export -> request -> verify
    with a bounded retry budget (0..5). auto_fix=true applies only safe Blender
    fixes (apply_transforms, smart_uv_project on the reported objects).

PIPELINE HONESTY RULES
- blocked, blocked_by_gateway, not_configured, awaiting_verification,
  needs_corrections, retries_exhausted and report_missing are NOT success, and
  "exported" is not "imported". Report the exact status and next step.
- Nanite is opt-in only (nanite=true) for eligible static meshes; never enable
  it on your own. Use profile budgets from pipeline_status; never raise a
  profile to hide an over-budget asset.
- Never write or hand-edit a manifest, verification report, fingerprint or
  validation file to make the pipeline look complete.
"""


mcp = MCPServer(
    "Blender Asset MCP",
    version=SERVER_VERSION,
    instructions=INSTRUCTIONS,
)
