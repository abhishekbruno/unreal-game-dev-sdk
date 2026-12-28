"""End-to-end orchestrator tests with fake Blender and Unreal gateways.

The "scripted" Unreal gateway below executes the pipeline's generated Unreal
Python script against ``SimulatedUnrealModule`` (see pipeline_fakes), so the
whole request -> script -> report -> ingest path is exercised without Unreal
Editor. This is a simulation, not proof of behaviour inside real Unreal.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from blender_asset_mcp.pipeline.config import PipelineConfig, UnrealGatewayConfig
from blender_asset_mcp.pipeline.directories import LibraryError
from blender_asset_mcp.pipeline.feedback import ReportError
from blender_asset_mcp.pipeline.manifest import ManifestError, load_manifest
from blender_asset_mcp.pipeline.pipeline import AssetPipeline
from blender_asset_mcp.pipeline.unreal_gateway import UnconfiguredUnrealGateway

from pipeline_fakes import (
    FakeBlender,
    FakeUnrealGateway,
    SimulatedUnrealModule,
    gateway_probe,
    import_tool,
    make_image,
    make_import_report,
    make_object,
    run_generated_script,
    write_png,
)


def cfg_for(tmp_path, **overrides):
    workspace = tmp_path / "ws"
    return PipelineConfig(
        workspace_root=workspace, library_root=workspace / "library",
        unreal_content_root="/Game/GeneratedAssets", default_profile="standard",
        max_retries=2, unreal=UnrealGatewayConfig(), **overrides)


def texture_images(tmp_path, asset_name="crate_01", material="M_wood"):
    path = write_png(tmp_path / "textures" / f"T_{asset_name}_BaseColor.png", 128, 128)
    return [make_image(f"T_{asset_name}_BaseColor", path, materials=[material])]


def scripted_unreal(on_run=None, *, call_ok=True, call_error=None):
    """Fake gateway whose import tool executes the generated script."""
    calls = []

    def on_call(name, arguments):
        calls.append((name, arguments))
        request_path = arguments.get("request_path")
        if request_path:
            request_file = __import__("pathlib").Path(request_path)
            request = json.loads(request_file.read_text(encoding="utf-8"))
            script = request_file.with_suffix(".py")
            sim = SimulatedUnrealModule()
            if on_run is not None:
                on_run(sim, request)
            code = run_generated_script(script, sim, argv=[str(request_file)])
        else:
            code = None
        if call_error is not None:
            return {"ok": False, "error_type": "tool_error", "error": call_error}
        if not call_ok:
            return {"ok": True, "result": {"simulated": True, "script_exit_code": code}}
        return {"ok": True, "result": {"simulated": True, "script_exit_code": code,
                                       "request": arguments}}

    gateway = FakeUnrealGateway(
        gateway_probe([import_tool("unreal_import_asset", "request_path")]),
        on_call=on_call)
    gateway.script_calls = calls
    return gateway


def make(tmp_path, *, images=None, unreal=None, **fake_kwargs):
    cfg = cfg_for(tmp_path)
    blender = FakeBlender(cfg.workspace_root, **({"images": images} if images is not None
                                                 else {}), **fake_kwargs)
    pipeline = AssetPipeline(cfg, blender=blender, unreal=unreal or FakeUnrealGateway())
    return pipeline, blender, cfg


def read_log(cfg):
    path = cfg.log_file
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# ===========================================================================
# status / introspection
# ===========================================================================

def test_status_is_offline_by_default_and_probes_only_on_request(tmp_path):
    pipeline, blender, cfg = make(tmp_path)
    status = pipeline.status()
    assert status["ok"] is True
    assert status["config"]["unreal_content_root"] == "/Game/GeneratedAssets"
    assert [p["name"] for p in status["profiles"]] == [
        "prototype", "standard", "high", "cinematic"]
    assert status["assets"] == 0
    assert "blender" not in status and "unreal" not in status
    assert blender.calls == []
    assert pipeline.unreal.probes == 0

    checked = pipeline.status(check_blender=True, check_unreal=True)
    assert checked["blender"] == {"ok": True, "error": None, "error_type": None}
    assert checked["unreal"]["ok"] is True
    assert checked["unreal"]["tool_names"] == ["unreal_import_asset"]
    assert blender.called("ping_blender") == [{}]
    assert pipeline.unreal.probes == 1


def test_status_reports_unreachable_blender_and_broken_gateway(tmp_path):
    class BrokenGateway:
        def probe(self):
            raise RuntimeError("gateway crashed")

        def call_tool(self, name, arguments):  # pragma: no cover
            raise AssertionError

    pipeline, _, _ = make(tmp_path, unreal=BrokenGateway(), offline=True)
    status = pipeline.status(check_blender=True, check_unreal=True)
    assert status["blender"]["ok"] is False
    assert status["blender"]["error_type"] == "bridge_unreachable"
    assert status["unreal"]["ok"] is False
    assert status["unreal"]["error_type"] == "gateway_error"
    assert "gateway crashed" in status["unreal"]["error"]
    # status never crashes and still returns ok=True (the status call worked).
    assert status["ok"] is True
    # Unconfigured gateway reports honestly.
    pipeline2, _, _ = make(tmp_path, unreal=UnconfiguredUnrealGateway())
    assert pipeline2.status(check_unreal=True)["unreal"]["policy"] == "not_configured"


def test_get_manifest_and_list_assets(tmp_path):
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path))
    exported = pipeline.export_asset("crate_01", "prop")
    got = pipeline.get_manifest("crate_01")
    assert got["ok"] is True
    assert got["manifest"]["asset_name"] == "crate_01"
    assert got["manifest"]["fingerprint"] == exported["fingerprint"]
    assert got["asset_dir"].endswith(os.path.join("Assets", "Props", "crate_01"))
    # Works without an asset_type hint and ignores category casing.
    assert pipeline.get_manifest("crate_01", "Props")["category"] == "Props"

    listed = pipeline.list_assets()
    assert listed["count"] == 1
    entry = listed["assets"][0]
    assert entry["asset_name"] == "crate_01"
    assert entry["asset_type"] == "prop"
    assert entry["category"] == "Props"
    assert entry["validation_overall"] == "passed"
    assert entry["import_status"] == "not_requested"
    assert entry["mesh"] == "Meshes/crate_01.fbx"
    assert entry["texture_count"] == 1 and entry["material_count"] == 1
    assert entry["fingerprint"] == exported["fingerprint"]
    assert pipeline.list_assets("Props")["count"] == 1
    assert pipeline.list_assets("Environment")["count"] == 0

    with pytest.raises(LibraryError):
        pipeline.get_manifest("missing_asset")
    with pytest.raises((LibraryError, ManifestError)):
        pipeline.get_manifest("crate_01", "character")
    with pytest.raises(LibraryError):
        pipeline.list_assets("Weapons")


# ===========================================================================
# validate -> export -> plan -> request -> ingest
# ===========================================================================

def test_full_happy_path_through_scripted_unreal_gateway(tmp_path):
    fake_unreal = scripted_unreal()
    pipeline, blender, cfg = make(tmp_path, images=texture_images(tmp_path),
                                  unreal=fake_unreal)

    validated = pipeline.validate_asset("crate_01", "prop")
    assert validated["ok"] is True and validated["overall"] == "passed"
    assert validated["blender_connected"] is True
    assert validated["stages"]["export"] == "skipped"
    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.validation_report_path("blender").is_file()
    # Validation alone never exports.
    assert not (paths.meshes / "crate_01.fbx").exists()
    assert fake_unreal.probes == 0 and fake_unreal.calls == []

    exported = pipeline.export_asset("crate_01", "prop")
    assert exported["ok"] is True and exported["status"] == "passed"
    assert exported["files"]["mesh"] == "Meshes/crate_01.fbx"
    assert fake_unreal.probes == 0

    requested = pipeline.request_unreal_import("crate_01", "prop")
    assert requested["ok"] is True
    assert requested["status"] == "import_requested"
    assert requested["executed"] is True
    assert requested["tool"] == "unreal_import_asset"
    assert requested["import_status"] == "verified"
    assert requested["ingest"]["ok"] is True
    assert requested["ingest"]["report_status"] == "verified"
    assert requested["report_status"] == "verified"
    assert requested["issues"] == []
    assert "verification report was recorded" in requested["message"]
    assert fake_unreal.probes == 1
    assert fake_unreal.calls == [("unreal_import_asset", {
        "request_path": str(paths.import_request_path)})]
    assert paths.import_report_path.is_file()

    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "verified"
    assert manifest["unreal"]["fingerprint"] == exported["fingerprint"]
    assert manifest["unreal"]["imported_fingerprint"] == exported["fingerprint"]
    assert manifest["unreal"]["destination"] == "/Game/GeneratedAssets/Props/crate_01"
    assert manifest["unreal"]["mesh_object_path"] == (
        "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01")
    assert manifest["unreal"]["gateway"]["status"] == "import_requested"
    assert manifest["unreal"]["gateway"]["executed"] is True
    assert manifest["unreal"]["gateway"]["tool"] == "unreal_import_asset"
    assert manifest["unreal"]["result"]["mesh_imported"] is True
    assert manifest["unreal"]["result"]["textures_imported"] == 1
    assert manifest["unreal"]["result"]["material_instances_created"] == 0
    assert manifest["unreal"]["issues"] == []
    events = [h["event"] for h in manifest["history"]]
    assert events == [
        "validation_started", "validation_completed",
        "export_started", "export_completed",
        "unreal_import_planned", "unreal_import_requested",
        "unreal_report_recorded",
    ]
    assert paths.validation_report_path("unreal").is_file()

    listed = pipeline.list_assets()["assets"][0]
    assert listed["import_status"] == "verified"
    assert listed["destination"] == "/Game/GeneratedAssets/Props/crate_01"

    # Structured JSONL log captured every stage.
    log = read_log(cfg)
    assert all("ts" in row and "event" in row for row in log)
    event_names = [row["event"] for row in log]
    for expected in ("validation_completed", "export_completed", "unreal_import_planned",
                     "unreal_import_request", "unreal_report_ingested"):
        assert expected in event_names, expected
    request_log = [r for r in log if r["event"] == "unreal_import_request"][-1]
    assert request_log["asset"] == "crate_01"
    assert request_log["status"] == "import_requested"
    assert request_log["executed"] is True


def test_request_without_configured_gateway_reports_not_configured(tmp_path):
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path),
                          unreal=UnconfiguredUnrealGateway())
    pipeline.export_asset("crate_01", "prop")
    result = pipeline.request_unreal_import("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "not_configured"
    assert result["error_type"] == "not_configured"
    assert result["executed"] is False
    assert result["import_status"] == "not_configured"
    assert result["ingest"] is None
    paths = pipeline.library.paths("crate_01", "prop")
    # The operator-ready artifacts still exist.
    assert paths.import_request_path.is_file() and paths.import_script_path.is_file()
    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "not_configured"
    assert manifest["unreal"]["gateway"]["executed"] is False
    assert manifest["unreal"]["gateway"]["status"] == "not_configured"
    assert manifest["history"][-1]["event"] == "unreal_import_not_configured"


def test_request_blocked_by_read_only_gateway_policy(tmp_path):
    read_only = FakeUnrealGateway(gateway_probe([
        {"name": "get_editor_context", "description": "Read-only inspection.",
         "inputSchema": {"type": "object", "properties": {}}}]))
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path), unreal=read_only)
    pipeline.export_asset("crate_01", "prop")
    result = pipeline.request_unreal_import("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "blocked_by_gateway"
    assert result["error_type"] == "import_not_allowed_by_gateway"
    assert result["executed"] is False
    assert result["import_status"] == "blocked_by_gateway"
    assert result["ingest"] is None
    assert "fail-closed" in result["message"]
    assert read_only.calls == []
    manifest = load_manifest(pipeline.library.paths("crate_01", "prop").manifest_path)
    assert manifest["unreal"]["import_status"] == "blocked_by_gateway"
    assert manifest["unreal"]["gateway"]["tool_names"] == ["get_editor_context"]
    assert manifest["history"][-1]["event"] == "unreal_import_blocked_by_gateway"


def test_request_failure_from_gateway_tool_is_recorded_with_issue(tmp_path):
    failing = scripted_unreal(call_error="Unreal Editor is compiling shaders.")
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path), unreal=failing)
    pipeline.export_asset("crate_01", "prop")
    result = pipeline.request_unreal_import("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert result["executed"] is True
    assert result["import_status"] == "failed"
    assert result["tool"] == "unreal_import_asset"
    assert result["ingest"] is None
    manifest = load_manifest(pipeline.library.paths("crate_01", "prop").manifest_path)
    issues = manifest["unreal"]["issues"]
    assert len(issues) == 1
    assert issues[0]["code"] == "import_failed"
    assert issues[0]["owner"] == "unreal" and issues[0]["target_mcp"] == "unreal-mcp"
    assert "compiling shaders" in issues[0]["message"]
    assert manifest["unreal"]["gateway"]["error_type"] == "tool_error"
    assert manifest["history"][-1]["event"] == "unreal_import_request_failed"


def test_request_does_not_ingest_a_stale_report_it_did_not_produce(tmp_path):
    gateway = FakeUnrealGateway(
        gateway_probe([import_tool("unreal_import_asset", "request_path")]),
        call_result={"ok": True, "result": {"accepted": True}})
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path), unreal=gateway)
    exported = pipeline.export_asset("crate_01", "prop")
    paths = pipeline.library.paths("crate_01", "prop")
    planned = pipeline.plan_unreal_import("crate_01", "prop")
    # An old report from an earlier import sits next to the plan.
    stale = make_import_report(load_manifest(paths.manifest_path), planned["request"])
    stale["fingerprint"] = "0" * 64
    paths.import_report_path.write_text(json.dumps(stale), encoding="utf-8")
    old_time = time.time() - 3600
    os.utime(paths.import_report_path, (old_time, old_time))

    result = pipeline.request_unreal_import("crate_01", "prop")
    assert result["status"] == "import_requested"
    assert result["ingest"] is None
    assert result["import_status"] == "import_requested"
    manifest = load_manifest(paths.manifest_path)
    # The old report was not ingested: no fingerprint-mismatch failure appears.
    assert manifest["unreal"]["import_status"] == "import_requested"
    assert manifest["unreal"]["imported_fingerprint"] is None
    assert manifest["unreal"]["issues"] == []
    assert manifest["fingerprint"] == exported["fingerprint"]


def test_request_replaces_stale_report_when_planning_a_new_import(tmp_path):
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path))
    pipeline.export_asset("crate_01", "prop")
    planned = pipeline.plan_unreal_import("crate_01", "prop")
    paths = pipeline.library.paths("crate_01", "prop")
    report = make_import_report(load_manifest(paths.manifest_path), planned["request"],
                                status="failed", issues=[
                                    {"code": "mesh_import_failed", "message": "old failure"}])
    paths.import_report_path.write_text(json.dumps(report), encoding="utf-8")

    replanned = pipeline.plan_unreal_import("crate_01", "prop")
    assert replanned["ok"] is True
    # The new asset is not verified yet, so the old failed report is discarded.
    assert not paths.import_report_path.exists()
    assert load_manifest(paths.manifest_path)["unreal"]["import_status"] == "planned"


def test_request_refuses_when_validation_not_passed(tmp_path):
    fake_unreal = FakeUnrealGateway()
    pipeline, _, _ = make(tmp_path, unreal=fake_unreal,
                          objects=[make_object("SM_crate_01", transforms_applied=False)])
    pipeline.export_asset("crate_01", "prop")
    result = pipeline.request_unreal_import("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "blocked_by_validation"
    assert result["error_type"] == "validation_not_passed"
    assert fake_unreal.probes == 0 and fake_unreal.calls == []


def test_planning_without_export_raises_library_error(tmp_path):
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path))
    with pytest.raises(LibraryError, match="No manifest"):
        pipeline.plan_unreal_import("crate_01", "prop")


# ===========================================================================
# Import report ingestion
# ===========================================================================

def _planned(tmp_path, **fake_kwargs):
    pipeline, blender, cfg = make(tmp_path, images=texture_images(tmp_path), **fake_kwargs)
    pipeline.export_asset("crate_01", "prop")
    planned = pipeline.plan_unreal_import("crate_01", "prop")
    paths = pipeline.library.paths("crate_01", "prop")
    return pipeline, paths, planned


def test_ingest_report_missing_returns_report_missing(tmp_path):
    pipeline, paths, _ = _planned(tmp_path)
    result = pipeline.ingest_import_report("crate_01", "prop")
    assert result["ok"] is False
    assert result["status"] == "report_missing"
    assert result["error_type"] == "report_missing"
    assert result["asset_name"] == "crate_01"
    assert result["report_path"] == str(paths.import_report_path)
    assert "pipeline_record_import_result" in result["message"]


def test_ingest_report_inline_and_by_external_path(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"])

    # By default the canonical report path is used.
    paths.import_report_path.write_text(json.dumps(report), encoding="utf-8")
    by_file = pipeline.ingest_import_report("crate_01", "prop")
    assert by_file["ok"] is True and by_file["status"] == "verified"
    assert by_file["overall"] == "passed"
    assert by_file["blocking_issue_count"] == 0 and by_file["warning_count"] == 0
    assert by_file["issues"] == [] and by_file["correction_requests"] == []
    assert by_file["manifest_fingerprint"] == by_file["report_fingerprint"] == manifest["fingerprint"]
    assert by_file["imported_fingerprint"] == manifest["fingerprint"]
    assert by_file["destination"] == "/Game/GeneratedAssets/Props/crate_01"
    assert by_file["message"] == "Unreal verification passed with import_status 'verified'."

    # Inline report object (no file written) is accepted and stored canonically.
    paths.import_report_path.unlink()
    by_inline = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert by_inline["ok"] is True
    assert paths.import_report_path.is_file()
    assert json.loads(paths.import_report_path.read_text(encoding="utf-8")) == report

    # External report file (relative to the asset dir or absolute) is copied in.
    external = paths.root / "extra" / "report.json"
    external.parent.mkdir(parents=True)
    report2 = dict(report, executed_at="2026-02-02T00:00:00Z")
    external.write_text(json.dumps(report2), encoding="utf-8")
    paths.import_report_path.unlink()
    by_path = pipeline.ingest_import_report("crate_01", "prop",
                                            report_path="extra/report.json")
    assert by_path["ok"] is True
    assert json.loads(paths.import_report_path.read_text(encoding="utf-8"))["executed_at"] == \
        "2026-02-02T00:00:00Z"
    validation = json.loads(
        paths.validation_report_path("unreal").read_text(encoding="utf-8"))
    assert validation["overall"] == "passed"
    assert validation["import_status"] == "verified"
    assert validation["report_path"] == "Manifests/crate_01.unreal_report.json"


def test_ingest_report_with_warnings_is_verified_with_warning_overall(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"], status="warning", issues=[
        {"code": "texture_settings_warning", "message": "compression could not be set"}])
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert result["ok"] is True
    assert result["status"] == "verified"
    assert result["overall"] == "warning"
    assert result["warning_count"] == 1 and result["blocking_issue_count"] == 0
    assert result["issues"][0]["code"] == "texture_settings_warning"
    assert result["issues"][0]["owner"] == "unreal"
    assert result["correction_requests"][0]["action"] == "reimport"
    assert "1 warning(s)" in result["message"]


def test_ingest_report_failures_are_attributed_and_actionable(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(
        manifest, planned["request"], status="failed",
        mesh_overrides={"imported": False, "collision": {"total": 0}},
        textures=[])
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert result["ok"] is False
    assert result["status"] == "failed"
    assert result["overall"] == "failed"
    codes = {i["code"]: i for i in result["issues"]}
    assert "mesh_import_failed" in codes or "mesh_missing_after_import" in codes
    assert "texture_missing_after_import" in codes
    assert codes["texture_missing_after_import"]["owner"] == "unreal"
    assert codes["texture_missing_after_import"]["target_mcp"] == "unreal-mcp"
    assert result["correction_requests"][0]["target_mcp"] == "unreal-mcp"
    assert result["correction_requests"][0]["action"] == "reimport"
    assert "failed with" in result["message"]
    saved = load_manifest(paths.manifest_path)
    assert saved["unreal"]["import_status"] == "failed"
    assert saved["unreal"]["imported_fingerprint"] is None
    assert saved["unreal"]["issues"] == result["issues"]
    assert saved["history"][-1]["event"] == "unreal_report_recorded"
    assert saved["history"][-1]["import_status"] == "failed"


def test_ingest_report_with_wrong_fingerprint_is_a_failure(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"])
    report["fingerprint"] = "f" * 64
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert result["ok"] is False
    assert result["status"] == "failed"
    issue = result["issues"][0]
    assert issue["code"] == "report_fingerprint_mismatch"
    assert issue["owner"] == "environment"
    assert issue["actionable"] is False
    assert result["correction_requests"][0]["target_mcp"] is None
    assert result["correction_requests"][0]["action"] == "operator_action"
    assert "failed with 1 blocking issue(s)" in result["message"]
    assert load_manifest(paths.manifest_path)["unreal"]["imported_fingerprint"] is None


def test_ingest_blocked_report_stays_blocked(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"], status="blocked", issues=[
        {"code": "destination_not_clean", "message": "folder has foreign assets",
         "owner": "environment"}])
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert result["ok"] is False
    assert result["status"] == "blocked"
    assert result["overall"] == "blocked"
    assert result["issues"][0]["code"] == "destination_not_clean"
    assert "No automatic retry" in result["message"]


def test_ingest_skipped_unchanged_report(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"], status="skipped_unchanged",
                                textures=[], mesh_overrides={"imported": False})
    report["existing_assets"] = ["/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"]
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    assert result["ok"] is True
    assert result["status"] == "skipped_unchanged"
    assert result["overall"] == "passed"
    assert result["issues"] == []
    saved = load_manifest(paths.manifest_path)
    assert saved["unreal"]["import_status"] == "skipped_unchanged"
    assert saved["unreal"]["imported_fingerprint"] == manifest["fingerprint"]
    assert saved["unreal"]["result"]["existing_assets"] == 1


def test_ingest_requests_not_matching_manifest_are_ignored_for_semantic_checks(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    manifest = load_manifest(paths.manifest_path)
    report = make_import_report(manifest, planned["request"])
    # Corrupt the stored request fingerprint: it no longer describes this import.
    request = json.loads(paths.import_request_path.read_text(encoding="utf-8"))
    request["fingerprint"] = "b" * 64
    request["collision"]["expected"] = True
    paths.import_request_path.write_text(json.dumps(request), encoding="utf-8")
    report["mesh"]["collision"] = {"total": 0}
    result = pipeline.ingest_import_report("crate_01", "prop", report=report)
    # Without a matching request the collision expectation is not enforced.
    assert result["ok"] is True and result["issues"] == []


def test_ingest_invalid_reports_raise_report_error(tmp_path):
    pipeline, paths, planned = _planned(tmp_path)
    for bad in ([], {"status": "bogus"}, {"issues": []}):
        with pytest.raises(ReportError):
            pipeline.ingest_import_report("crate_01", "prop", report=bad)
    paths.import_report_path.write_text("{not json", encoding="utf-8")
    with pytest.raises(Exception):
        pipeline.ingest_import_report("crate_01", "prop")
    with pytest.raises(LibraryError, match="No manifest"):
        pipeline.ingest_import_report("never_exported", "prop", report={"status": "verified"})


# ===========================================================================
# Bounded feedback loop
# ===========================================================================

def test_feedback_loop_happy_path_ends_verified_and_persists_report(tmp_path):
    fake_unreal = scripted_unreal()
    pipeline, blender, cfg = make(tmp_path, images=texture_images(tmp_path),
                                  unreal=fake_unreal)
    result = pipeline.run_feedback_loop("crate_01", "prop")
    assert result["ok"] is True
    assert result["status"] == "passed"
    assert result["attempts"] == 1
    assert result["max_retries"] == 2
    assert result["retry_budget_remaining"] == 2
    assert result["issues"] == [] and result["correction_requests"] == []
    assert result["asset_name"] == "crate_01" and result["asset_type"] == "prop"
    assert result["import_status"] == "verified"
    assert result["report_status"] == "verified"
    assert "next_step" not in result
    history = result["history"]
    assert len(history) == 1
    assert history[0]["attempt"] == 1 and history[0]["status"] == "verified"
    assert history[0]["summary"]["unreal"]["status"] == "import_requested"
    assert history[0]["summary"]["unreal"]["import_status"] == "verified"
    assert len(history[0]["summary"]["fingerprint"]) == 64
    assert history[0]["summary"]["unreal"]["destination"] == (
        "/Game/GeneratedAssets/Props/crate_01")
    assert history[0]["summary"]["fingerprint"] == load_manifest(
        pipeline.library.paths("crate_01", "prop").manifest_path)["fingerprint"]

    paths = pipeline.library.paths("crate_01", "prop")
    feedback_file = paths.validation / "crate_01.feedback_loop.json"
    assert result["report_path"] == str(feedback_file)
    assert result["manifest_path"] == str(paths.manifest_path)
    on_disk = json.loads(feedback_file.read_text(encoding="utf-8"))
    assert on_disk["status"] == "passed" and on_disk["attempts"] == 1
    manifest = load_manifest(paths.manifest_path)
    assert manifest["unreal"]["import_status"] == "verified"
    assert manifest["feedback"]["status"] == "passed"
    assert manifest["feedback"]["attempts"] == 1
    assert manifest["feedback"]["report_path"] == "Validation/crate_01.feedback_loop.json"
    assert manifest["feedback"]["correction_requests"] == []
    assert manifest["history"][-1]["event"] == "feedback_loop_finished"
    log = read_log(cfg)
    attempts = [r for r in log if r["event"] == "feedback_attempt"]
    assert attempts and attempts[-1]["outcome"] == "verified"
    assert any(r["event"] == "feedback_loop_finished" and r["status"] == "passed" for r in log)


def test_feedback_loop_auto_fix_applies_transforms_and_then_verifies(tmp_path):
    fake_unreal = scripted_unreal()
    pipeline, blender, _ = make(
        tmp_path, images=texture_images(tmp_path), unreal=fake_unreal,
        objects=[make_object("SM_crate_01", transforms_applied=False)])
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True, max_retries=2)
    assert result["ok"] is True, result
    assert result["status"] == "passed"
    assert result["attempts"] == 2
    assert result["retry_budget_remaining"] == 1
    first, second = result["history"]
    assert first["status"] == "failed"
    assert [i["code"] for i in first["issues"]] == [
        "geometry.transforms_applied", "export.not_attempted"]
    assert first["correction_handler"]["applied"] is True
    # Every correction targets Blender; only the safe subset is auto-fixable.
    assert first["correction_handler"]["actions"][0]["tool"] == "apply_transforms"
    assert first["correction_handler"]["actions"] == [{
        "tool": "apply_transforms", "params": {"names": ["SM_crate_01"]},
        "ok": True, "error": None}]
    assert second["status"] == "verified"
    assert result["issues"] == []
    assert len(blender.called("apply_transforms")) == 1
    assert blender.called("apply_transforms")[0]["names"] == ["SM_crate_01"]
    assert blender.called("apply_transforms")[0]["location"] is False
    # The exporter was only invoked on the successful second attempt.
    assert len(blender.called("export_fbx")) == 1
    assert len(fake_unreal.calls) == 1
    manifest = load_manifest(pipeline.library.paths("crate_01", "prop").manifest_path)
    assert manifest["unreal"]["import_status"] == "verified"


def test_feedback_loop_without_auto_fix_returns_correction_requests(tmp_path):
    pipeline, blender, _ = make(
        tmp_path, images=texture_images(tmp_path),
        objects=[make_object("SM_crate_01", transforms_applied=False)])
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=False)
    assert result["ok"] is False
    assert result["status"] == "needs_corrections"
    assert result["attempts"] == 1
    assert blender.called("apply_transforms") == []
    cr = result["correction_requests"]
    assert len(cr) == 1
    assert cr[0]["target_mcp"] == "blender"
    assert cr[0]["auto_fixable"] is True
    assert cr[0]["auto_fixable_codes"] == ["geometry.transforms_applied"]
    assert result["issues"][0]["details"]["objects"] == ["SM_crate_01"]
    manifest = load_manifest(pipeline.library.paths("crate_01", "prop").manifest_path)
    assert manifest["feedback"]["status"] == "needs_corrections"
    assert manifest["feedback"]["correction_requests"][0]["target_mcp"] == "blender"
    assert "next_step" not in result


def test_feedback_loop_reports_exhausted_budget_when_fix_does_not_help(tmp_path):
    calls = {"n": 0}

    class NoopTransforms(FakeBlender):
        def _tool_apply_transforms(self, names=None, **kwargs):
            calls["n"] += 1
            return {"ok": True, "objects": list(names or [])}

    cfg = cfg_for(tmp_path)
    blender = NoopTransforms(cfg.workspace_root, images=texture_images(tmp_path),
                             objects=[make_object("SM_crate_01", transforms_applied=False)])
    pipeline = AssetPipeline(cfg, blender=blender, unreal=FakeUnrealGateway())
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True, max_retries=1)
    assert result["status"] == "retries_exhausted"
    assert result["ok"] is False
    assert result["attempts"] == 2  # 1 initial + 1 retry, never more
    assert result["retry_budget_remaining"] == 0
    assert calls["n"] == 1  # fix applied once, then budget exhausted
    assert result["correction_requests"][0]["target_mcp"] == "blender"
    assert "retry budget of 1 exhausted" in result["stopped_reason"]
    assert [h["status"] for h in result["history"]] == ["failed", "failed"]


def test_feedback_loop_never_retries_beyond_hard_cap(tmp_path):
    pipeline, blender, _ = make(
        tmp_path, images=texture_images(tmp_path),
        objects=[make_object("SM_crate_01", transforms_applied=False)])
    with pytest.raises(ValueError, match="between 0 and 5"):
        pipeline.run_feedback_loop("crate_01", "prop", max_retries=6)
    with pytest.raises(ValueError):
        pipeline.run_feedback_loop("crate_01", "prop", max_retries=-1)
    assert blender.called("analyze_game_asset") == []  # rejected before any work


def test_feedback_loop_with_max_retries_zero_makes_single_attempt(tmp_path):
    pipeline, blender, _ = make(
        tmp_path, images=texture_images(tmp_path),
        objects=[make_object("SM_crate_01", transforms_applied=False)])
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True, max_retries=0)
    assert result["status"] == "retries_exhausted"
    assert result["attempts"] == 1
    assert blender.called("apply_transforms") == []
    assert len(blender.called("analyze_game_asset")) == 1


def test_feedback_loop_planned_only_awaits_verification_without_probing(tmp_path):
    fake_unreal = FakeUnrealGateway()
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path), unreal=fake_unreal)
    result = pipeline.run_feedback_loop("crate_01", "prop", execute_unreal=False)
    assert result["ok"] is False
    assert result["status"] == "awaiting_verification"
    assert result["attempts"] == 1
    assert result["issues"] == []
    assert "pipeline_request_unreal_import" in result["next_step"]
    assert fake_unreal.probes == 0 and fake_unreal.calls == []
    assert result["history"][0]["summary"]["unreal"]["status"] == "planned_only"
    paths = pipeline.library.paths("crate_01", "prop")
    assert paths.import_request_path.is_file() and paths.import_script_path.is_file()
    assert not paths.import_report_path.exists()


def test_feedback_loop_with_unconfigured_gateway_explains_manual_step(tmp_path):
    cfg = cfg_for(tmp_path)
    cfg = cfg.with_overrides(unreal=UnrealGatewayConfig())
    blender = FakeBlender(cfg.workspace_root, images=texture_images(tmp_path))
    pipeline = AssetPipeline(cfg, blender=blender)  # real factory -> unconfigured
    result = pipeline.run_feedback_loop("crate_01", "prop")
    assert result["status"] == "awaiting_verification"
    assert result["attempts"] == 1
    assert result["history"][0]["summary"]["unreal"]["status"] == "not_configured"
    assert "No live Unreal MCP import capability" in result["next_step"]
    assert "pipeline_record_import_result" in result["next_step"]
    manifest = load_manifest(pipeline.library.paths("crate_01", "prop").manifest_path)
    assert manifest["unreal"]["import_status"] == "not_configured"


def test_feedback_loop_gateway_request_failure_is_retryable_unreal_issue(tmp_path):
    failing = scripted_unreal(call_error="Editor busy")
    pipeline, blender, _ = make(tmp_path, images=texture_images(tmp_path), unreal=failing)
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True)
    assert result["status"] == "needs_corrections"
    assert result["attempts"] == 1
    cr = result["correction_requests"][0]
    assert cr["owner"] == "unreal" and cr["target_mcp"] == "unreal-mcp"
    assert cr["auto_fixable"] is False
    # No Blender-side fix exists for an Unreal-side failure, so no retry happened.
    assert len(blender.called("export_fbx")) == 1
    assert len(failing.calls) == 1


def test_feedback_loop_retries_unreal_failure_until_verified(tmp_path):
    state = {"calls": 0}

    def on_run(sim, request):
        state["calls"] += 1
        if state["calls"] == 1:
            sim.fail_import_suffixes = {".fbx"}  # first import fails in Unreal

    gateway = scripted_unreal(on_run=on_run)
    pipeline, _, _ = make(tmp_path, images=texture_images(tmp_path), unreal=gateway)
    # auto_fix=False => no handler, so the loop stops after classifying.
    first = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=False)
    assert first["status"] == "needs_corrections"
    issue = first["issues"][0]
    assert issue["code"] == "mesh_import_failed"
    assert issue["owner"] == "unreal" and issue["target_mcp"] == "unreal-mcp"
    # Re-running the loop is the operator/agent-driven retry: now it verifies.
    second = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=False)
    assert second["status"] == "passed"
    assert second["attempts"] == 1
    assert state["calls"] == 2


def test_feedback_loop_blocked_when_blender_unreachable(tmp_path):
    pipeline, blender, _ = make(tmp_path, offline=True)
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True)
    assert result["status"] == "blocked"
    assert result["ok"] is False
    assert result["attempts"] == 1
    assert result["correction_requests"][0]["owner"] == "environment"
    assert result["correction_requests"][0]["target_mcp"] is None
    issue_codes = {i["code"] for i in result["issues"]}
    assert "blender.connection" in issue_codes
    assert blender.called("export_fbx") == []
    assert "Blender" not in result.get("next_step", "")


def test_feedback_loop_auto_fix_handles_uv_projection(tmp_path):
    fake_unreal = scripted_unreal()
    pipeline, blender, _ = make(
        tmp_path, images=texture_images(tmp_path), unreal=fake_unreal,
        objects=[make_object("SM_crate_01", has_uvs=False)])
    result = pipeline.run_feedback_loop("crate_01", "prop", auto_fix=True, max_retries=1)
    assert result["status"] == "passed", result
    assert result["attempts"] == 2
    calls = blender.called("smart_uv_project")
    assert len(calls) == 1
    assert calls[0] == {"names": ["SM_crate_01"], "angle_limit": 66.0, "island_margin": 0.02}
    assert result["history"][0]["correction_handler"]["actions"][0]["tool"] == "smart_uv_project"
