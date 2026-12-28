"""Tests for the pipeline foundation: config, profiles, layout, manifest and
file/payload validators. None of these need Blender or Unreal."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from blender_asset_mcp.pipeline import naming
from blender_asset_mcp.pipeline.config import (
    ConfigError,
    PipelineConfig,
    UnrealGatewayConfig,
    validate_content_root,
)
from blender_asset_mcp.pipeline.directories import (
    AssetLibrary,
    LibraryError,
    ensure_within,
    normalize_asset_type,
    sanitize_filename,
    validate_asset_name,
)
from blender_asset_mcp.pipeline.manifest import (
    ManifestError,
    add_history,
    apply_rule_results,
    compute_fingerprint,
    failing_rules,
    load_manifest,
    new_manifest,
    save_manifest,
    validate_manifest,
)
from blender_asset_mcp.pipeline.profiles import (
    PROFILES,
    ProfileError,
    get_profile,
    list_profiles,
    nanite_eligibility,
    parse_engine_major,
)
from blender_asset_mcp.pipeline.rules import (
    RuleResult,
    aggregate_status,
    overall_status,
)
from blender_asset_mcp.pipeline.validators import (
    check_fbx_header,
    check_glb_header,
    check_gltf_header,
    check_image_header,
    check_jpeg_header,
    check_mesh_file,
    check_png_header,
    classify_referenced_image,
    evaluate_blender_analysis,
    evaluate_export_result,
    evaluate_texture_files,
    stage_statuses,
)

from pipeline_fakes import (
    fbx_bytes,
    glb_bytes,
    jpeg_bytes,
    make_image,
    make_object,
    png_bytes,
    write_jpeg,
    write_png,
)


# ===========================================================================
# Configuration
# ===========================================================================

def test_config_defaults_from_workspace_env(tmp_path):
    workspace = tmp_path / "ws"
    cfg = PipelineConfig.from_env({"BLENDER_MCP_WORKSPACE": str(workspace)})
    assert cfg.workspace_root == workspace.resolve()
    assert cfg.library_root == (workspace / "library").resolve()
    assert cfg.unreal_content_root == "/Game/GeneratedAssets"
    assert cfg.default_profile == "standard"
    assert cfg.max_retries == 2
    assert cfg.assets_root == cfg.library_root / "Assets"
    assert cfg.log_file == cfg.library_root / "Logs" / "pipeline.jsonl"
    assert cfg.unreal.configured is False


def test_config_env_overrides_beat_config_file(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "pipeline_config.json").write_text(json.dumps({
        "library_root": "lib_from_file",
        "unreal_content_root": "/Game/FromFile",
        "default_profile": "high",
        "max_retries": 1,
        "export_timeout_s": 99,
        "unreal": {"command": "python", "args": ["-m", "tool"], "timeout_s": 30},
    }), encoding="utf-8")
    cfg = PipelineConfig.from_env({"BLENDER_MCP_WORKSPACE": str(workspace)})
    assert cfg.library_root == (workspace / "lib_from_file").resolve()
    assert cfg.unreal_content_root == "/Game/FromFile"
    assert cfg.default_profile == "high"
    assert cfg.max_retries == 1
    assert cfg.export_timeout_s == 99.0
    assert cfg.unreal.command == "python"
    assert cfg.unreal.args == ("-m", "tool")

    env = {
        "BLENDER_MCP_WORKSPACE": str(workspace),
        "BLENDER_ASSET_LIBRARY": "lib_from_env",
        "BLENDER_ASSET_UNREAL_CONTENT_ROOT": "/Game/FromEnv",
        "BLENDER_ASSET_DEFAULT_PROFILE": "cinematic",
        "BLENDER_ASSET_MAX_RETRIES": "4",
        "BLENDER_ASSET_EXPORT_TIMEOUT": "12.5",
        "BLENDER_ASSET_UNREAL_MCP_COMMAND": "node",
        "BLENDER_ASSET_UNREAL_MCP_ARGS": '["server.js", "--flag"]',
        "BLENDER_ASSET_UNREAL_MCP_TIMEOUT": "15",
    }
    cfg = PipelineConfig.from_env(env)
    assert cfg.library_root == (workspace / "lib_from_env").resolve()
    assert cfg.unreal_content_root == "/Game/FromEnv"
    assert cfg.default_profile == "cinematic"
    assert cfg.max_retries == 4
    assert cfg.export_timeout_s == 12.5
    assert cfg.unreal.command == "node"
    assert cfg.unreal.args == ("server.js", "--flag")
    assert cfg.unreal.timeout_s == 15
    assert cfg.unreal.configured is True


def test_config_explicit_file_and_relative_library(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    custom = tmp_path / "custom.json"
    custom.write_text(json.dumps({"library_root": "../shared_lib"}), encoding="utf-8")
    cfg = PipelineConfig.from_env({
        "BLENDER_MCP_WORKSPACE": str(workspace),
        "BLENDER_ASSET_PIPELINE_CONFIG": str(custom),
    })
    # Relative library roots resolve against the workspace, not the config file.
    assert cfg.library_root == (workspace / ".." / "shared_lib").resolve()


def test_config_missing_explicit_file_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="missing file"):
        PipelineConfig.from_env({
            "BLENDER_MCP_WORKSPACE": str(tmp_path),
            "BLENDER_ASSET_PIPELINE_CONFIG": str(tmp_path / "nope.json"),
        })


@pytest.mark.parametrize("bad", ["/Game/", "/Game", "Game/x", "/Temp/x",
                                 "/Game/has space", "/Game/back\\slash",
                                 "/Game/../escape", ""])
def test_validate_content_root_rejects_unsafe_values(bad):
    with pytest.raises(ConfigError):
        validate_content_root(bad)


def test_validate_content_root_normalizes_trailing_slash():
    assert validate_content_root("/Game/GeneratedAssets/") == "/Game/GeneratedAssets"
    assert validate_content_root(" /Game/My-Assets_1 ") == "/Game/My-Assets_1"


@pytest.mark.parametrize("key,value", [
    ("max_retries", 6), ("max_retries", -1), ("max_retries", True),
    ("max_retries", "two"), ("export_timeout_s", 0), ("export_timeout_s", "x"),
    ("default_profile", "ultra"), ("unreal_content_root", "/Game/"),
])
def test_invalid_config_values_are_rejected(tmp_path, key, value):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "pipeline_config.json").write_text(
        json.dumps({key: value}), encoding="utf-8")
    with pytest.raises(ConfigError):
        PipelineConfig.from_env({"BLENDER_MCP_WORKSPACE": str(workspace)})


def test_malformed_or_non_object_config_file_raises(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "pipeline_config.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid JSON"):
        PipelineConfig.from_env({"BLENDER_MCP_WORKSPACE": str(workspace)})
    (workspace / "pipeline_config.json").write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ConfigError, match="JSON object"):
        PipelineConfig.from_env({"BLENDER_MCP_WORKSPACE": str(workspace)})


def test_invalid_env_args_json_is_rejected(tmp_path):
    with pytest.raises(ConfigError):
        PipelineConfig.from_env({
            "BLENDER_MCP_WORKSPACE": str(tmp_path),
            "BLENDER_ASSET_UNREAL_MCP_ARGS": "not-json",
        })
    with pytest.raises(ConfigError):
        PipelineConfig.from_env({
            "BLENDER_MCP_WORKSPACE": str(tmp_path),
            "BLENDER_ASSET_UNREAL_MCP_ARGS": "[1, 2]",
        })


def test_with_overrides_validates_and_returns_a_copy(tmp_path):
    cfg = PipelineConfig(workspace_root=tmp_path, library_root=tmp_path / "library")
    changed = cfg.with_overrides(unreal_content_root="/Game/Other/", max_retries=5,
                                 default_profile="High")
    assert changed is not cfg
    assert changed.unreal_content_root == "/Game/Other"
    assert changed.max_retries == 5
    assert changed.default_profile == "high"
    assert cfg.unreal_content_root == "/Game/GeneratedAssets"
    with pytest.raises(ConfigError):
        cfg.with_overrides(max_retries=6)
    with pytest.raises(ConfigError):
        cfg.with_overrides(unreal_content_root="/Temp/x")
    payload = cfg.to_dict()
    assert payload["unreal"]["configured"] is False


# ===========================================================================
# Quality profiles and Nanite eligibility
# ===========================================================================

def test_four_quality_profiles_with_increasing_budgets():
    names = [p["name"] for p in list_profiles()]
    assert names == ["prototype", "standard", "high", "cinematic"]
    assert [PROFILES[n].max_triangles for n in names] == sorted(
        PROFILES[n].max_triangles for n in names)
    assert [PROFILES[n].max_texture_size for n in names] == sorted(
        PROFILES[n].max_texture_size for n in names)
    assert [PROFILES[n].allow_nanite for n in names] == [False, False, True, True]
    standard = get_profile("STANDARD")
    assert standard.name == "standard"
    assert standard.require_collision is True
    assert standard.blender_constraints()["max_triangles"] == 25_000
    with pytest.raises(ProfileError, match="Unknown quality profile"):
        get_profile("ultra")


def test_parse_engine_major():
    assert parse_engine_major("5.8.4") == 5
    assert parse_engine_major("4") == 4
    assert parse_engine_major("") is None
    assert parse_engine_major("unreal") is None


def test_nanite_eligibility_is_conservative_and_explicit():
    high = get_profile("high")
    standard = get_profile("standard")
    assert nanite_eligibility("prop", standard, ue_version="5.8.4", rendering_api="dx12")[0] is False
    assert nanite_eligibility("character", high, ue_version="5.8.4", rendering_api="dx12")[0] is False
    assert nanite_eligibility("prop", high, ue_version="4.27", rendering_api="dx12")[0] is False
    assert nanite_eligibility("prop", high, ue_version="5.8.4", rendering_api="opengl")[0] is False
    assert nanite_eligibility("prop", high, ue_version="banana")[0] is False
    eligible, reason = nanite_eligibility("prop", high, ue_version="5.8.4", rendering_api="DX12")
    assert eligible is True
    assert "explicitly requested" in reason
    # Unknown version/API does not block eligibility, it only removes guarantees.
    assert nanite_eligibility("environment", high)[0] is True
    assert nanite_eligibility("prop", get_profile("cinematic"), ue_version="5.6")[0] is True


# ===========================================================================
# Library layout
# ===========================================================================

def test_library_layout_is_predictable_for_every_asset_type(tmp_path):
    library = AssetLibrary(tmp_path / "lib")
    library.ensure_layout()
    expected = {"environment": "Environment", "character": "Characters", "prop": "Props"}
    for asset_type, category in expected.items():
        paths = library.paths("wooden_crate_01", asset_type).ensure()
        assert paths.category == category
        for name in ("Materials", "Textures", "Meshes", "Exports", "Manifests", "Validation"):
            assert (paths.root / name).is_dir()
        assert paths.root == (tmp_path / "lib" / "Assets" / category / "wooden_crate_01")
        assert paths.manifest_path.name == "wooden_crate_01.manifest.json"
        assert paths.manifest_path.parent == paths.manifests
        assert paths.import_request_path.name == "wooden_crate_01.unreal_import.json"
        assert paths.import_script_path.name == "wooden_crate_01.unreal_import.py"
        assert paths.import_report_path.name == "wooden_crate_01.unreal_report.json"
        assert paths.validation_report_path("unreal").name == "wooden_crate_01.unreal_validation.json"
        assert paths.relative(paths.meshes / "a.fbx") == "Meshes/a.fbx"
        assert paths.absolute("Meshes/a.fbx") == (paths.meshes / "a.fbx").resolve()


@pytest.mark.parametrize("raw,expected", [
    ("Environment", "environment"), ("level", "environment"), ("character", "character"),
    ("skeletal", "character"), ("props", "prop"), ("static_mesh", "prop"),
])
def test_asset_type_aliases(raw, expected):
    assert normalize_asset_type(raw) == expected


def test_invalid_asset_names_and_types_are_rejected(tmp_path):
    library = AssetLibrary(tmp_path / "lib")
    for bad in ("Crate", "1crate", "crate-01", "crate 01", "a", "", "../evil", "crate/01"):
        with pytest.raises(LibraryError):
            validate_asset_name(bad)
    with pytest.raises(LibraryError, match="Unknown asset_type"):
        library.paths("crate_01", "vehicle")
    assert sanitize_filename('bad<>:"|?*name') == "bad_name"
    assert sanitize_filename("folder/sub/name.png") == "name.png"
    assert sanitize_filename("   ", "fallback") == "fallback"
    assert sanitize_filename("..", "fallback") == "fallback"


def test_paths_cannot_escape_the_asset_root(tmp_path):
    library = AssetLibrary(tmp_path / "lib")
    paths = library.paths("crate_01", "prop").ensure()
    outside = tmp_path / "elsewhere.txt"
    with pytest.raises(LibraryError, match="escapes"):
        ensure_within(paths.root, outside)
    for unsafe in ("../x", "Meshes/../../x", "/abs/path", "C:/Windows/x", ""):
        with pytest.raises(LibraryError):
            paths.absolute(unsafe)
    with pytest.raises(LibraryError):
        paths.relative(outside)


def test_find_and_list_assets(tmp_path):
    library = AssetLibrary(tmp_path / "lib")
    paths = library.paths("crate_01", "prop").ensure()
    assert library.find_asset("crate_01") is None
    save_manifest(paths.manifest_path, new_manifest(
        "crate_01", "prop", "Props", quality_profile="standard", export_format="fbx"))
    found = library.find_asset("crate_01")
    assert found == paths
    assert library.find_asset("crate_01", "prop") == paths
    assert library.find_asset("crate_01", "character") is None
    listed = library.list_assets()
    assert [a["asset_name"] for a in listed] == ["crate_01"]
    assert listed[0]["category"] == "Props"
    assert library.list_assets("Environment") == []
    with pytest.raises(LibraryError):
        library.list_assets("Weapons")


# ===========================================================================
# Manifest
# ===========================================================================

def test_new_manifest_is_complete_and_round_trips(tmp_path):
    manifest = new_manifest("crate_01", "prop", "Props",
                            quality_profile="standard", export_format="fbx")
    assert validate_manifest(manifest) == []
    for key in ("asset_name", "asset_type", "source_application", "export_format",
                "files", "validation", "unreal"):
        assert key in manifest
    assert manifest["files"] == {"mesh": None, "textures": [], "materials": []}
    assert manifest["validation"]["overall"] == "skipped"
    assert manifest["unreal"]["import_status"] == "not_requested"
    assert set(manifest["validation"]) >= {"geometry", "uv", "materials", "textures", "export"}

    path = tmp_path / "m.json"
    save_manifest(path, manifest)
    loaded = load_manifest(path)
    assert loaded["asset_name"] == "crate_01"
    assert assert_no_temp_files(tmp_path)


def assert_no_temp_files(directory: Path) -> bool:
    return not any(p.name.startswith(".") and ".tmp-" in p.name for p in directory.iterdir())


def test_validate_manifest_reports_missing_pieces():
    assert validate_manifest("nope")
    problems = validate_manifest({"asset_name": "x"})
    assert any("missing required key" in p for p in problems)
    broken = new_manifest("crate_01", "prop", "Props", quality_profile="standard", export_format="fbx")
    del broken["files"]["mesh"]
    del broken["validation"]["geometry"]
    del broken["unreal"]["import_status"]
    problems = validate_manifest(broken)
    assert "files.mesh missing" in problems
    assert "validation.geometry missing" in problems
    assert "unreal.import_status missing" in problems
    path = Path(__file__)  # existing file, invalid JSON content
    with pytest.raises(ManifestError):
        load_manifest(path)


def test_history_and_fingerprint(tmp_path):
    manifest = new_manifest("crate_01", "prop", "Props",
                            quality_profile="standard", export_format="fbx")
    add_history(manifest, "started", note="x")
    assert manifest["history"][-1]["event"] == "started"
    assert manifest["history"][-1]["note"] == "x"

    (tmp_path / "a.bin").write_bytes(b"one")
    (tmp_path / "b.bin").write_bytes(b"two")
    fp1 = compute_fingerprint(tmp_path, ["a.bin", "b.bin"])
    fp2 = compute_fingerprint(tmp_path, ["b.bin", "a.bin", "a.bin"])
    assert fp1 == fp2  # sorted + de-duplicated
    (tmp_path / "a.bin").write_bytes(b"changed")
    fp3 = compute_fingerprint(tmp_path, ["a.bin", "b.bin"])
    assert fp3 != fp1
    missing = compute_fingerprint(tmp_path, ["missing.bin"])
    (tmp_path / "missing.bin").write_bytes(b"")
    assert missing != compute_fingerprint(tmp_path, ["missing.bin"])


def test_apply_rule_results_aggregates_stages_and_drops_stale_optional_stages():
    manifest = new_manifest("crate_01", "prop", "Props",
                            quality_profile="standard", export_format="fbx")
    rules = [
        RuleResult("geometry.mesh_present", "geometry", "passed", "ok"),
        RuleResult("naming.textures", "naming", "warning", "rename please"),
    ]
    apply_rule_results(manifest, rules)
    assert manifest["validation"]["geometry"]["status"] == "passed"
    assert manifest["validation"]["naming"]["status"] == "warning"
    assert manifest["validation"]["overall"] == "warning"
    assert failing_rules(manifest) == []

    # A later run without naming rules must not keep the stale naming verdict.
    rules2 = [
        RuleResult("geometry.mesh_present", "geometry", "passed", "ok"),
        RuleResult("geometry.ngons", "geometry", "failed", "bad", details={"objects": ["a"]}),
        RuleResult("export.not_attempted", "asset", "failed", "nope"),
    ]
    apply_rule_results(manifest, rules2)
    assert "naming" not in manifest["validation"]
    assert manifest["validation"]["geometry"]["status"] == "failed"
    assert manifest["validation"]["asset"]["status"] == "failed"
    assert manifest["validation"]["overall"] == "failed"
    failures = failing_rules(manifest)
    assert {r["rule"] for r in failures} == {"geometry.ngons", "export.not_attempted"}


def test_status_aggregation_precedence():
    assert aggregate_status([]) == "skipped"
    assert aggregate_status([
        RuleResult("a", "geometry", "passed", "ok"),
        RuleResult("b", "geometry", "warning", "hmm")]) == "warning"
    assert aggregate_status([
        RuleResult("a", "geometry", "blocked", "x", owner="environment"),
        RuleResult("b", "geometry", "failed", "y")]) == "failed"
    assert overall_status(["skipped", "passed", "skipped"]) == "passed"
    assert overall_status(["skipped"]) == "skipped"
    assert overall_status(["passed", "blocked"]) == "blocked"


# ===========================================================================
# File header checks
# ===========================================================================

def test_fbx_header_variants(tmp_path):
    good = tmp_path / "good.fbx"
    good.write_bytes(fbx_bytes())
    result = check_fbx_header(good)
    assert result["ok"] is True and result["variant"] == "binary" and result["version"] == 7400

    ascii_fbx = tmp_path / "ascii.fbx"
    ascii_fbx.write_text("; FBX 7.4.0 project file\n", encoding="utf-8")
    assert check_fbx_header(ascii_fbx)["variant"] == "ascii"

    bad = tmp_path / "bad.fbx"
    bad.write_bytes(b"not an fbx at all")
    assert check_fbx_header(bad)["ok"] is False
    empty = tmp_path / "empty.fbx"
    empty.write_bytes(b"")
    assert "empty" in check_fbx_header(empty)["error"]
    assert "does not exist" in check_fbx_header(tmp_path / "missing.fbx")["error"]
    assert check_mesh_file(bad, "obj")["ok"] is False


def test_glb_and_gltf_headers(tmp_path):
    glb = tmp_path / "good.glb"
    glb.write_bytes(glb_bytes())
    assert check_glb_header(glb)["ok"] is True

    truncated = tmp_path / "trunc.glb"
    truncated.write_bytes(glb_bytes() + b"extra")
    assert "declared length" in check_glb_header(truncated)["error"]
    magic = tmp_path / "magic.glb"
    magic.write_bytes(b"NOPE" + b"\x00" * 20)
    assert "magic" in check_glb_header(magic)["error"]
    small = tmp_path / "small.glb"
    small.write_bytes(b"glTF")
    assert "too small" in check_glb_header(small)["error"]

    gltf = tmp_path / "good.gltf"
    gltf.write_text(json.dumps({"asset": {"version": "2.0"}}), encoding="utf-8")
    assert check_gltf_header(gltf)["ok"] is True
    old = tmp_path / "old.gltf"
    old.write_text(json.dumps({"asset": {"version": "1.0"}}), encoding="utf-8")
    assert "unsupported glTF version" in check_gltf_header(old)["error"]
    no_asset = tmp_path / "noasset.gltf"
    no_asset.write_text(json.dumps({"scenes": []}), encoding="utf-8")
    assert "asset" in check_gltf_header(no_asset)["error"]
    not_json = tmp_path / "bad.gltf"
    not_json.write_text("{nope", encoding="utf-8")
    assert check_gltf_header(not_json)["ok"] is False


def test_png_and_jpeg_headers(tmp_path):
    png = write_png(tmp_path / "tex.png", 512, 256)
    result = check_png_header(png)
    assert result["ok"] and (result["width"], result["height"]) == (512, 256)
    bad_png = tmp_path / "bad.png"
    bad_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    assert check_png_header(bad_png)["ok"] is False
    zero_png = tmp_path / "zero.png"
    zero_png.write_bytes(png_bytes(0, 10))
    assert "zero dimensions" in check_png_header(zero_png)["error"]

    jpg = write_jpeg(tmp_path / "tex.jpg", 64, 32)
    result = check_jpeg_header(jpg)
    assert result["ok"] is True
    assert (result["width"], result["height"]) == (64, 32)
    bad_jpg = tmp_path / "bad.jpg"
    bad_jpg.write_bytes(b"not a jpeg")
    assert check_jpeg_header(bad_jpg)["ok"] is False
    no_sof = tmp_path / "nosof.jpg"
    no_sof.write_bytes(b"\xff\xd8\xff\xe0\x00\x04AB\xff\xd9")
    assert "SOF" in check_jpeg_header(no_sof)["error"]

    assert check_image_header(jpg)["ok"] is True
    exr = tmp_path / "tex.exr"
    exr.write_bytes(b"data")
    assert check_image_header(exr)["ok"] is True
    assert check_image_header(exr)["dimensions_checked"] is False
    unsupported = tmp_path / "tex.tga"
    unsupported.write_bytes(b"data")
    assert check_image_header(unsupported)["ok"] is True
    unknown = tmp_path / "tex.txt"
    unknown.write_text("x", encoding="utf-8")
    assert check_image_header(unknown)["ok"] is False


# ===========================================================================
# Naming helpers
# ===========================================================================

@pytest.mark.parametrize("name,role", [
    ("T_Wood_BaseColor", "basecolor"), ("wood_albedo", "basecolor"),
    ("T_Rock_Normal", "normal"), ("T_Metal_Roughness", "roughness"),
    ("T_Metal_Metallic", "metallic"), ("T_Wood_AO", "ao"),
    ("T_Wood_ORM", "orm"), ("T_Wood_Height", "height"),
    ("T_Lamp_Emissive", "emissive"), ("T_Glass_Opacity", "opacity"),
    ("T_Wood_ColorChart", "unknown"), ("mystery", "unknown"),
])
def test_texture_role_classification(name, role):
    assert naming.classify_texture_role(name) == role


def test_naming_conventions_helpers():
    assert naming.is_collision_name("UCX_crate_01") is True
    assert naming.is_collision_name("UBX_crate") is True
    assert naming.is_collision_name("SM_crate") is False
    assert naming.lod_level("SM_crate_LOD2") == 2
    assert naming.lod_level("SM_crate") is None
    assert naming.unreal_mesh_name("crate_01", "prop") == "SM_crate_01"
    assert naming.unreal_mesh_name("hero_01", "character") == "SK_hero_01"
    assert naming.suggested_texture_name("wood", "basecolor", "crate_01") == "T_crate_01_BaseColor"
    assert naming.suggested_texture_name("T_wood_diff", "basecolor", "crate_01") == "T_wood_diff"


# ===========================================================================
# Blender payload evaluation (pure functions, no Blender needed)
# ===========================================================================

def _analysis(**overrides) -> dict:
    """A clean standard-profile analysis payload for asset 'crate_01'."""
    base = {
        "scope": ["SM_crate_01"], "object_count": 1, "mesh_count": 1,
        "vertex_count": 8, "edge_count": 12, "face_count": 6, "triangle_count": 12,
        "evaluated_triangle_count": 12, "material_count": 1, "materials": ["M_wood"],
        "images": [], "image_count": 0, "bounding_dimensions": [1.0, 1.0, 1.0],
        "issues": {"missing_uvs": [], "unapplied_transforms": [],
                   "non_manifold": [], "no_material": []},
        "objects": [{
            "name": "SM_crate_01", "type": "MESH", "vertex_count": 8, "triangle_count": 12,
            "transform": {"transforms_applied": True, "negative_scale": False,
                          "non_uniform_scale": False},
            "topology": {"non_manifold_edges": 0, "ngons": 0,
                         "degenerate_faces": 0, "loose_vertices": 0},
        }],
    }
    base.update(overrides)
    return base


def _rules_by_name(rules):
    return {r.rule: r for r in rules}


def test_clean_asset_passes_every_rule(tmp_path):
    tex = write_png(tmp_path / "T_crate_01_BaseColor.png", 512, 512)
    analysis = _analysis(images=[make_image("T_crate_01_BaseColor", tex, materials=["M_wood"])],
                         image_count=1)
    rules = evaluate_blender_analysis("crate_01", "prop", analysis, None, get_profile("standard"))
    assert all(r.status in ("passed", "skipped") for r in rules), [r.to_dict() for r in rules]
    statuses = stage_statuses(rules)
    assert statuses["overall"] == "passed"
    assert "naming" in statuses


def test_budget_violations_fail_geometry_and_materials():
    analysis = _analysis(
        triangle_count=30_000, evaluated_triangle_count=30_000, vertex_count=50_000,
        material_count=4, materials=["M_a", "M_b", "M_c", "M_d"],
    )
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("standard")))
    assert rules["geometry.triangle_budget"].status == "failed"
    assert rules["geometry.triangle_budget"].details["actual"] == 30_000
    assert rules["geometry.vertex_budget"].status == "failed"
    assert rules["materials.material_budget"].status == "failed"
    assert rules["materials.material_budget"].details["limit"] == 3
    # The same asset fits the cinematic profile.
    relaxed = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("cinematic")))
    assert relaxed["geometry.triangle_budget"].status == "passed"
    assert relaxed["materials.material_budget"].status == "passed"


def test_missing_meshes_fails_present_rule():
    analysis = _analysis(mesh_count=0, vertex_count=0, triangle_count=0,
                         evaluated_triangle_count=0, objects=[{"name": "Empty", "type": "EMPTY"}],
                         issues={"missing_uvs": [], "unapplied_transforms": [],
                                 "non_manifold": [], "no_material": []})
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("standard")))
    assert rules["geometry.mesh_present"].status == "failed"


def test_transform_uv_material_ngon_and_negative_scale_failures():
    obj = _analysis()["objects"][0]
    obj["transform"]["negative_scale"] = True
    obj["topology"]["ngons"] = 2
    analysis = _analysis(
        objects=[obj],
        issues={"missing_uvs": ["SM_crate_01"], "unapplied_transforms": ["SM_crate_01"],
                "non_manifold": [], "no_material": ["SM_crate_01"]},
        material_count=0, materials=[])
    validation = {"passed": False, "errors": [
        {"rule": "forbid_ngons", "objects": ["SM_crate_01"], "message": "n-gons"}],
        "warnings": []}
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, validation, get_profile("standard")))
    for name in ("geometry.transforms_applied", "uv.uv_maps", "materials.assignment",
                 "geometry.ngons", "geometry.negative_scale"):
        assert rules[name].status == "failed", name
    assert rules["geometry.transforms_applied"].details["objects"] == ["SM_crate_01"]
    assert rules["geometry.ngons"].details["objects"] == ["SM_crate_01"]

    # Prototype profile forbids neither n-gons nor (by config) blocks on them.
    proto = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, validation, get_profile("prototype")))
    assert proto["geometry.ngons"].status == "passed"


def test_non_manifold_and_degenerate_warnings_do_not_block_by_default():
    analysis = _analysis(issues={"missing_uvs": [], "unapplied_transforms": [],
                                 "non_manifold": ["SM_crate_01"], "no_material": []})
    validation = {"passed": True, "errors": [], "warnings": [
        {"rule": "degenerate_faces", "objects": ["SM_crate_01"], "message": "zero area"},
        {"rule": "loose_vertices", "objects": ["SM_crate_01"], "message": "loose"},
    ]}
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, validation, get_profile("standard")))
    assert rules["geometry.non_manifold"].status == "warning"
    assert rules["geometry.degenerate_faces"].status == "warning"
    assert rules["geometry.loose_vertices"].status == "warning"

    strict = get_profile("standard")
    strict = type(strict)(**{**strict.__dict__, "forbid_non_manifold": True})
    rules = _rules_by_name(evaluate_blender_analysis("crate_01", "prop", analysis, validation, strict))
    assert rules["geometry.non_manifold"].status == "failed"


def test_texture_states_in_analysis(tmp_path):
    good = write_png(tmp_path / "T_crate_01_BaseColor.png", 256, 256)
    huge = write_png(tmp_path / "T_crate_01_Normal.png", 8192, 8192)
    garbage = tmp_path / "T_crate_01_Roughness.png"
    garbage.write_bytes(b"garbage")
    images = [
        make_image("T_crate_01_BaseColor", good),
        make_image("T_crate_01_Normal", huge),
        make_image("T_crate_01_Roughness", garbage),
        make_image("T_crate_01_Metallic", tmp_path / "missing.png"),
        make_image("T_crate_01_AO", None, packed=True),
        make_image("T_crate_01_Height", "//textures/height.png"),
    ]
    analysis = _analysis(images=images, image_count=len(images))
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("standard")))
    assert rules["textures.resolution_budget"].status == "failed"
    assert "T_crate_01_Normal" in rules["textures.resolution_budget"].message
    assert rules["textures.unreadable"].status == "failed"
    assert rules["textures.missing_file"].status == "failed"
    assert rules["textures.packed_not_verified"].status == "warning"
    assert rules["textures.unverified_relative_path"].status == "warning"
    assert "textures.references" not in rules


def test_no_textures_is_skipped_not_failed():
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", _analysis(), None, get_profile("standard")))
    assert rules["textures.referenced"].status == "skipped"


def test_classify_referenced_image_states(tmp_path):
    good = write_png(tmp_path / "T_a_BaseColor.png", 64, 64)
    assert classify_referenced_image(make_image("T_a_BaseColor", good), 128)["state"] == "ok"
    assert classify_referenced_image(make_image("T_a_BaseColor", good), 32)["state"] == "oversize"
    assert classify_referenced_image(make_image("T_a", tmp_path / "x.png"), 128)["state"] == "missing"
    assert classify_referenced_image(make_image("T_a", None, packed=True), 128)["state"] == "packed"
    assert classify_referenced_image(make_image("T_a", None), 128)["state"] == "missing"
    assert classify_referenced_image(make_image("T_a", "//rel.png"), 128)["state"] == "relative"
    bad = tmp_path / "T_bad.png"
    bad.write_bytes(b"nope")
    assert classify_referenced_image(make_image("T_bad", bad), 128)["state"] == "unreadable"


def test_naming_warnings_for_nonconforming_names(tmp_path):
    tex = write_png(tmp_path / "wood_basecolor.png", 64, 64)
    analysis = _analysis(
        materials=["wood"], images=[make_image("wood_basecolor", tex, materials=["wood"])],
        image_count=1, objects=[{
            "name": "Cube", "type": "MESH", "vertex_count": 8, "triangle_count": 12,
            "transform": {"transforms_applied": True, "negative_scale": False},
            "topology": {"ngons": 0}}])
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("standard")))
    for name in ("naming.mesh_objects", "naming.materials", "naming.textures"):
        assert rules[name].status == "warning", name
    assert "textures.references" in rules  # file still resolves


def test_collision_and_lod_naming_rules():
    analysis = _analysis()
    analysis["objects"] = [
        {"name": "SM_crate_01", "type": "MESH", "transform": {}, "topology": {}},
        {"name": "UCX_crate_01_01", "type": "MESH", "transform": {}, "topology": {}},
        {"name": "SM_crate_01_LOD1", "type": "MESH", "transform": {}, "topology": {}},
    ]
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", analysis, None, get_profile("standard")))
    assert rules["naming.mesh_objects"].status == "passed"
    assert rules["naming.collision"].status == "passed"
    assert "naming.lods" not in rules

    bad = _analysis()
    bad["objects"] = [
        {"name": "Mesh", "type": "MESH", "transform": {}, "topology": {}},
        {"name": "box-collision", "type": "MESH", "transform": {}, "topology": {}},
        {"name": "Other_LOD1", "type": "MESH", "transform": {}, "topology": {}},
    ]
    rules = _rules_by_name(evaluate_blender_analysis(
        "crate_01", "prop", bad, None, get_profile("standard")))
    assert rules["naming.mesh_objects"].status == "warning"
    assert rules["naming.lods"].status == "warning"
    # "box-collision" does not start with a collision prefix, so it is only
    # reported as a badly named mesh.


def test_blender_unreachable_blocks_every_stage():
    rules = evaluate_blender_analysis(
        "crate_01", "prop", None, None, get_profile("standard"),
        blender_error={"tool": "analyze_game_asset", "ok": False,
                       "error": "bridge unreachable", "error_type": "bridge_unreachable"})
    by_name = _rules_by_name(rules)
    assert by_name["blender.connection"].status == "blocked"
    assert by_name["blender.connection"].owner == "environment"
    for stage in ("geometry", "uv", "materials", "textures"):
        assert by_name[f"{stage}.not_evaluated"].status == "blocked"
    assert stage_statuses(rules)["overall"] == "blocked"


def test_tool_failure_other_than_unreachable_is_failed():
    rules = evaluate_blender_analysis(
        "crate_01", "prop", None, None, get_profile("standard"),
        blender_error={"tool": "analyze_game_asset", "ok": False,
                       "error": "bad params", "error_type": "invalid_parameter"})
    by_name = _rules_by_name(rules)
    assert by_name["analyze_game_asset.failed"].status == "failed"
    assert by_name["analyze_game_asset.failed"].owner == "blender"


def test_empty_analysis_payload_is_reported():
    rules = evaluate_blender_analysis("crate_01", "prop", None, None, get_profile("standard"))
    by_name = _rules_by_name(rules)
    assert by_name["analyze_game_asset.failed"].status == "failed"


def test_evaluate_texture_files_valid_invalid_and_oversize(tmp_path):
    good = write_png(tmp_path / "T_good.png", 128, 128)
    huge = write_png(tmp_path / "T_huge.png", 4096, 4096)
    broken = tmp_path / "T_broken.png"
    broken.write_bytes(b"bad")
    profile = get_profile("standard")
    results = _rules_by_name(evaluate_texture_files(
        [{"name": "T_good", "copied_path": str(good)}], profile))
    assert results["textures.packaged_valid"].status == "passed"
    results = _rules_by_name(evaluate_texture_files([
        {"name": "T_good", "copied_path": str(good)},
        {"name": "T_huge", "copied_path": str(huge)},
        {"name": "T_broken", "copied_path": str(broken)},
    ], profile))
    assert results["textures.packaged_valid"].status == "failed"
    assert results["textures.packaged_resolution"].status == "failed"
    assert evaluate_texture_files([], profile)[0].status == "skipped"


def test_evaluate_export_result(tmp_path):
    good = tmp_path / "crate.fbx"
    good.write_bytes(fbx_bytes())
    results = _rules_by_name(evaluate_export_result({"ok": True, "path": str(good)}, good, "fbx"))
    assert results["export.tool_response"].status == "passed"
    assert results["export.mesh_file"].status == "passed"

    failed = _rules_by_name(evaluate_export_result(
        {"ok": False, "error_type": "export_failed", "error": "boom"}, None, "fbx"))
    assert failed["export.blender_export"].status == "failed"
    unreachable = _rules_by_name(evaluate_export_result(
        {"ok": False, "error_type": "bridge_unreachable", "error": "down"}, None, "fbx"))
    assert unreachable["export.blender_export"].status == "blocked"

    bad_file = tmp_path / "bad.fbx"
    bad_file.write_bytes(b"garbage")
    corrupt = _rules_by_name(evaluate_export_result({"ok": True}, bad_file, "fbx"))
    assert corrupt["export.mesh_file"].status == "failed"
    missing = _rules_by_name(evaluate_export_result({"ok": True}, None, "fbx"))
    assert missing["export.mesh_file"].status == "failed"
    assert evaluate_export_result(None, None, "fbx")[0].status == "blocked"
