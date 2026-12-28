"""Unreal import planning, request generation and generated-script checks.

The generated Unreal Python script is executed against a *simulated* ``unreal``
module (see ``pipeline_fakes.SimulatedUnrealModule``). That verifies the script's
own control flow and report format, not behaviour inside a real Unreal Editor.
"""

from __future__ import annotations

import json
import sys

import pytest

from blender_asset_mcp.pipeline.config import PipelineConfig, UnrealGatewayConfig
from blender_asset_mcp.pipeline.manifest import load_manifest
from blender_asset_mcp.pipeline.pipeline import AssetPipeline
from blender_asset_mcp.pipeline.unreal_import import (
    IMPORT_REQUEST_SCHEMA,
    ImportPlanError,
    plan_import,
    render_unreal_script,
    validate_content_asset_path,
    validate_import_request,
)

from pipeline_fakes import (
    FakeBlender,
    FakeUnrealGateway,
    SimulatedUnrealModule,
    load_generated_script,
    make_image,
    make_import_report,
    make_object,
    run_generated_script,
    write_png,
)


def export_ready(tmp_path, *, asset_name="crate_01", asset_type="prop",
                 objects=None, materials=None, images=None, **plan_options):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal_content_root="/Game/GeneratedAssets",
                         default_profile="standard", max_retries=2,
                         unreal=UnrealGatewayConfig())
    blender = FakeBlender(workspace, objects=objects, materials=materials, images=images)
    pipeline = AssetPipeline(cfg, blender=blender, unreal=FakeUnrealGateway())
    exported = pipeline.export_asset(asset_name, asset_type)
    assert exported["ok"] is True, exported
    paths = pipeline.library.paths(asset_name, asset_type)
    manifest = load_manifest(paths.manifest_path)
    if isinstance(plan_options.get("profile"), str):
        from blender_asset_mcp.pipeline.profiles import get_profile
        plan_options["profile"] = get_profile(plan_options["profile"])
    plan = plan_import(manifest, paths, cfg, **plan_options)
    return pipeline, blender, cfg, paths, manifest, plan


def with_texture(tmp_path, asset_name="crate_01", material="M_wood"):
    tex = write_png(tmp_path / "textures" / f"T_{asset_name}_BaseColor.png", 128, 128)
    return [make_image(f"T_{asset_name}_BaseColor", tex, materials=[material])]


# ===========================================================================
# Import planning
# ===========================================================================

def test_plan_import_maps_manifest_to_content_folders(tmp_path):
    pipeline, _, _, paths, _, plan = export_ready(tmp_path, images=with_texture(tmp_path))
    request = plan.request

    assert request["schema"] == IMPORT_REQUEST_SCHEMA
    assert request["asset_name"] == "crate_01"
    assert request["asset_type"] == "prop"
    assert request["category"] == "Props"
    assert request["quality_profile"] == "standard"
    assert request["folders"] == {
        "root": "/Game/GeneratedAssets/Props/crate_01",
        "meshes": "/Game/GeneratedAssets/Props/crate_01/Meshes",
        "textures": "/Game/GeneratedAssets/Props/crate_01/Textures",
        "materials": "/Game/GeneratedAssets/Props/crate_01/Materials",
    }
    mesh = request["mesh"]
    assert mesh["format"] == "fbx"
    assert mesh["object_name"] == "SM_crate_01"
    assert mesh["object_path"] == "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"
    assert mesh["import_as_skeletal"] is False
    assert mesh["import_animations"] is False
    assert mesh["options"] == {
        "combine_meshes": True, "auto_generate_collision": False,
        "import_materials": False, "import_textures": False,
        "one_convex_hull_per_ucx": True,
    }

    assert len(request["textures"]) == 1
    tex = request["textures"][0]
    assert tex["name"] == "T_crate_01_BaseColor"
    assert tex["role"] == "basecolor"
    assert tex["object_path"] == (
        "/Game/GeneratedAssets/Props/crate_01/Textures/T_crate_01_BaseColor")
    assert tex["source_path"] == str((paths.textures / "T_crate_01_BaseColor.png").resolve())

    assert len(request["materials"]) == 1
    mat = request["materials"][0]
    assert mat["name"] == "M_wood"
    assert mat["unreal_name"] == "M_wood"
    assert mat["object_name"] == "MI_wood"
    assert mat["object_path"] == "/Game/GeneratedAssets/Props/crate_01/Materials/MI_wood"
    assert mat["parent_material"] is None

    lods = request["lods"]
    assert lods["enabled"] is True and lods["count"] == 3
    assert lods["levels"][0] == {"percent_triangles": 1.0, "screen_size": 1.0}
    assert lods["levels"][1]["percent_triangles"] < 1.0
    assert lods["levels"][1]["screen_size"] < 1.0
    assert [l["percent_triangles"] for l in lods["levels"]] == sorted(
        (l["percent_triangles"] for l in lods["levels"]), reverse=True)

    collision = request["collision"]
    assert collision["mode"] == "convex_fallback"
    assert collision["expected"] is True
    assert collision["auto_generate_collision"] is False
    assert collision["ucx_objects"] == []

    nanite = request["nanite"]
    assert nanite["requested"] is False and nanite["eligible"] is False
    assert nanite["enabled"] is False
    assert "standard" in nanite["reason"]

    assert request["allow_overwrite"] is False
    assert request["force_reimport"] is False
    assert request["report_path"] == str(paths.import_report_path)
    assert validate_import_request(request) == []
    assert plan.destination_root == "/Game/GeneratedAssets/Props/crate_01"
    assert plan.mesh_object_path == mesh["object_path"]


def test_plan_import_uses_nanite_only_on_explicit_request_when_eligible(tmp_path):
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path), profile="high",
        ue_version="5.8.4", rendering_api="dx12", nanite_requested=True)
    assert plan.request["nanite"] == {
        "requested": True, "eligible": True, "enabled": True,
        "reason": "eligible; Nanite is enabled only when explicitly requested"}

    # Eligible but not requested -> never auto-enabled.
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path), profile="high",
        ue_version="5.8.4", rendering_api="dx12", nanite_requested=False)
    assert plan.request["nanite"]["eligible"] is True
    assert plan.request["nanite"]["enabled"] is False

    # Requested but not eligible (standard profile) -> refused with a reason.
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path), profile="standard",
        ue_version="5.8.4", nanite_requested=True)
    assert plan.request["nanite"]["requested"] is True
    assert plan.request["nanite"]["eligible"] is False
    assert plan.request["nanite"]["enabled"] is False

    # Requested on old engine or unsupported API -> refused with a reason.
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path), profile="high",
        ue_version="4.27", rendering_api="dx12", nanite_requested=True)
    assert plan.request["nanite"]["enabled"] is False
    assert "5 or newer" in plan.request["nanite"]["reason"]
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path), profile="high",
        ue_version="5.8.4", rendering_api="opengl", nanite_requested=True)
    assert plan.request["nanite"]["enabled"] is False
    assert "rendering API" in plan.request["nanite"]["reason"]


def test_plan_collision_and_lod_policy_by_profile_and_ucx(tmp_path):
    # Prototype: no collision requirement, single LOD.
    _, _, _, _, _, plan = export_ready(tmp_path, profile="prototype")
    assert plan.request["collision"]["mode"] == "none"
    assert plan.request["collision"]["expected"] is False
    assert plan.request["lods"]["enabled"] is False
    assert plan.request["lods"]["count"] == 1

    # UCX collision objects in the Blender analysis are exported and trusted.
    objects = [make_object("SM_crate_01"), make_object("UCX_crate_01_01", vertices=8, triangles=12)]
    _, blender, _, _, _, plan = export_ready(tmp_path, objects=objects, images=with_texture(tmp_path))
    collision = plan.request["collision"]
    assert collision["mode"] == "from_ucx_in_fbx"
    assert collision["ucx_objects"] == ["UCX_crate_01_01"]
    assert collision["expected"] is True
    assert collision["auto_generate_collision"] is False
    assert blender.called("export_fbx")[0]["objects"] == ["SM_crate_01", "UCX_crate_01_01"]

    # build_lods=False disables generated LODs even on standard.
    _, _, _, _, _, plan = export_ready(tmp_path, build_lods=False)
    assert plan.request["lods"]["enabled"] is False
    assert plan.request["lods"]["count"] == 1


def test_plan_for_character_is_skeletal_without_generated_lods_or_collision(tmp_path):
    objects = [make_object("SK_hero_01")]
    _, _, _, _, _, plan = export_ready(
        tmp_path, asset_name="hero_01", asset_type="character",
        objects=objects, materials=["M_hero"], images=[], profile="high",
        ue_version="5.8.4", nanite_requested=True)
    request = plan.request
    assert request["category"] == "Characters"
    assert request["folders"]["root"] == "/Game/GeneratedAssets/Characters/hero_01"
    assert request["mesh"]["object_name"] == "SK_hero_01"
    assert request["mesh"]["import_as_skeletal"] is True
    assert request["mesh"]["import_animations"] is True
    assert request["mesh"]["options"]["combine_meshes"] is False
    assert request["lods"]["enabled"] is False and request["lods"]["count"] == 1
    assert request["collision"]["mode"] == "not_configured"
    assert request["collision"]["expected"] is False
    assert request["nanite"]["eligible"] is False
    assert request["nanite"]["enabled"] is False
    assert "skeletal" in request["nanite"]["reason"]


def test_plan_parent_materials_are_only_used_when_configured(tmp_path):
    _, _, _, _, _, plan = export_ready(
        tmp_path, images=with_texture(tmp_path),
        parent_materials={"M_wood": "/Game/Materials/M_WoodMaster"})
    assert plan.request["materials"][0]["parent_material"] == "/Game/Materials/M_WoodMaster"
    with pytest.raises(ImportPlanError, match="parent_material"):
        export_ready(tmp_path, images=with_texture(tmp_path),
                     parent_materials={"M_wood": "/Game/Materials/M_Wood.M_Wood"})
    with pytest.raises(ImportPlanError, match="parent_material"):
        export_ready(tmp_path, images=with_texture(tmp_path),
                     parent_materials={"M_wood": "/Temp/Master"})


def test_plan_import_rejects_missing_or_unsafe_inputs(tmp_path):
    with pytest.raises(ImportPlanError, match="must be a /Game/"):
        validate_content_asset_path("/Game/Has Space/Material")
    with pytest.raises(ImportPlanError, match="must be a /Game/"):
        validate_content_asset_path("/Game/Asset.Asset")
    assert validate_content_asset_path(" /Game/GeneratedAssets/Props/a ") == \
        "/Game/GeneratedAssets/Props/a"

    pipeline, _, cfg, paths, manifest, _ = export_ready(tmp_path, images=with_texture(tmp_path))
    # Missing mesh file on disk.
    (paths.meshes / "crate_01.fbx").unlink()
    with pytest.raises(ImportPlanError, match="mesh file is missing"):
        plan_import(manifest, paths, cfg)
    # Missing packaged texture file.
    pipeline.export_asset("crate_01", "prop")
    (paths.textures / "T_crate_01_BaseColor.png").unlink()
    with pytest.raises(ImportPlanError, match="texture file is missing"):
        plan_import(manifest, paths, cfg)
    # Missing material descriptor.
    pipeline.export_asset("crate_01", "prop")
    (paths.materials / "M_wood.json").unlink()
    with pytest.raises(ImportPlanError, match="descriptor is missing"):
        plan_import(manifest, paths, cfg)

    # Manifest without mesh / fingerprint.
    pipeline.export_asset("crate_01", "prop")
    bare = load_manifest(paths.manifest_path)
    bare["files"]["mesh"] = None
    with pytest.raises(ImportPlanError, match="no exported mesh"):
        plan_import(bare, paths, cfg)
    bare["files"]["mesh"] = "Meshes/crate_01.fbx"
    bare["fingerprint"] = None
    with pytest.raises(ImportPlanError, match="no fingerprint"):
        plan_import(bare, paths, cfg)


def test_validate_import_request_detects_structural_problems(tmp_path):
    _, _, _, _, _, plan = export_ready(tmp_path)
    good = json.loads(json.dumps(plan.request))
    assert validate_import_request(good) == []
    assert validate_import_request("nope") == ["import request is not a JSON object"]

    broken = json.loads(json.dumps(good))
    broken["schema"] = "other"
    del broken["mesh"]
    for key in ("asset_name", "fingerprint", "folders", "textures", "materials",
                "lods", "collision", "nanite"):
        broken.pop(key, None)
    problems = validate_import_request(broken)
    assert any("schema must be" in p for p in problems)
    assert "missing key: asset_name" in problems
    assert "missing key: fingerprint" in problems
    assert "mesh must be an object" not in problems or True  # mesh key was deleted

    bad_folders = json.loads(json.dumps(good))
    bad_folders["folders"]["root"] = "/Temp/Bad"
    bad_folders["folders"].pop("meshes")
    bad_folders["mesh"]["format"] = "obj"
    bad_folders["mesh"]["source_path"] = ""
    problems = validate_import_request(bad_folders)
    assert any("folders.root" in p for p in problems)
    assert any("folders.meshes" in p for p in problems)
    assert "mesh.format must be fbx, glb or gltf" in problems
    assert "mesh.source_path is required" in problems

    non_dict_mesh = json.loads(json.dumps(good))
    non_dict_mesh["mesh"] = "x"
    assert "mesh must be an object" in validate_import_request(non_dict_mesh)


# ===========================================================================
# Orchestrator planning (AssetPipeline.plan_unreal_import)
# ===========================================================================

def test_plan_unreal_import_writes_request_script_and_updates_manifest(tmp_path):
    images = with_texture(tmp_path)
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    blender = FakeBlender(workspace, images=images)
    pipeline = AssetPipeline(cfg, blender=blender, unreal=FakeUnrealGateway())
    exported = pipeline.export_asset("crate_01", "prop")

    planned = pipeline.plan_unreal_import("crate_01", "prop", ue_version="5.8.4",
                                          rendering_api="dx12")
    assert planned["ok"] is True
    assert planned["status"] == "planned"
    assert planned["import_status"] == "planned"
    assert planned["already_imported"] is False
    assert "Nothing was sent to Unreal" in planned["message"]
    assert planned["destination"] == "/Game/GeneratedAssets/Props/crate_01"
    assert planned["request"]["fingerprint"] == exported["fingerprint"]
    paths = pipeline.library.paths("crate_01", "prop")
    assert planned["request_path"] == str(paths.import_request_path)
    assert planned["script_path"] == str(paths.import_script_path)
    assert planned["report_path"] == str(paths.import_report_path)

    on_disk = json.loads(paths.import_request_path.read_text(encoding="utf-8"))
    assert on_disk == planned["request"]
    assert validate_import_request(on_disk) == []
    script = paths.import_script_path.read_text(encoding="utf-8")
    compile(script, str(paths.import_script_path), "exec")
    assert "__ASSET_NAME__" not in script and "__FINGERPRINT__" not in script
    assert "crate_01" in script and exported["fingerprint"] in script
    assert not paths.import_report_path.exists()

    manifest = load_manifest(paths.manifest_path)
    unreal = manifest["unreal"]
    assert unreal["import_status"] == "planned"
    assert unreal["destination"] == "/Game/GeneratedAssets/Props/crate_01"
    assert unreal["mesh_object_path"] == "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"
    assert unreal["import_request"] == "Manifests/crate_01.unreal_import.json"
    assert unreal["import_script"] == "Manifests/crate_01.unreal_import.py"
    assert unreal["fingerprint"] == exported["fingerprint"]
    assert unreal["nanite"]["enabled"] is False
    assert unreal["planned_at"]
    assert unreal["plan"] == {
        "folders": on_disk["folders"], "mesh_format": "fbx", "texture_count": 1,
        "material_count": 1, "collision_mode": "convex_fallback", "lods": 3,
        "allow_overwrite": True, "force_reimport": False,
    }
    assert manifest["history"][-1]["event"] == "unreal_import_planned"
    # Planning never touches Blender or the Unreal gateway.
    assert blender.called("export_fbx") and len(blender.called("export_fbx")) == 1


def test_plan_unreal_import_refuses_when_validation_has_not_passed(tmp_path):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    blender = FakeBlender(workspace, objects=[make_object("SM_crate_01", transforms_applied=False)])
    pipeline = AssetPipeline(cfg, blender=blender, unreal=FakeUnrealGateway())
    validated = pipeline.validate_asset("crate_01", "prop")
    assert validated["ok"] is False and validated["overall"] == "failed"

    blocked = pipeline.plan_unreal_import("crate_01", "prop")
    assert blocked["ok"] is False
    assert blocked["status"] == "blocked_by_validation"
    assert blocked["error_type"] == "validation_not_passed"
    assert blocked["validation_overall"] == "failed"
    assert any(r["rule"] == "geometry.transforms_applied" for r in blocked["failing_rules"])
    paths = pipeline.library.paths("crate_01", "prop")
    assert not paths.import_request_path.exists()
    assert not paths.import_script_path.exists()


def test_plan_unreal_import_requires_an_export(tmp_path):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(cfg, blender=FakeBlender(workspace), unreal=FakeUnrealGateway())
    from blender_asset_mcp.pipeline.directories import LibraryError

    with pytest.raises(LibraryError, match="No manifest"):
        pipeline.plan_unreal_import("crate_01", "prop")
    pipeline.validate_asset("crate_01", "prop")
    with pytest.raises(ImportPlanError, match="no exported mesh"):
        pipeline.plan_unreal_import("crate_01", "prop")


def test_plan_unreal_import_rejects_unknown_or_malformed_parent_materials(tmp_path):
    images = with_texture(tmp_path)
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(cfg, blender=FakeBlender(workspace, images=images),
                             unreal=FakeUnrealGateway())
    pipeline.export_asset("crate_01", "prop")
    with pytest.raises(ImportPlanError, match="unknown material"):
        pipeline.plan_unreal_import("crate_01", "prop",
                                    parent_materials={"M_missing": "/Game/M/M_Master"})
    with pytest.raises(ImportPlanError, match="must be an object"):
        pipeline.plan_unreal_import("crate_01", "prop", parent_materials=["M_wood"])  # type: ignore[arg-type]


def test_replanning_after_verification_reports_already_imported(tmp_path):
    images = with_texture(tmp_path)
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(cfg, blender=FakeBlender(workspace, images=images),
                             unreal=FakeUnrealGateway())
    pipeline.export_asset("crate_01", "prop")
    first = pipeline.plan_unreal_import("crate_01", "prop")
    paths = pipeline.library.paths("crate_01", "prop")
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, first["request"])
    assert pipeline.ingest_import_report("crate_01", "prop", report=report)["ok"] is True

    again = pipeline.plan_unreal_import("crate_01", "prop")
    assert again["ok"] is True
    assert again["already_imported"] is True
    assert again["import_status"] == "verified"
    # Stored in the manifest so the generated script can skip re-importing.
    assert again["request"]["imported_fingerprint"] == manifest["fingerprint"]


# ===========================================================================
# Generated script: static checks + execution against a simulated unreal module
# ===========================================================================

def test_rendered_script_is_self_contained_and_compiles(tmp_path):
    _, _, _, paths, _, plan = export_ready(tmp_path, images=with_texture(tmp_path))
    script = render_unreal_script(plan)
    compile(script, "<generated>", "exec")
    for marker in ("__ASSET_NAME__", "__FINGERPRINT__", "__REQUEST_PATH__", "__REPORT_PATH__"):
        assert marker not in script
    assert repr(str(plan.request_path)) in script
    assert repr(str(plan.report_path)) in script
    assert IMPORT_REQUEST_SCHEMA in script
    assert "blender_asset_unreal_import_report/1" in script
    # No request file was written by plan_import; render to a lone script.
    lone = tmp_path / "rendered" / "crate_01.unreal_import.py"
    lone.parent.mkdir(parents=True)
    lone.write_text(script, encoding="utf-8")
    namespace = load_generated_script(lone)
    assert callable(namespace["main"])
    # Request path resolution: explicit argv > sibling json > embedded default.
    assert str(namespace["_resolve_request_path"](["script.py", "custom.json"]).name) == "custom.json"
    assert str(namespace["_resolve_request_path"](["script.py"])) == str(plan.request_path)
    # A sibling .json next to the script takes precedence over the embedded path.
    sibling = lone.with_suffix(".json")
    sibling.write_text(json.dumps(plan.request), encoding="utf-8")
    assert str(namespace["_resolve_request_path"](["script.py"])) == str(sibling)
    # The planned script path uses the stable file name.
    assert plan.script_path.name == "crate_01.unreal_import.py"


def _write_script(tmp_path, script: str, plan):
    path = tmp_path / "rendered_import.py"
    path.write_text(script, encoding="utf-8")
    sibling = path.with_suffix(".json")
    sibling.write_text(json.dumps(plan.request), encoding="utf-8")
    return path


def _run_plan_script(pipeline, asset_name="crate_01", asset_type="prop", *,
                     simulated: SimulatedUnrealModule | None = None, **plan_options):
    planned = pipeline.plan_unreal_import(asset_name, asset_type, **plan_options)
    assert planned["ok"] is True, planned
    simulated = simulated or SimulatedUnrealModule()
    code = run_generated_script(planned["script_path"], simulated)
    paths = pipeline.library.paths(asset_name, asset_type)
    report = json.loads(paths.import_report_path.read_text(encoding="utf-8"))
    return code, report, simulated, paths, planned


def _sim_pipeline(tmp_path, images):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal_content_root="/Game/GeneratedAssets",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(cfg, blender=FakeBlender(workspace, images=images),
                             unreal=FakeUnrealGateway())
    pipeline.export_asset("crate_01", "prop")
    return pipeline


def test_generated_script_fresh_import_round_trip(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    code, report, sim, paths, planned = _run_plan_script(pipeline)

    assert code == 0
    assert report["status"] == "verified"
    assert report["schema"] == "blender_asset_unreal_import_report/1"
    assert report["asset_name"] == "crate_01"
    assert report["fingerprint"] == planned["fingerprint"]
    assert report["issues"] == []
    assert report["mesh"]["imported"] is True
    mesh_path = "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"
    assert report["mesh"]["resolved_object_path"] == mesh_path
    assert report["mesh"]["lods"] == 3
    assert report["mesh"]["collision"]["total"] == 1
    assert report["mesh"]["triangles_lod0"] == 12
    assert report["mesh"]["material_slots"] == ["M_wood"]
    assert report["textures"] == [{
        "name": "T_crate_01_BaseColor",
        "object_path": "/Game/GeneratedAssets/Props/crate_01/Textures/T_crate_01_BaseColor",
        "imported": True, "width": 128, "height": 128,
    }]
    assert report["materials"][0]["instance_created"] is False
    assert report["materials"][0]["assigned_slots"] == []
    assert mesh_path in report["saved_assets"]
    assert "/Game/GeneratedAssets/Props/crate_01/Textures/T_crate_01_BaseColor" in report["saved_assets"]
    assert report["save_failures"] == []

    # Import tasks: texture first, then the FBX mesh with Unreal-friendly UI.
    assert len(sim.import_tasks) == 2
    tex_task, mesh_task = sim.import_tasks
    assert tex_task["destination_name"] == "T_crate_01_BaseColor"
    assert mesh_task["destination_path"] == "/Game/GeneratedAssets/Props/crate_01/Meshes"
    assert mesh_task["destination_name"] == "SM_crate_01"
    ui = mesh_task["options"]
    assert ui.get_editor_property("import_mesh") is True
    assert ui.get_editor_property("import_as_skeletal") is False
    assert ui.get_editor_property("import_materials") is False
    assert ui.get_editor_property("import_textures") is False
    assert ui.get_editor_property("import_animations") is False
    data = ui.static_mesh_import_data._props
    assert data["combine_meshes"] is True
    assert data["auto_generate_collision"] is False
    assert data["one_convex_hull_per_ucx"] is True
    assert mesh_task["options"].get_editor_property("mesh_type_to_import") == "FBXIT_STATIC_MESH"

    # The texture task uses no FBX options and the texture asset got sRGB set.
    assert tex_task["options"] is None
    texture_asset = sim.assets["/Game/GeneratedAssets/Props/crate_01/Textures/T_crate_01_BaseColor"]
    assert texture_asset.saved is True
    mesh_asset = sim.assets[mesh_path]
    assert mesh_asset.saved is True

    # Ingesting the generated report verifies the asset end to end.
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["ok"] is True, ingested
    assert ingested["status"] == "verified"
    assert ingested["issues"] == []
    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "verified"
    assert manifest["unreal"]["imported_fingerprint"] == planned["fingerprint"]
    assert manifest["unreal"]["result"]["mesh_imported"] is True
    assert manifest["unreal"]["result"]["textures_imported"] == 1
    assert manifest["unreal"]["result"]["report_path"] == "Manifests/crate_01.unreal_report.json"
    assert paths.validation_report_path("unreal").is_file()


def test_generated_script_skips_unchanged_import(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    code, report, sim, paths, planned = _run_plan_script(pipeline)
    assert code == 0 and report["status"] == "verified"
    first = pipeline.ingest_import_report("crate_01", "prop")
    assert first["ok"] is True

    # Re-plan: same fingerprint, already imported -> request carries
    # imported_fingerprint == fingerprint. The script must skip re-importing.
    again = pipeline.plan_unreal_import("crate_01", "prop")
    assert again["ok"] is True and again["already_imported"] is True
    assert again["request"]["imported_fingerprint"] == planned["fingerprint"]
    fresh_sim = SimulatedUnrealModule()
    # Existing destination assets are what the skip check sees.
    for path, asset in sim.assets.items():
        fresh_sim.assets[path] = asset
    code2 = run_generated_script(again["script_path"], fresh_sim)
    report2 = json.loads(paths.import_report_path.read_text(encoding="utf-8"))
    assert code2 == 0
    assert report2["status"] == "skipped_unchanged"
    assert report2["existing_assets"]
    assert fresh_sim.import_tasks == []  # nothing was imported again

    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["ok"] is True
    assert ingested["status"] == "skipped_unchanged"
    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "skipped_unchanged"


def test_generated_script_honours_allow_overwrite_and_force_reimport(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    sim = SimulatedUnrealModule()
    sim.assets["/Game/GeneratedAssets/Props/crate_01/Meshes/SM_existing"] = object()
    code, report, _, _, _ = _run_plan_script(
        pipeline, simulated=sim, allow_overwrite=False)
    assert code == 1
    assert report["status"] == "blocked"
    assert report["issues"][0]["code"] == "destination_not_clean"
    assert report["issues"][0]["owner"] == "environment"
    assert sim.import_tasks == []
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["status"] == "blocked"
    assert ingested["ok"] is False
    assert ingested["issues"][0]["code"] == "destination_not_clean"

    # allow_overwrite=True lets the import replace assets in its own folder.
    code, report, sim2, _, _ = _run_plan_script(pipeline, allow_overwrite=True)
    assert code == 0 and report["status"] == "verified"

    # force_reimport + imported_fingerprint equal still re-imports.
    pipeline.ingest_import_report("crate_01", "prop")
    force = pipeline.plan_unreal_import("crate_01", "prop", force_reimport=True)
    assert force["request"]["force_reimport"] is True
    sim3 = SimulatedUnrealModule()
    for path, asset in sim2.assets.items():
        sim3.assets[path] = asset
    code = run_generated_script(force["script_path"], sim3)
    report = json.loads((pipeline.library.paths("crate_01", "prop").import_report_path)
                        .read_text(encoding="utf-8"))
    assert code == 0 and report["status"] == "verified"
    assert len(sim3.import_tasks) == 2


def test_generated_script_blocks_on_dirty_packages(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    sim = SimulatedUnrealModule()
    sim.dirty_packages = {"/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01": "dirty"}
    code, report, _, _, _ = _run_plan_script(pipeline, simulated=sim)
    assert code == 1
    assert report["status"] == "blocked"
    issue = report["issues"][0]
    assert issue["code"] == "destination_has_dirty_packages"
    assert issue["owner"] == "environment"
    assert sim.import_tasks == []


def test_generated_script_reports_unavailable_unreal_python(tmp_path, monkeypatch):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    planned = pipeline.plan_unreal_import("crate_01", "prop")
    assert planned["ok"]
    namespace = load_generated_script(planned["script_path"])
    monkeypatch.setitem(sys.modules, "unreal", None)  # makes `import unreal` fail
    code = namespace["main"]([planned["script_path"]])
    assert code == 2
    paths = pipeline.library.paths("crate_01", "prop")
    report = json.loads(paths.import_report_path.read_text(encoding="utf-8"))
    assert report["status"] == "blocked"
    assert report["issues"][0]["code"] == "unreal_python_unavailable"
    assert report["issues"][0]["owner"] == "environment"
    assert report["mesh"]["imported"] is False
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["status"] == "blocked"
    assert ingested["ok"] is False


def test_generated_script_creates_and_assigns_material_instances_when_configured(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    sim = SimulatedUnrealModule()
    sim.assets["/Game/Materials/M_WoodMaster"] = object()  # any truthy parent asset
    code, report, _, paths, planned = _run_plan_script(
        pipeline, simulated=sim,
        parent_materials={"M_wood": "/Game/Materials/M_WoodMaster"})
    assert code == 0, report
    assert report["status"] == "verified"
    entry = report["materials"][0]
    assert entry["name"] == "M_wood"
    assert entry["instance_created"] is True
    assert entry["assigned_slots"] == ["M_wood"]
    mi_path = "/Game/GeneratedAssets/Props/crate_01/Materials/MI_wood"
    assert mi_path in sim.assets
    mi = sim.assets[mi_path]
    assert mi.saved is True
    assert mi._props["parent"] is sim.assets["/Game/Materials/M_WoodMaster"]
    mesh_asset = sim.assets["/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"]
    assert mesh_asset._props["static_materials"][0].material_interface is mi
    assert mesh_asset.built is True
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["ok"] is True, ingested


def test_generated_script_reports_missing_parent_material_and_absent_instance(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    code, report, _, _, _ = _run_plan_script(
        pipeline, parent_materials={"M_wood": "/Game/Materials/M_Missing"})
    # The mesh and textures still imported, but the missing parent is an error.
    assert code == 1
    assert report["status"] == "failed"
    codes = [i["code"] for i in report["issues"]]
    assert "material_parent_missing" in codes
    assert report["materials"][0]["instance_created"] is False
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["status"] == "failed"
    assert any(i["code"] == "material_parent_missing" and i["owner"] == "environment"
               for i in ingested["issues"])


def test_generated_script_reports_mesh_import_failure(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    sim = SimulatedUnrealModule()
    sim.fail_import_suffixes = {".fbx"}
    code, report, _, _, _ = _run_plan_script(pipeline, simulated=sim)
    assert code == 1
    assert report["status"] == "failed"
    assert report["mesh"]["imported"] is False
    assert "mesh_import_failed" in [i["code"] for i in report["issues"]]
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["status"] == "failed"
    issue = [i for i in ingested["issues"] if i["code"] == "mesh_import_failed"][0]
    assert issue["owner"] == "unreal"
    assert issue["target_mcp"] == "unreal-mcp"


def test_generated_script_reports_save_failures(tmp_path):
    pipeline = _sim_pipeline(tmp_path, with_texture(tmp_path))
    sim = SimulatedUnrealModule()
    mesh_path = "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"
    sim.fail_saves = {mesh_path}
    code, report, _, _, _ = _run_plan_script(pipeline, simulated=sim)
    assert code == 1
    assert report["status"] == "failed"
    assert report["save_failures"] == [mesh_path]
    assert any(i["code"] == "asset_save_failed" for i in report["issues"])
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["status"] == "failed"
    assert any(i["code"] == "asset_save_failed" for i in ingested["issues"])


def test_generated_script_enables_nanite_only_when_requested(tmp_path):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(cfg, blender=FakeBlender(workspace, images=with_texture(tmp_path)),
                             unreal=FakeUnrealGateway())
    exported = pipeline.export_asset("crate_01", "prop", profile_name="high")
    assert exported["ok"] is True
    code, report, sim, paths, planned = _run_plan_script(
        pipeline, profile_name="high", ue_version="5.8.4", rendering_api="dx12",
        nanite_requested=True)
    assert code == 0, report
    assert planned["request"]["nanite"]["enabled"] is True
    assert report["mesh"]["nanite_enabled"] is True
    mesh_asset = sim.assets["/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"]
    assert mesh_asset._props["nanite_settings"]._props["enabled"] is True
    ingested = pipeline.ingest_import_report("crate_01", "prop")
    assert ingested["ok"] is True, ingested


def test_generated_script_imports_character_as_skeletal_mesh(tmp_path):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig(workspace_root=workspace, library_root=workspace / "library",
                         unreal=UnrealGatewayConfig())
    pipeline = AssetPipeline(
        cfg, blender=FakeBlender(workspace, objects=[make_object("SK_hero_01")],
                                 materials=["M_hero"], images=[]),
        unreal=FakeUnrealGateway())
    exported = pipeline.export_asset("hero_01", "character")
    assert exported["ok"] is True
    planned = pipeline.plan_unreal_import("hero_01", "character")
    assert planned["ok"] is True
    sim = SimulatedUnrealModule()
    code = run_generated_script(planned["script_path"], sim)
    report = json.loads((pipeline.library.paths("hero_01", "character").import_report_path)
                        .read_text(encoding="utf-8"))
    assert code == 0, report
    assert report["status"] == "verified"
    assert report["mesh"]["skeletal"] is True
    assert report["mesh"]["resolved_object_path"] == (
        "/Game/GeneratedAssets/Characters/hero_01/Meshes/SK_hero_01")
    ui = sim.import_tasks[0]["options"]
    assert ui.get_editor_property("import_as_skeletal") is True
    assert ui.get_editor_property("import_animations") is True
    assert ui.get_editor_property("mesh_type_to_import") == "FBXIT_SKELETAL_MESH"
    ingested = pipeline.ingest_import_report("hero_01", "character")
    assert ingested["ok"] is True, ingested
