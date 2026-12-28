"""MCP tool-layer tests for the 9 pipeline_* tools.

The real Blender bridge and Unreal gateway are never contacted: the pipeline
engine is replaced by a recording stub, or (for the lazy-construction test) the
environment points at a temporary workspace with no Unreal gateway configured.
"""

from __future__ import annotations

import asyncio

import pytest

from blender_asset_mcp.app import mcp
from blender_asset_mcp.pipeline.config import ConfigError, PipelineConfig
from blender_asset_mcp.pipeline.directories import LibraryError
from blender_asset_mcp.pipeline.export_pipeline import ExportFormatError
from blender_asset_mcp.pipeline.feedback import ReportError
from blender_asset_mcp.pipeline.manifest import ManifestError
from blender_asset_mcp.pipeline.pipeline import AssetPipeline
from blender_asset_mcp.pipeline.profiles import ProfileError
from blender_asset_mcp.pipeline.unreal_gateway import (
    StdioMcpGateway,
    UnconfiguredUnrealGateway,
)
from blender_asset_mcp.pipeline.unreal_import import ImportPlanError
from blender_asset_mcp.tools import pipeline as pipeline_tools

PIPELINE_TOOLS = {
    "pipeline_status",
    "pipeline_validate_asset",
    "pipeline_export_asset",
    "pipeline_plan_unreal_import",
    "pipeline_request_unreal_import",
    "pipeline_record_import_result",
    "pipeline_run_feedback_loop",
    "pipeline_get_manifest",
    "pipeline_list_assets",
}


def _tools():
    return {t.name: t for t in asyncio.run(mcp.list_tools())}


# ===========================================================================
# Registration and discovery
# ===========================================================================

def test_pipeline_tools_are_registered_once_on_the_existing_server():
    tools = asyncio.run(mcp.list_tools())
    names = [t.name for t in tools]
    assert len(names) == len(set(names))
    assert len(tools) == 135
    assert {n for n in names if n.startswith("pipeline_")} == PIPELINE_TOOLS
    # The existing single-purpose tools are still exposed untouched.
    for existing in ("analyze_game_asset", "validate_game_asset", "export_fbx",
                     "export_glb", "export_gltf", "ping_blender", "get_scene_info"):
        assert existing in names
    # No duplicate server/tool namespace was introduced.
    assert not any(n.startswith("blender_asset_pipeline_") for n in names)


def test_pipeline_tools_have_useful_descriptions():
    tools = _tools()
    for name in PIPELINE_TOOLS:
        description = (tools[name].description or "").strip()
        assert len(description) >= 60, name
    assert "existing* Unreal MCP" in tools["pipeline_request_unreal_import"].description
    assert "bounded" in tools["pipeline_run_feedback_loop"].description
    assert "Read-only" in tools["pipeline_status"].description
    assert "Read-only" in tools["pipeline_get_manifest"].description


def test_pipeline_tool_schemas_are_typed_and_documented():
    tools = _tools()
    for name in PIPELINE_TOOLS:
        schema = tools[name].input_schema
        assert schema["type"] == "object"
        assert schema["properties"]
        for prop, spec in schema["properties"].items():
            assert spec.get("description"), f"{name}.{prop} lacks a description"
            assert "type" in spec or "anyOf" in spec or "$ref" in spec, f"{name}.{prop}"

    validate = tools["pipeline_validate_asset"].input_schema
    assert validate["required"] == ["asset_name", "asset_type"]
    asset_name = validate["properties"]["asset_name"]
    assert asset_name["type"] == "string"
    assert asset_name["pattern"] == r"^[a-z][a-z0-9_]{1,63}$"
    assert (asset_name["minLength"], asset_name["maxLength"]) == (2, 64)
    assert "profile" in validate["properties"] and "objects" in validate["properties"]
    # asset_type is documented as an enum-like choice in its description.
    assert "environment" in validate["properties"]["asset_type"]["description"]

    export = tools["pipeline_export_asset"].input_schema
    assert export["required"] == ["asset_name", "asset_type"]
    assert export["properties"]["asset_format"]["default"] == "fbx"
    assert "fbx" in export["properties"]["asset_format"]["description"]
    assert export["properties"]["overwrite"]["default"] is True
    # Optional tri-state overrides accept null or bool.
    def _allows_null_and_bool(spec):
        variants = spec.get("anyOf", [spec])
        types = {v.get("type") for v in variants}
        return {"boolean", "null"} <= types
    assert _allows_null_and_bool(export["properties"]["export_animations"])
    assert _allows_null_and_bool(export["properties"]["export_tangents"])

    status = tools["pipeline_status"].input_schema
    assert status["properties"]["check_blender"]["default"] is False
    assert status["properties"]["check_unreal"]["default"] is False
    assert not status.get("required")

    plan = tools["pipeline_plan_unreal_import"].input_schema
    for key in ("ue_version", "rendering_api", "nanite", "parent_materials",
                "allow_overwrite", "force_reimport", "build_lods"):
        assert key in plan["properties"]
    assert plan["properties"]["allow_overwrite"]["default"] is True
    assert plan["properties"]["nanite"]["default"] is False
    assert "never enabled automatically" in plan["properties"]["nanite"]["description"]

    record = tools["pipeline_record_import_result"].input_schema
    assert record["required"] == ["asset_name", "asset_type"]
    assert "report" in record["properties"] and "report_path" in record["properties"]

    loop = tools["pipeline_run_feedback_loop"].input_schema
    retries = loop["properties"]["max_retries"]
    retries_int = [v for v in retries.get("anyOf", [retries]) if v.get("type") == "integer"][0]
    assert retries_int["minimum"] == 0 and retries_int["maximum"] == 5
    assert "0..5" in retries["description"]
    assert loop["properties"]["auto_fix"]["default"] is False
    assert loop["properties"]["execute_unreal"]["default"] is True
    assert loop["properties"]["asset_format"]["default"] == "fbx"


# ===========================================================================
# _dispatch: argument forwarding
# ===========================================================================

class RecordingEngine:
    def __init__(self, result=None, error=None):
        self.calls = []
        self._result = result if result is not None else {"ok": True, "sentinel": True}
        self._error = error

    def __getattr__(self, method):
        def call(**kwargs):
            self.calls.append((method, kwargs))
            if self._error is not None:
                raise self._error
            return dict(self._result)
        return call


@pytest.fixture
def engine(monkeypatch):
    engine = RecordingEngine()
    monkeypatch.setattr(pipeline_tools, "_pipeline", lambda: engine)
    return engine


def test_status_tool_forwards_flags_and_defaults_off(engine):
    assert pipeline_tools.pipeline_status() == {"ok": True, "sentinel": True}
    pipeline_tools.pipeline_status(check_blender=True, check_unreal=True)
    assert engine.calls == [
        ("status", {"check_blender": False, "check_unreal": False}),
        ("status", {"check_blender": True, "check_unreal": True}),
    ]


def test_validate_tool_maps_profile_alias(engine):
    pipeline_tools.pipeline_validate_asset("crate_01", "prop")
    pipeline_tools.pipeline_validate_asset("crate_01", "prop", profile="high",
                                           objects=["SM_crate_01"])
    assert engine.calls == [
        ("validate_asset", {"asset_name": "crate_01", "asset_type": "prop",
                            "profile_name": None, "objects": None}),
        ("validate_asset", {"asset_name": "crate_01", "asset_type": "prop",
                            "profile_name": "high", "objects": ["SM_crate_01"]}),
    ]


def test_export_tool_defaults(engine):
    pipeline_tools.pipeline_export_asset("crate_01", "prop")
    pipeline_tools.pipeline_export_asset(
        "crate_01", "character", profile="cinematic", asset_format="glb",
        objects=["SK_hero"], export_animations=False, export_tangents=True,
        overwrite=False)
    assert engine.calls[0] == ("export_asset", {
        "asset_name": "crate_01", "asset_type": "prop", "profile_name": None,
        "asset_format": "fbx", "objects": None, "export_animations": None,
        "export_tangents": None, "overwrite": True})
    assert engine.calls[1][1]["asset_format"] == "glb"
    assert engine.calls[1][1]["profile_name"] == "cinematic"
    assert engine.calls[1][1]["overwrite"] is False
    assert engine.calls[1][1]["export_animations"] is False
    assert engine.calls[1][1]["export_tangents"] is True


def test_plan_and_request_tools_map_nanite_alias_and_defaults(engine):
    pipeline_tools.pipeline_plan_unreal_import("crate_01", "prop")
    pipeline_tools.pipeline_request_unreal_import(
        "crate_01", "prop", profile="high", ue_version="5.8.4", rendering_api="dx12",
        nanite=True, parent_materials={"M_wood": "/Game/Materials/M_WoodMaster"},
        allow_overwrite=False, force_reimport=True, build_lods=False)
    expected_common = {
        "asset_name": "crate_01", "asset_type": "prop", "profile_name": None,
        "ue_version": None, "rendering_api": None, "nanite_requested": False,
        "parent_materials": None, "allow_overwrite": True,
        "force_reimport": False, "build_lods": True,
    }
    assert engine.calls[0] == ("plan_unreal_import", expected_common)
    assert engine.calls[1] == ("request_unreal_import", {
        "asset_name": "crate_01", "asset_type": "prop", "profile_name": "high",
        "ue_version": "5.8.4", "rendering_api": "dx12", "nanite_requested": True,
        "parent_materials": {"M_wood": "/Game/Materials/M_WoodMaster"},
        "allow_overwrite": False, "force_reimport": True, "build_lods": False,
    })


def test_record_tool_forwards_report_or_path(engine):
    pipeline_tools.pipeline_record_import_result("crate_01", "prop")
    pipeline_tools.pipeline_record_import_result(
        "crate_01", "prop", report={"status": "verified"},
        report_path="extra/report.json")
    assert engine.calls == [
        ("ingest_import_report", {"asset_name": "crate_01", "asset_type": "prop",
                                  "report": None, "report_path": None}),
        ("ingest_import_report", {"asset_name": "crate_01", "asset_type": "prop",
                                  "report": {"status": "verified"},
                                  "report_path": "extra/report.json"}),
    ]


def test_feedback_loop_tool_defaults_and_overrides(engine):
    pipeline_tools.pipeline_run_feedback_loop("crate_01", "prop")
    assert engine.calls[0] == ("run_feedback_loop", {
        "asset_name": "crate_01", "asset_type": "prop", "profile_name": None,
        "asset_format": "fbx", "objects": None, "max_retries": None,
        "auto_fix": False, "execute_unreal": True, "ue_version": None,
        "rendering_api": None, "nanite_requested": False, "parent_materials": None,
        "allow_overwrite": True, "force_reimport": False, "build_lods": True,
        "export_animations": None, "export_tangents": None, "overwrite": True,
    })
    pipeline_tools.pipeline_run_feedback_loop(
        "crate_01", "prop", profile="prototype", asset_format="gltf",
        objects=["SM_crate_01"], max_retries=0, auto_fix=True, execute_unreal=False,
        nanite=True, allow_overwrite=False, force_reimport=True, build_lods=False)
    kwargs = engine.calls[1][1]
    assert kwargs["max_retries"] == 0 and kwargs["auto_fix"] is True
    assert kwargs["execute_unreal"] is False and kwargs["nanite_requested"] is True
    assert kwargs["asset_format"] == "gltf" and kwargs["objects"] == ["SM_crate_01"]
    assert kwargs["allow_overwrite"] is False and kwargs["build_lods"] is False


def test_read_only_tools_forward_arguments(engine):
    pipeline_tools.pipeline_get_manifest("crate_01")
    pipeline_tools.pipeline_get_manifest("crate_01", "Props")
    pipeline_tools.pipeline_list_assets()
    pipeline_tools.pipeline_list_assets(category="Environment")
    assert engine.calls == [
        ("get_manifest", {"asset_name": "crate_01", "asset_type": None}),
        ("get_manifest", {"asset_name": "crate_01", "asset_type": "Props"}),
        ("list_assets", {"category": None}),
        ("list_assets", {"category": "Environment"}),
    ]


# ===========================================================================
# _dispatch: domain error -> tool result mapping
# ===========================================================================

@pytest.mark.parametrize("error,status,error_type", [
    (ImportPlanError("no exported mesh"), "not_ready", "import_plan_error"),
    (ReportError("report needs a status"), "invalid_report", "invalid_report"),
    (LibraryError("bad asset name"), "invalid_request", "invalid_parameter"),
    (ConfigError("bad content root"), "invalid_request", "invalid_parameter"),
    (ProfileError("Unknown quality profile 'ultra'"), "invalid_request", "invalid_parameter"),
    (ExportFormatError("Unsupported export format 'obj'"), "invalid_request",
     "invalid_parameter"),
    (ManifestError("corrupt manifest"), "invalid_request", "invalid_parameter"),
    (ValueError("max_retries must be between 0 and 5."), "invalid_request", "invalid_parameter"),
])
def test_domain_errors_become_structured_tool_results(monkeypatch, error, status, error_type):
    monkeypatch.setattr(pipeline_tools, "_pipeline", lambda: RecordingEngine(error=error))
    for tool, args in (
        (pipeline_tools.pipeline_validate_asset, ("crate_01", "prop")),
        (pipeline_tools.pipeline_list_assets, ()),
        (pipeline_tools.pipeline_run_feedback_loop, ("crate_01", "prop")),
    ):
        result = tool(*args)
        assert result == {"ok": False, "status": status, "error_type": error_type,
                          "error": str(error)}


def test_unexpected_errors_are_not_swallowed(monkeypatch):
    def broken_engine():
        raise RuntimeError("unexpected bug")

    monkeypatch.setattr(pipeline_tools, "_pipeline", broken_engine)
    with pytest.raises(RuntimeError, match="unexpected bug"):
        pipeline_tools.pipeline_status()


# ===========================================================================
# Lazy construction with real environment configuration (no services contacted)
# ===========================================================================

def test_pipeline_engine_is_constructed_lazily_from_environment(tmp_path, monkeypatch):
    for key in list(__import__("os").environ):
        if key.startswith("BLENDER_ASSET_") or key == "BLENDER_MCP_WORKSPACE":
            monkeypatch.delenv(key, raising=False)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(workspace))

    first = pipeline_tools._pipeline()
    assert isinstance(first, AssetPipeline)
    assert first.config.library_root == (workspace / "library").resolve()
    assert isinstance(first.unreal, UnconfiguredUnrealGateway)
    # Construction only: nothing is probed and nothing is written yet.
    assert not first.config.log_file.exists()
    assert not (workspace / "library").exists()

    # Calling status through the real engine stays offline by default.
    result = pipeline_tools.pipeline_status()
    assert result["ok"] is True
    assert result["assets"] == 0
    assert "blender" not in result and "unreal" not in result
    assert not first.config.log_file.exists()

    # Configuring an Unreal MCP command yields a stdio gateway, but the
    # process must not be spawned until a probe/request actually happens.
    monkeypatch.setenv("BLENDER_ASSET_UNREAL_MCP_COMMAND", "python")
    monkeypatch.setenv("BLENDER_ASSET_UNREAL_MCP_ARGS", '["-m", "does.not.exist"]')
    second = pipeline_tools._pipeline()
    assert isinstance(second.unreal, StdioMcpGateway)
    assert second.unreal.command == "python"
    assert second.unreal.args == ("-m", "does.not.exist")
    assert second.unreal._proc is None

    # A fresh engine is created per tool call (state lives on disk).
    assert pipeline_tools._pipeline() is not second


def test_default_config_does_not_depend_on_global_machine_state(monkeypatch, tmp_path):
    for key in list(__import__("os").environ):
        if key.startswith("BLENDER_ASSET_") or key == "BLENDER_MCP_WORKSPACE":
            monkeypatch.delenv(key, raising=False)
    cfg = PipelineConfig.from_env({})
    assert cfg.default_profile == "standard"
    assert cfg.unreal.configured is False
    assert str(cfg.library_root).endswith("library")
