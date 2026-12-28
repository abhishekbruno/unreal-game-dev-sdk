"""Export pipeline tests using the fake Blender gateway (no Blender needed)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from blender_asset_mcp.pipeline.config import PipelineConfig, UnrealGatewayConfig
from blender_asset_mcp.pipeline.directories import LibraryError
from blender_asset_mcp.pipeline.export_pipeline import (
    ExportFormatError,
    normalize_export_format,
)
from blender_asset_mcp.pipeline.manifest import load_manifest
from blender_asset_mcp.pipeline.pipeline import AssetPipeline

from pipeline_fakes import (
    FakeBlender,
    FakeUnrealGateway,
    make_image,
    make_import_report,
    make_object,
    write_jpeg,
    write_png,
)


def make_pipeline(tmp_path, *, unreal=None, config=None, **fake_kwargs):
    workspace = tmp_path / "ws"
    cfg = config or PipelineConfig(
        workspace_root=workspace, library_root=workspace / "library",
        unreal_content_root="/Game/GeneratedAssets", default_profile="standard",
        max_retries=2, unreal=UnrealGatewayConfig())
    blender = FakeBlender(workspace, **fake_kwargs)
    return AssetPipeline(cfg, blender=blender, unreal=unreal or FakeUnrealGateway()), blender, cfg


def texture_images(tmp_path, names=("T_crate_01_BaseColor",), material="M_wood"):
    out = []
    for name in names:
        path = write_png(tmp_path / "textures" / f"{name}.png", 128, 128)
        out.append(make_image(name, path, materials=[material]))
    return out


# ---------------------------------------------------------------------------
# Happy path: FBX
# ---------------------------------------------------------------------------

def test_export_fbx_packages_mesh_textures_materials_and_manifest(tmp_path):
    images = texture_images(tmp_path)
    pipeline, blender, cfg = make_pipeline(tmp_path, images=images)
    result = pipeline.export_asset("crate_01", "prop", asset_format="fbx")

    assert result["ok"] is True, result
    assert result["status"] == "passed"
    assert result["asset_name"] == "crate_01"
    assert result["category"] == "Props"
    assert result["export_format"] == "fbx"
    assert result["files"]["mesh"] == "Meshes/crate_01.fbx"
    assert len(result["files"]["textures"]) == 1
    tex = result["files"]["textures"][0]
    assert tex["name"] == "T_crate_01_BaseColor"
    assert tex["role"] == "basecolor"
    assert tex["path"] == "Textures/T_crate_01_BaseColor.png"
    assert (tex["width"], tex["height"]) == (128, 128)
    assert tex["format"] == "png"
    assert len(tex["sha256"]) == 64
    assert tex["materials"] == ["M_wood"]
    assert result["files"]["materials"] == [
        {"name": "M_wood", "path": "Materials/M_wood.json", "unreal_name": "M_wood"}]
    assert len(result["fingerprint"]) == 64
    assert result["validation"]["overall"] == "passed"
    assert result["failing_rules"] == []
    assert result["unreal"]["import_status"] == "not_requested"

    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.absolute(result["files"]["mesh"]).read_bytes().startswith(b"Kaydara FBX Binary")
    assert paths.absolute(tex["path"]).is_file()
    assert paths.absolute(result["files"]["materials"][0]["path"]).is_file()
    assert (paths.exports / "crate_01.export.json").is_file()
    assert paths.validation_report_path("blender").is_file()

    saved = load_manifest(paths.manifest_path)
    assert saved["files"] == result["files"]
    assert saved["fingerprint"] == result["fingerprint"]
    assert saved["source"]["blender_version"] == "5.2.2"
    assert saved["source"]["objects"] == ["SM_crate_01"]
    assert saved["source"]["analysis"]["mesh_count"] == 1
    events = [h["event"] for h in saved["history"]]
    assert events == ["export_started", "export_completed"]

    # The FBX export call uses Unreal-friendly options and exports the
    # validated scope explicitly (not whatever happens to be selected later).
    export_calls = blender.called("export_fbx")
    assert len(export_calls) == 1
    params = export_calls[0]
    assert params["objects"] == ["SM_crate_01"]
    assert params["filename"] == "crate_01"
    assert params["apply_modifiers"] is True
    assert params["mesh_smooth_type"] == "FACE"
    assert params["triangulate"] is False
    assert params["export_animations"] is False
    assert params["export_tangents"] is False
    assert params["scale"] == 1.0
    assert (params["axis_forward"], params["axis_up"]) == ("-Z", "Y")
    assert params["path_mode"] == "COPY"
    assert params["embed_textures"] is False
    assert params["selected_only"] is True
    assert params["overwrite"] is True

    # Validation was run before export with the profile's budgets.
    assert len(blender.called("analyze_game_asset")) == 1
    assert blender.called("analyze_game_asset")[0]["include_children"] is True
    assert blender.called("analyze_game_asset")[0]["check_topology"] is True
    validate_params = blender.called("validate_game_asset")[0]
    assert validate_params["max_triangles"] == 25_000
    assert validate_params["require_applied_transforms"] is True
    assert validate_params["forbid_ngons"] is True

    record = json.loads((paths.exports / "crate_01.export.json").read_text(encoding="utf-8"))
    assert record["tool"] == "export_fbx"
    assert record["request"]["axis_forward"] == "-Z"
    assert record["fingerprint"] == result["fingerprint"]
    assert record["response"]["format"] == "FBX"


def test_material_descriptor_records_links_without_inventing_slot_wiring(tmp_path):
    images = texture_images(tmp_path)
    pipeline, _, _ = make_pipeline(tmp_path, images=images)
    pipeline.export_asset("crate_01", "prop")
    descriptor_path = pipeline.library.paths("crate_01", "prop").materials / "M_wood.json"
    descriptor = json.loads(descriptor_path.read_text(encoding="utf-8"))
    assert descriptor["name"] == "M_wood"
    assert descriptor["asset_name"] == "crate_01"
    assert descriptor["source"] == "blender"
    assert descriptor["unreal"] == {
        "suggested_asset_name": "M_wood", "parent_material": None}
    assert descriptor["referenced_textures"] == [{
        "texture": "T_crate_01_BaseColor", "role": "basecolor",
        "path": "Textures/T_crate_01_BaseColor.png"}]
    assert "not inferred" in descriptor["note"]


def test_export_passes_explicit_objects_and_character_animation_defaults(tmp_path):
    pipeline, blender, _ = make_pipeline(
        tmp_path,
        objects=[make_object("SK_hero_01"), make_object("SM_shield")],
        materials=["M_hero"])
    result = pipeline.export_asset("hero_01", "character", objects=["SK_hero_01"])
    assert result["ok"] is True, result
    assert result["category"] == "Characters"
    params = blender.called("export_fbx")[0]
    assert params["objects"] == ["SK_hero_01"]
    assert params["export_animations"] is True
    # The validation payload only covers the requested object.
    analysis = load_manifest(
        pipeline.library.paths("hero_01", "character").manifest_path)["source"]["analysis"]
    assert analysis["scope"] == ["SK_hero_01"]


def test_export_tangents_and_animations_follow_normal_map_and_overrides(tmp_path):
    normal = write_png(tmp_path / "textures" / "T_crate_01_Normal.png", 128, 128)
    images = [make_image("T_crate_01_Normal", normal, materials=["M_wood"])]
    pipeline, blender, _ = make_pipeline(tmp_path, images=images)
    pipeline.export_asset("crate_01", "prop")
    params = blender.called("export_fbx")[0]
    assert params["export_tangents"] is True
    assert params["export_animations"] is False

    pipeline.export_asset("crate_01", "prop", export_tangents=False, export_animations=True)
    params = blender.called("export_fbx")[1]
    assert params["export_tangents"] is False
    assert params["export_animations"] is True


# ---------------------------------------------------------------------------
# Texture packaging edge cases
# ---------------------------------------------------------------------------

def test_unprefixed_textures_are_renamed_deduplicated_and_suffixed(tmp_path):
    tex_dir = tmp_path / "textures"
    base = write_png(tex_dir / "wood_basecolor.png", 128, 128)
    same_bytes = write_png(tex_dir / "copy_of_base.png", 128, 128)  # identical content
    normal = write_png(tex_dir / "wood_normal.png", 64, 64)  # different bytes
    prefixed = write_png(tex_dir / "T_crate_01_BaseColor.png", 256, 256)  # distinct
    jpg = write_jpeg(tex_dir / "rock_roughness.jpg", 32, 32)
    images = [
        make_image("wood_basecolor", base, materials=["M_wood"]),
        make_image("copy_of_base", same_bytes, materials=["M_wood"]),
        make_image("wood_normal", normal, materials=["M_wood"]),
        make_image("T_crate_01_BaseColor", prefixed, materials=["M_wood"]),
        make_image("rock_roughness", jpg, materials=["M_wood"]),
    ]
    pipeline, blender, _ = make_pipeline(tmp_path, images=images)
    result = pipeline.export_asset("crate_01", "prop")

    names = [t["name"] for t in result["files"]["textures"]]
    # copy_of_base duplicates wood_basecolor's bytes and is dropped; the two
    # distinct basecolor candidates collide and get a numeric suffix; .jpg
    # stays JPEG.
    assert names == ["T_crate_01_BaseColor", "T_crate_01_Normal",
                     "T_crate_01_BaseColor_2", "T_crate_01_Roughness"]
    roles = {t["name"]: t["role"] for t in result["files"]["textures"]}
    assert roles["T_crate_01_Normal"] == "normal"
    assert roles["T_crate_01_Roughness"] == "roughness"
    rough = [t for t in result["files"]["textures"] if t["role"] == "roughness"][0]
    assert rough["path"].endswith(".jpg")
    assert rough["format"] == "jpeg"
    # The exported FBX requests tangents because a normal map is referenced.
    assert blender.called("export_fbx")[0]["export_tangents"] is True


def test_export_sidecar_images_are_packaged(tmp_path):
    sidecar = write_png(tmp_path / "sidecar_source" / "wood_basecolor.png", 32, 32)
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    blender.sidecar_images = [str(sidecar)]
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is True
    entries = result["files"]["textures"]
    assert len(entries) == 1
    assert entries[0]["origin"] == "export_sidecar"
    assert entries[0]["name"] == "T_crate_01_BaseColor"
    assert entries[0]["materials"] == []
    # Not referenced by Blender at analysis time, so material links stay empty.
    assert result["files"]["materials"][0]["name"] == "M_wood"


def test_packed_images_warn_without_blocking_export(tmp_path):
    images = [make_image("T_crate_01_AO", None, packed=True, materials=["M_wood"])]
    pipeline, blender, _ = make_pipeline(tmp_path, images=images)
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is True
    assert result["status"] == "warning"
    assert result["files"]["mesh"] == "Meshes/crate_01.fbx"
    assert result["files"]["textures"] == []
    rules = {r["rule"] for r in result["warning_rules"]}
    assert "textures.not_packaged" in rules
    assert "textures.packed_not_verified" in rules
    assert result["failing_rules"] == []
    # Only the mesh and material descriptor are fingerprinted; nothing claims
    # the packed image was delivered as a file.
    assert len(blender.called("export_fbx")) == 1


def test_missing_texture_file_blocks_export_before_calling_blender(tmp_path):
    images = [make_image("T_crate_01_Metallic",
                         tmp_path / "textures" / "gone.png", materials=["M_wood"])]
    pipeline, blender, _ = make_pipeline(tmp_path, images=images)
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert blender.called("export_fbx") == []
    failing = {r["rule"] for r in result["failing_rules"]}
    assert {"textures.missing_file", "export.not_attempted"} <= failing
    assert result["files"]["mesh"] is None


# ---------------------------------------------------------------------------
# Formats
# ---------------------------------------------------------------------------

def test_export_glb_and_gltf_with_sidecar_bin(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    glb = pipeline.export_asset("crate_01", "prop", asset_format="glb")
    assert glb["ok"] is True
    assert glb["files"]["mesh"] == "Meshes/crate_01.glb"
    params = blender.called("export_glb")[0]
    assert params["export_materials"] is True
    assert params["export_uvs"] is True
    assert params["export_normals"] is True
    assert params["y_up"] is True
    assert params["draco"] is False
    assert params["objects"] == ["SM_crate_01"]
    assert params["export_animations"] is False
    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.absolute(glb["files"]["mesh"]).read_bytes()[:4] == b"glTF"

    gltf = pipeline.export_asset("crate_01", "prop", asset_format="gltf")
    assert gltf["ok"] is True, gltf
    assert gltf["files"]["mesh"] == "Meshes/crate_01.gltf"
    params = blender.called("export_gltf")[0]
    assert "draco" not in params
    assert params["y_up"] is True
    assert (paths.meshes / "crate_01.bin").is_file()
    # Switching format changes the deliverable fingerprint.
    assert gltf["fingerprint"] != glb["fingerprint"]


def test_invalid_export_format_and_asset_name_raise(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    with pytest.raises(ExportFormatError):
        pipeline.export_asset("crate_01", "prop", asset_format="obj")
    with pytest.raises(LibraryError):
        pipeline.export_asset("../escape", "prop")
    with pytest.raises(LibraryError):
        pipeline.export_asset("crate_01", "vehicle")
    assert blender.called("export_fbx") == []
    assert normalize_export_format(".FBX") == "fbx"
    assert normalize_export_format("glTF") == "gltf"


# ---------------------------------------------------------------------------
# Refusals and failures
# ---------------------------------------------------------------------------

def test_export_refuses_when_blender_validation_fails(tmp_path):
    pipeline, blender, _ = make_pipeline(
        tmp_path, images=[], objects=[make_object("SM_crate_01", transforms_applied=False)])
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert blender.called("export_fbx") == []
    assert result["files"]["mesh"] is None
    assert result["files"]["textures"] == []
    assert result["fingerprint"] is None
    failing = {r["rule"]: r for r in result["failing_rules"]}
    assert "geometry.transforms_applied" in failing
    assert failing["geometry.transforms_applied"]["details"]["objects"] == ["SM_crate_01"]
    assert "export.not_attempted" in failing
    assert failing["export.not_attempted"]["stage"] == "asset"
    assert result["validation"]["export"] == "skipped"
    assert result["unreal"]["import_status"] == "not_requested"
    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.manifest_path.is_file()
    assert not paths.import_request_path.exists()
    # The export record is only written when an export tool was actually called.
    assert not (paths.exports / "crate_01.export.json").exists()


def test_export_blocked_when_blender_is_unreachable(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[], offline=True)
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "blocked"
    assert "blocked" in result["message"]
    assert blender.called("export_fbx") == []
    failing = {r["rule"]: r for r in result["failing_rules"]}
    assert failing["blender.connection"]["status"] == "blocked"
    assert failing["blender.connection"]["owner"] == "environment"
    assert failing["export.not_attempted"]["status"] == "blocked"
    assert failing["geometry.not_evaluated"]["status"] == "blocked"
    assert result["files"]["mesh"] is None


def test_export_tool_error_is_reported_honestly(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    blender.export_fail = {"ok": False, "error": "disk full", "error_type": "export_failed"}
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert result["files"]["mesh"] is None
    failing = {r["rule"]: r for r in result["failing_rules"]}
    assert "disk full" in failing["export.blender_export"]["message"]
    assert failing["export.blender_export"]["owner"] == "blender"
    assert result["fingerprint"] is None


def test_export_exception_from_tool_is_caught(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    blender.export_fail = "simulated crash"
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["files"]["mesh"] is None


def test_corrupt_exported_file_is_rejected(tmp_path):
    pipeline, blender, _ = make_pipeline(tmp_path, images=[])
    blender.corrupt_export = True
    result = pipeline.export_asset("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert result["files"]["mesh"] is None
    failing = {r["rule"]: r for r in result["failing_rules"]}
    assert "export.mesh_file" in failing
    assert "header check" in failing["export.mesh_file"]["message"]
    paths = pipeline.library.paths("crate_01", "prop")
    assert not (paths.meshes / "crate_01.fbx").exists()


# ---------------------------------------------------------------------------
# Fingerprint and stale Unreal state
# ---------------------------------------------------------------------------

def test_same_fingerprint_keeps_verified_import_but_changes_invalidate_it(tmp_path):
    images = texture_images(tmp_path)
    pipeline, _, _ = make_pipeline(tmp_path, images=images)
    first = pipeline.export_asset("crate_01", "prop")
    assert first["ok"]

    planned = pipeline.plan_unreal_import("crate_01", "prop")
    assert planned["ok"] and planned["import_status"] == "planned"
    paths = pipeline.library.paths("crate_01", "prop")
    request = json.loads(paths.import_request_path.read_text(encoding="utf-8"))
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, request)
    verified = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert verified["ok"] is True

    # Re-exporting byte-identical deliverables keeps the verified state and the
    # artifacts that describe it.
    again = pipeline.export_asset("crate_01", "prop")
    assert again["fingerprint"] == first["fingerprint"]
    assert again["unreal"]["import_status"] == "verified"
    assert paths.import_request_path.is_file()
    assert paths.import_script_path.is_file()
    assert paths.import_report_path.is_file()

    # Changing a texture changes the fingerprint and invalidates the import.
    write_png(Path(images[0]["filepath"]), 256, 256)
    changed = pipeline.export_asset("crate_01", "prop")
    assert changed["fingerprint"] != first["fingerprint"]
    assert changed["unreal"]["import_status"] == "not_requested"
    assert not paths.import_request_path.exists()
    assert not paths.import_script_path.exists()
    assert not paths.import_report_path.exists()
    history = [h["event"] for h in load_manifest(paths.manifest_path)["history"]]
    assert "unreal_state_invalidated" in history

    # A fresh plan sees a different fingerprint from imported_fingerprint, so
    # the Unreal script will import rather than skip.
    replanned = pipeline.plan_unreal_import("crate_01", "prop")
    assert replanned["ok"] and replanned["import_status"] == "planned"
    assert replanned["already_imported"] is False
    request2 = json.loads(paths.import_request_path.read_text(encoding="utf-8"))
    assert request2["imported_fingerprint"] == first["fingerprint"]
    assert request2["fingerprint"] == changed["fingerprint"]


def test_planned_state_is_invalidated_by_a_reexport(tmp_path):
    pipeline, _, _ = make_pipeline(tmp_path, images=[])
    pipeline.export_asset("crate_01", "prop")
    planned = pipeline.plan_unreal_import("crate_01", "prop")
    assert planned["ok"]
    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.import_request_path.is_file()
    assert paths.import_script_path.is_file()

    pipeline.export_asset("crate_01", "prop")
    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "not_requested"
    assert manifest["unreal"]["import_request"] is None
    assert not paths.import_request_path.exists()
    assert not paths.import_script_path.exists()
