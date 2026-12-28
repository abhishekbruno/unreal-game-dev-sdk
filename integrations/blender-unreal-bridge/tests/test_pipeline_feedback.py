"""Two-way validation: issue classification, correction requests, report
semantics and the bounded FeedbackLoop. Pure logic, no Blender or Unreal."""

from __future__ import annotations

import pytest

from blender_asset_mcp.pipeline.feedback import (
    MAX_RETRIES_HARD_CAP,
    AttemptOutcome,
    FeedbackLoop,
    Issue,
    ReportError,
    auto_fixable_issues,
    build_correction_requests,
    classify_import_issue,
    evaluate_import_report,
    issues_from_rules,
    normalize_import_report,
)
from blender_asset_mcp.pipeline.manifest import new_manifest
from blender_asset_mcp.pipeline.rules import RuleResult

from pipeline_fakes import make_import_report


def _manifest(fingerprint="a" * 64):
    manifest = new_manifest("crate_01", "prop", "Props",
                            quality_profile="standard", export_format="fbx")
    manifest["fingerprint"] = fingerprint
    manifest["files"]["textures"] = [{"name": "T_crate_01_BaseColor",
                                      "path": "Textures/T_crate_01_BaseColor.png",
                                      "role": "basecolor"}]
    return manifest


def _request(*, collision_expected=True, lods=3, parent=None):
    return {
        "asset_name": "crate_01",
        "fingerprint": "a" * 64,
        "folders": {"root": "/Game/GeneratedAssets/Props/crate_01"},
        "mesh": {"object_path": "/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"},
        "textures": [{"name": "T_crate_01_BaseColor",
                      "object_path": "/Game/GeneratedAssets/Props/crate_01/Textures/T_crate_01_BaseColor"}],
        "materials": [{"name": "M_wood", "object_path": "/Game/GeneratedAssets/Props/crate_01/Materials/MI_wood",
                       "parent_material": parent}],
        "collision": {"mode": "from_ucx_in_fbx" if collision_expected else "none",
                      "expected": collision_expected},
        "lods": {"enabled": lods > 1, "count": lods, "levels": []},
    }


# ===========================================================================
# Blender rules -> issues
# ===========================================================================

def test_passed_and_skipped_rules_produce_no_issues():
    rules = [RuleResult("a", "geometry", "passed", "ok"),
             RuleResult("b", "textures", "skipped", "none")]
    assert issues_from_rules(rules) == []


def test_rule_issue_ownership_severity_and_hints():
    rules = [
        RuleResult("geometry.transforms_applied", "geometry", "failed",
                   "Unapplied transforms", details={"objects": ["SM_crate_01"]}),
        RuleResult("naming.mesh_objects", "naming", "warning", "Rename mesh"),
        RuleResult("blender.connection", "geometry", "blocked", "Blender unreachable",
                   owner="environment"),
        RuleResult("geometry.not_evaluated", "geometry", "blocked", "not evaluated",
                   owner="environment"),
        RuleResult("custom.rule", "geometry", "failed", "custom", owner="blender"),
    ]
    issues = {i.code: i for i in issues_from_rules(rules)}
    transforms = issues["geometry.transforms_applied"]
    assert transforms.owner == "blender"
    assert transforms.target_mcp == "blender"
    assert transforms.severity == "error" and transforms.blocking
    assert transforms.suggested_tools == ["apply_transforms"]
    assert transforms.action == "fix_and_reexport"
    assert transforms.actionable is True
    assert transforms.details == {"objects": ["SM_crate_01"]}
    # Warnings are non-blocking.
    naming = issues["naming.mesh_objects"]
    assert naming.severity == "warning" and not naming.blocking
    assert naming.suggested_tools == ["rename_object"]
    # Connection issues always belong to the environment.
    connection = issues["blender.connection"]
    assert connection.owner == "environment"
    assert connection.severity == "blocked"
    assert connection.target_mcp is None
    assert connection.actionable is False
    assert issues["geometry.not_evaluated"].owner == "environment"
    # Unknown Blender rules still point at the blender MCP but have no hints.
    assert issues["custom.rule"].suggested_tools == []
    assert issues["custom.rule"].target_mcp == "blender"


def test_auto_fixable_issues_are_only_the_safe_subset():
    rules = [
        RuleResult("geometry.transforms_applied", "geometry", "failed", "x",
                   details={"objects": ["A"]}),
        RuleResult("geometry.negative_scale", "geometry", "failed", "x"),
        RuleResult("uv.uv_maps", "uv", "failed", "x", details={"objects": ["A"]}),
        RuleResult("geometry.ngons", "geometry", "failed", "x"),
        RuleResult("geometry.triangle_budget", "geometry", "failed", "x"),
        RuleResult("naming.mesh_objects", "naming", "warning", "x"),
    ]
    auto = auto_fixable_issues(issues_from_rules(rules))
    assert sorted(i.code for i in auto) == [
        "geometry.negative_scale", "geometry.transforms_applied", "uv.uv_maps"]


def test_warning_issues_are_not_auto_fixable_even_if_hinted():
    issue = Issue(code="geometry.transforms_applied", stage="blender_validation:geometry",
                  message="warn", owner="blender", severity="warning")
    assert auto_fixable_issues([issue]) == []


# ===========================================================================
# Correction requests
# ===========================================================================

def test_correction_requests_group_by_owner_and_target_mcp():
    issues = issues_from_rules([
        RuleResult("geometry.transforms_applied", "geometry", "failed", "Apply transforms",
                   details={"objects": ["SM_crate_01"]}, remediation="Object > Apply"),
        RuleResult("uv.uv_maps", "uv", "failed", "Missing UVs"),
        RuleResult("geometry.ngons", "geometry", "failed", "Remove n-gons"),
        RuleResult("naming.textures", "naming", "warning", "Rename textures"),
    ]) + [
        classify_import_issue("mesh_import_failed", "FBX import failed"),
        classify_import_issue("destination_has_dirty_packages", "Dirty packages"),
    ]
    requests = build_correction_requests(issues, "crate_01")
    by_owner = {r["owner"]: r for r in requests}
    assert set(by_owner) == {"blender", "unreal", "environment"}

    blender = by_owner["blender"]
    assert blender["id"] == "crate_01-cr-1"
    assert blender["target_mcp"] == "blender"
    assert blender["action"] == "fix_and_reexport"
    assert blender["auto_fixable"] is True
    assert blender["auto_fixable_codes"] == ["geometry.transforms_applied", "uv.uv_maps"]
    assert blender["manual_codes"] == ["geometry.ngons", "naming.textures"]
    assert blender["issue_codes"] == [
        "geometry.ngons", "geometry.transforms_applied", "naming.textures", "uv.uv_maps"]
    # Suggested tools are merged without duplicates, in issue order.
    assert blender["suggested_tools"] == [
        "apply_transforms", "smart_uv_project", "unwrap_selected",
        "triangulate_mesh", "execute_blender_python"]
    assert len(blender["instructions"]) == 4
    assert "Remedy: Object > Apply" in blender["instructions"][0]
    assert blender["issues"][0]["owner"] == "blender"

    unreal = by_owner["unreal"]
    assert unreal["target_mcp"] == "unreal-mcp"
    assert unreal["action"] == "reimport"
    assert unreal["auto_fixable"] is False
    assert unreal["auto_fixable_codes"] == []
    assert unreal["manual_codes"] == ["mesh_import_failed"]

    env = by_owner["environment"]
    assert env["target_mcp"] is None
    assert env["action"] == "operator_action"


def test_correction_requests_include_warnings_and_issue_validates_fields():
    warnings = [Issue(code="w", stage="s", message="m", owner="unreal", severity="warning")]
    requests = build_correction_requests(warnings, "crate_01")
    assert len(requests) == 1 and requests[0]["issue_codes"] == ["w"]
    assert requests[0]["target_mcp"] == "unreal-mcp"
    # Unknown severity/owner values are normalized, never trusted blindly.
    weird = Issue(code="x", stage="s", message="m", owner="gremlins", severity="fatal")
    assert weird.owner == "environment" and weird.severity == "error"
    assert weird.target_mcp is None
    # Round-trips through dict.
    assert Issue.from_dict(weird.to_dict()).to_dict() == weird.to_dict()


# ===========================================================================
# Import report classification and semantics
# ===========================================================================

@pytest.mark.parametrize("code,owner,target,severity,stage,action,actionable", [
    ("mesh_import_failed", "unreal", "unreal-mcp", "error", "unreal_import", "reimport", True),
    ("texture_import_failed", "unreal", "unreal-mcp", "error", "unreal_import", "reimport", True),
    ("mesh_missing_after_import", "unreal", "unreal-mcp", "error",
     "unreal_verification", "reimport", True),
    ("lod_count_mismatch", "unreal", "unreal-mcp", "warning",
     "unreal_verification", "reimport", False),
    ("mesh_empty_geometry", "blender", "blender", "error", "unreal_verification",
     "fix_and_reexport", True),
    ("collision_missing_after_import", "blender", "blender", "error",
     "unreal_verification", "fix_and_reexport", True),
    ("source_texture_missing", "blender", "blender", "error", "unreal_import",
     "fix_and_reexport", True),
    ("destination_not_clean", "environment", None, "error", "unreal_import",
     "operator_action", False),
    ("unreal_python_unavailable", "environment", None, "error", "unreal_import",
     "operator_action", False),
    ("import_blocked", "environment", None, "blocked", "unreal_import",
     "operator_action", False),
    ("report_fingerprint_mismatch", "environment", None, "error",
     "unreal_verification", "operator_action", False),
    ("material_not_assigned", "unreal", "unreal-mcp", "warning",
     "unreal_verification", "reimport", False),
])
def test_classify_import_issue_maps_owner_and_severity(code, owner, target, severity, stage,
                                                      action, actionable):
    issue = classify_import_issue(code, "message")
    assert issue.owner == owner
    assert issue.target_mcp == target
    assert issue.severity == severity
    assert issue.stage == stage
    assert issue.action == action
    assert issue.actionable is actionable


def test_classify_unknown_import_code_uses_hints_conservatively():
    issue = classify_import_issue("some_new_unreal_error", "boom", owner_hint="blender",
                                  severity_hint="warning", details={"x": 1})
    assert issue.owner == "blender"
    assert issue.severity == "warning"
    assert issue.details == {"x": 1}
    assert issue.suggested_tools == []
    # Unknown owner hints fall back to unreal (not silently to environment).
    assert classify_import_issue("x", "y", owner_hint="gremlins").owner == "unreal"
    # Unknown severity hints fall back to error.
    assert classify_import_issue("x", "y", severity_hint="fatal").severity == "error"


def test_normalize_import_report_rejects_bad_shapes():
    with pytest.raises(ReportError, match="JSON object"):
        normalize_import_report([])
    for bad in ({}, {"status": "ok"}, {"status": None}, {"status": "import_requested"}):
        with pytest.raises(ReportError, match="needs a 'status'"):
            normalize_import_report(bad)
    with pytest.raises(ReportError, match="'issues' must be a list"):
        normalize_import_report({"status": "verified", "issues": "nope"})
    assert normalize_import_report({"status": "verified"})["status"] == "verified"


def test_clean_report_has_no_issues():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request)
    assert evaluate_import_report(manifest, report, request) == []


def test_report_with_warnings_only_is_not_blocking():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request, status="warning", issues=[
        {"code": "texture_settings_warning", "message": "sRGB already set"}])
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["texture_settings_warning"]
    assert issues[0].severity == "warning" and not issues[0].blocking


def test_fingerprint_mismatch_is_detected():
    manifest = _manifest("a" * 64)
    request = _request()
    report = make_import_report(manifest, request)
    report["fingerprint"] = "b" * 64
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["report_fingerprint_mismatch"]
    assert issues[0].owner == "environment"
    assert issues[0].details["manifest_fingerprint"] == "a" * 64


def test_missing_or_failed_mesh_is_detected():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request, mesh_overrides={"imported": False})
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["mesh_missing_after_import"]
    # If the script already reported mesh_import_failed, don't double-report.
    report["issues"].append({"code": "mesh_import_failed", "message": "FBX failed"})
    issues = evaluate_import_report(manifest, report, request)
    assert sorted(i.code for i in issues) == ["mesh_import_failed"]
    assert issues[0].owner == "unreal"


def test_missing_and_failed_textures_are_detected():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request, textures=[])
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["texture_missing_after_import"]
    assert issues[0].owner == "unreal"

    report = make_import_report(manifest, request, textures=[
        {"name": "T_crate_01_BaseColor", "imported": False}])
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["texture_import_failed"]
    # A script-reported failure for the same texture is not duplicated.
    report["issues"].append({"code": "texture_import_failed",
                             "message": "Texture 'T_crate_01_BaseColor' could not be imported"})
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["texture_import_failed"]


def test_material_instance_expectations_only_apply_when_parent_configured():
    manifest = _manifest()
    # No parent material configured -> an absent instance is fine (no MIs).
    report = make_import_report(manifest, _request(parent=None))
    assert evaluate_import_report(manifest, report, _request(parent=None)) == []

    request = _request(parent="/Game/Materials/M_WoodMaster")
    report = make_import_report(manifest, request)
    # Fake report says instance_created True because parent is set; now claim it wasn't.
    report["materials"][0]["instance_created"] = False
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["material_instance_missing"]
    assert issues[0].owner == "unreal"

    report = make_import_report(manifest, request)
    report["materials"][0]["assigned_slots"] = []
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["material_not_assigned"]
    assert issues[0].severity == "warning"

    # Script-produced issues suppress the synthetic duplicates.
    report["materials"][0]["instance_created"] = False
    report["issues"].append({"code": "material_instance_failed",
                             "message": "Material instance for 'M_wood' failed"})
    assert [i.code for i in evaluate_import_report(manifest, report, request)] == [
        "material_instance_failed"]


def test_collision_expectation_attributes_owner_by_policy():
    manifest = _manifest()
    request = _request(collision_expected=True)
    report = make_import_report(manifest, request)
    report["mesh"]["collision"] = {"total": 0, "convex": 0, "box": 0}
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["collision_missing_after_import"]
    # from_ucx_in_fbx -> the Blender side failed to deliver UCX geometry.
    assert issues[0].owner == "blender"
    assert issues[0].details == {"collision_policy": "from_ucx_in_fbx"}

    fallback = _request(collision_expected=True)
    fallback["collision"]["mode"] = "convex_fallback"
    issues = evaluate_import_report(manifest, report, fallback)
    assert issues[0].owner == "unreal"

    # No collision expected -> zero collision is fine.
    none = _request(collision_expected=False)
    assert evaluate_import_report(manifest, report, none) == []


def test_lod_count_mismatch_is_a_warning():
    manifest = _manifest()
    request = _request(lods=3)
    report = make_import_report(manifest, request, mesh_overrides={"lods": 1})
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["lod_count_mismatch"]
    assert issues[0].severity == "warning"
    # Single-LOD requests never complain.
    one = _request(lods=1)
    assert evaluate_import_report(manifest, make_import_report(manifest, one), one) == []


def test_save_failures_are_reported_even_when_status_claims_success():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request, save_failures=["/Game/GeneratedAssets/Props/crate_01/Meshes/SM_crate_01"])
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["asset_save_failed"]
    assert issues[0].owner == "unreal"
    assert "SM_crate_01" in issues[0].message


def test_failed_or_blocked_status_without_details_gets_a_generic_issue():
    manifest = _manifest()
    request = _request()
    failed = make_import_report(manifest, request, status="failed")
    issues = evaluate_import_report(manifest, failed, request)
    assert [i.code for i in issues] == ["import_failed"]
    blocked = make_import_report(manifest, request, status="blocked")
    issues = evaluate_import_report(manifest, blocked, request)
    assert [i.code for i in issues] == ["import_blocked"]
    assert issues[0].severity == "blocked"


def test_skipped_unchanged_report_skips_verification_checks():
    manifest = _manifest()
    request = _request()
    report = make_import_report(manifest, request, status="skipped_unchanged",
                                mesh_overrides={"imported": False}, textures=[])
    assert evaluate_import_report(manifest, report, request) == []
    # But a fingerprint mismatch still counts.
    report["fingerprint"] = "c" * 64
    issues = evaluate_import_report(manifest, report, request)
    assert [i.code for i in issues] == ["report_fingerprint_mismatch"]


# ===========================================================================
# FeedbackLoop
# ===========================================================================

def _blocking_blender_issue():
    return issues_from_rules([
        RuleResult("geometry.transforms_applied", "geometry", "failed", "Apply transforms",
                   details={"objects": ["SM_crate_01"]})])[0]


def test_feedback_loop_construction_validates_retry_budget():
    assert FeedbackLoop().max_retries == 2
    assert FeedbackLoop(0).max_retries == 0
    assert FeedbackLoop(MAX_RETRIES_HARD_CAP).max_retries == 5
    for bad in (-1, 6, True, "2", 1.5):
        with pytest.raises(ValueError):
            FeedbackLoop(bad)  # type: ignore[arg-type]


def test_loop_passes_immediately():
    calls = []
    loop = FeedbackLoop(max_retries=3)
    report = loop.run(lambda attempt: (calls.append(attempt), AttemptOutcome("verified", [], {}))[1])
    assert calls == [0]
    payload = report.to_dict()
    assert report.ok is True
    assert payload["status"] == "passed"
    assert payload["attempts"] == 1
    assert payload["max_retries"] == 3
    assert payload["retry_budget_remaining"] == 3
    assert payload["issues"] == [] and payload["correction_requests"] == []
    assert "without blocking" in payload["stopped_reason"]
    assert payload["history"][0]["attempt"] == 1


def test_loop_passes_with_warnings():
    warning = classify_import_issue("lod_count_mismatch", "only 1 LOD")
    report = FeedbackLoop(2).run(lambda a: AttemptOutcome("verified", [warning], {}))
    assert report.status == "passed_with_warnings"
    assert report.ok is True
    assert [i.code for i in report.issues] == ["lod_count_mismatch"]
    assert report.to_dict()["correction_requests"] == []


def test_loop_stops_awaiting_verification_without_issues():
    report = FeedbackLoop(2).run(lambda a: AttemptOutcome("awaiting_verification", [], {"x": 1}))
    assert report.status == "awaiting_verification"
    assert report.ok is False
    assert "verification is pending" in report.stopped_reason
    assert report.attempts == 1


def test_loop_without_handler_returns_needs_corrections_without_retrying():
    calls = []

    def step(attempt):
        calls.append(attempt)
        return AttemptOutcome("failed", [_blocking_blender_issue()], {"asset_name": "crate_01"})

    report = FeedbackLoop(3).run(step)
    assert calls == [0]
    assert report.status == "needs_corrections"
    assert report.attempts == 1
    assert report.to_dict()["retry_budget_remaining"] == 3
    cr = report.correction_requests[0]
    assert cr["asset_name"] == "crate_01"
    assert cr["target_mcp"] == "blender"
    assert cr["auto_fixable_codes"] == ["geometry.transforms_applied"]


def test_loop_retries_until_handler_applies_then_succeeds():
    outcomes = [
        AttemptOutcome("failed", [_blocking_blender_issue()], {"asset_name": "crate_01"}),
        AttemptOutcome("verified", [], {"asset_name": "crate_01"}),
    ]
    seen_corrections = []

    def step(attempt):
        return outcomes[attempt]

    def handler(corrections):
        seen_corrections.append([c["owner"] for c in corrections])
        return {"applied": True, "actions": [{"tool": "apply_transforms", "ok": True}]}

    report = FeedbackLoop(2).run(step, on_corrections=handler)
    assert report.status == "passed"
    assert report.attempts == 2
    assert report.to_dict()["retry_budget_remaining"] == 1
    assert seen_corrections == [["blender"]]
    assert report.history[0]["correction_handler"]["applied"] is True


def test_loop_stops_when_handler_applies_nothing():
    def handler(corrections):
        return {"applied": False, "reason": "No automatically fixable Blender issue remains."}

    report = FeedbackLoop(3).run(
        lambda a: AttemptOutcome("failed", [_blocking_blender_issue()], {}),
        on_corrections=handler)
    assert report.status == "needs_corrections"
    assert report.attempts == 1
    assert "No automatically fixable" in report.stopped_reason
    # A handler that returns None is treated the same way.
    report = FeedbackLoop(3).run(
        lambda a: AttemptOutcome("failed", [_blocking_blender_issue()], {}),
        on_corrections=lambda c: None)
    assert report.status == "needs_corrections"


def test_loop_is_hard_bounded_by_one_plus_max_retries():
    calls = []
    handler_calls = []

    def step(attempt):
        calls.append(attempt)
        return AttemptOutcome("failed", [_blocking_blender_issue()], {"asset_name": "crate_01"})

    def handler(corrections):
        handler_calls.append(1)
        return {"applied": True, "actions": [{"tool": "apply_transforms", "ok": True}]}

    report = FeedbackLoop(2).run(step, on_corrections=handler)
    assert calls == [0, 1, 2]  # 1 initial attempt + 2 retries
    assert len(handler_calls) == 2  # no handler call after the final attempt
    assert report.status == "retries_exhausted"
    assert report.attempts == 3
    assert report.to_dict()["retry_budget_remaining"] == 0
    assert "retry budget of 2 exhausted" in report.stopped_reason
    assert len(report.history) == 3
    assert len(report.correction_requests) == 1

    # max_retries=0 means exactly one attempt and no handler call.
    calls.clear()
    handler_calls.clear()
    report = FeedbackLoop(0).run(step, on_corrections=handler)
    assert calls == [0] and handler_calls == []
    assert report.status == "retries_exhausted"
    assert report.attempts == 1
    assert "1 attempt(s)" in report.stopped_reason


def test_loop_never_exceeds_hard_cap_of_five_retries():
    calls = []
    report = FeedbackLoop(5).run(
        lambda a: (calls.append(a), AttemptOutcome("failed", [_blocking_blender_issue()], {}))[1],
        on_corrections=lambda c: {"applied": True})
    assert calls == [0, 1, 2, 3, 4, 5]
    assert report.status == "retries_exhausted"
    assert report.attempts == 6


def test_loop_blocks_on_environment_issues_without_retrying():
    env_issue = classify_import_issue("unreal_python_unavailable", "no unreal module")
    calls = []

    def step(attempt):
        calls.append(attempt)
        return AttemptOutcome("blocked", [env_issue], {})

    report = FeedbackLoop(3).run(step, on_corrections=lambda c: {"applied": True})
    assert calls == [0]
    assert report.status == "blocked"
    assert report.attempts == 1
    assert report.correction_requests[0]["owner"] == "environment"
    assert "operator/environment" in report.stopped_reason


def test_loop_issue_without_retryable_target_stops_immediately():
    issue = Issue(code="mystery", stage="s", message="m", owner="environment",
                  target_mcp=None, actionable=False)
    report = FeedbackLoop(2).run(lambda a: AttemptOutcome("failed", [issue], {}))
    # Environment-owned issues are always reported as blocked, never retried.
    assert report.status == "blocked"
    assert report.attempts == 1
    assert report.correction_requests[0]["owner"] == "environment"
