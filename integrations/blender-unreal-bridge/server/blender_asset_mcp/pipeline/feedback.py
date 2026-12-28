"""Two-way validation, issue ownership and the bounded correction loop.

* Blender-side rule results and Unreal import/verification report entries become
  :class:`Issue` objects with an explicit **owner** (``blender``, ``unreal`` or
  ``environment``).
* Issues are grouped into correction requests that name the MCP that should act
  (``blender`` or the existing ``unreal-mcp``) and the existing tools that help.
* :class:`FeedbackLoop` runs attempts with a hard retry budget, so a
  misbehaving asset/gateway can never cause an infinite loop.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from .rules import RuleResult, aggregate_status

MAX_RETRIES_HARD_CAP = 5
ISSUE_SEVERITIES = ("error", "warning", "blocked")

# issue code -> (suggested existing Blender tools, safe to auto-apply via MCP)
_BLENDER_CODE_HINTS: dict[str, tuple[list[str], bool]] = {
    "geometry.mesh_present": (["create_primitive", "get_scene_info"], False),
    "geometry.triangle_budget": (["add_decimate", "apply_all_modifiers"], False),
    "geometry.vertex_budget": (["add_decimate"], False),
    "geometry.transforms_applied": (["apply_transforms"], True),
    "geometry.negative_scale": (["apply_transforms"], True),
    "geometry.non_manifold": (["mesh_cleanup", "execute_blender_python"], False),
    "geometry.ngons": (["triangulate_mesh"], False),
    "geometry.degenerate_faces": (["mesh_cleanup"], False),
    "geometry.loose_vertices": (["mesh_cleanup"], False),
    "uv.uv_maps": (["smart_uv_project", "unwrap_selected"], True),
    "materials.assignment": (["create_material", "assign_material"], False),
    "materials.material_budget": (["remove_material"], False),
    "textures.missing_file": (["execute_blender_python"], False),
    "textures.unreadable": (["execute_blender_python"], False),
    "textures.resolution_budget": (["execute_blender_python"], False),
    "textures.packed_not_verified": (["execute_blender_python"], False),
    "textures.packed_not_packaged": (["execute_blender_python"], False),
    "textures.not_packaged": (["execute_blender_python"], False),
    "textures.unverified_relative_path": (["execute_blender_python"], False),
    "naming.mesh_objects": (["rename_object"], False),
    "naming.collision": (["rename_object"], False),
    "naming.lods": (["create_lod", "rename_object"], False),
    "naming.materials": (["create_material"], False),
    "naming.textures": (["execute_blender_python"], False),
    "export.blender_export": (["export_fbx", "export_glb"], False),
    "export.mesh_file": (["export_fbx", "export_glb"], False),
    "validation.tool_unavailable": (["validate_game_asset"], False),
}

# Unreal import / verification issue code -> (owner, suggested tools, retryable)
_IMPORT_CODE_MAP: dict[str, tuple[str, list[str], bool]] = {
    "texture_import_failed": ("unreal", [], True),
    "mesh_import_failed": ("unreal", [], True),
    "fbx_options_failed": ("unreal", [], True),
    "static_mesh_subsystem_unavailable": ("unreal", [], True),
    "lod_setup_failed": ("unreal", [], True),
    "lod_count_mismatch": ("unreal", [], False),
    "collision_fallback_failed": ("unreal", [], True),
    "collision_fallback_unavailable": ("unreal", [], False),
    "material_instance_failed": ("unreal", [], True),
    "material_assign_failed": ("unreal", [], True),
    "mesh_verification_failed": ("unreal", [], True),
    "asset_save_failed": ("unreal", [], True),
    "unhandled_exception": ("unreal", [], True),
    "nanite_enable_failed": ("unreal", [], True),
    "texture_settings_warning": ("unreal", [], False),
    "nanite_not_supported_for_skeletal": ("unreal", [], False),
    "mesh_missing_after_import": ("unreal", [], True),
    "texture_missing_after_import": ("unreal", [], True),
    "material_instance_missing": ("unreal", [], True),
    "material_not_assigned": ("unreal", [], False),
    "import_failed": ("unreal", [], True),
    "mesh_empty_geometry": ("blender", ["analyze_game_asset", "get_mesh_data"], True),
    "collision_missing_after_import": (
        "blender", ["list_collision_objects", "create_box_collision",
                    "create_convex_collision", "export_fbx"], True),
    "source_mesh_missing": ("blender", ["pipeline_export_asset"], True),
    "source_texture_missing": ("blender", ["pipeline_export_asset"], True),
    "material_parent_missing": ("environment", [], False),
    "material_parent_unconfigured": ("environment", [], False),
    "destination_not_clean": ("environment", [], False),
    "destination_has_dirty_packages": ("environment", [], False),
    "unreal_python_unavailable": ("environment", [], False),
    "unsupported_mesh_format": ("environment", [], False),
    "report_invalid": ("environment", [], False),
    "report_fingerprint_mismatch": ("environment", [], False),
    "import_not_allowed_by_gateway": ("environment", [], False),
    "import_blocked": ("environment", [], False),
}
_WARNING_DEFAULT_CODES = frozenset({
    "lod_count_mismatch", "texture_settings_warning",
    "nanite_not_supported_for_skeletal", "material_not_assigned",
    "textures.packed_not_verified", "textures.not_packaged",
    "textures.unverified_relative_path", "naming.mesh_objects",
    "naming.collision", "naming.lods", "naming.materials", "naming.textures",
    "geometry.non_manifold", "geometry.degenerate_faces",
    "geometry.loose_vertices", "validation.tool_unavailable",
})
_AUTO_FIX_OWNER = "blender"


class ReportError(ValueError):
    """The Unreal verification report is malformed."""


@dataclass
class Issue:
    code: str
    stage: str
    message: str
    owner: str
    severity: str = "error"
    details: dict = field(default_factory=dict)
    target_mcp: str | None = None
    action: str | None = None
    suggested_tools: list[str] = field(default_factory=list)
    remediation: str | None = None
    actionable: bool = True

    def __post_init__(self) -> None:
        if self.owner not in ("blender", "unreal", "environment"):
            self.owner = "environment"
        if self.severity not in ISSUE_SEVERITIES:
            self.severity = "error"
        if self.target_mcp is None:
            if self.owner == "blender":
                self.target_mcp = "blender"
            elif self.owner == "unreal":
                self.target_mcp = "unreal-mcp"

    @property
    def blocking(self) -> bool:
        return self.severity in ("error", "blocked")

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "stage": self.stage,
            "message": self.message,
            "owner": self.owner,
            "severity": self.severity,
            "details": self.details,
            "target_mcp": self.target_mcp,
            "action": self.action,
            "suggested_tools": list(self.suggested_tools),
            "remediation": self.remediation,
            "actionable": self.actionable,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Issue":
        return cls(
            code=str(data.get("code", "unknown")),
            stage=str(data.get("stage", "asset")),
            message=str(data.get("message", "")),
            owner=str(data.get("owner", "environment")),
            severity=str(data.get("severity", "error")),
            details=dict(data.get("details") or {}),
            target_mcp=data.get("target_mcp"),
            action=data.get("action"),
            suggested_tools=list(data.get("suggested_tools") or []),
            remediation=data.get("remediation"),
            actionable=bool(data.get("actionable", True)),
        )


# ---------------------------------------------------------------------------
# Blender rule results -> issues
# ---------------------------------------------------------------------------

def issues_from_rules(rules: Iterable[RuleResult]) -> list[Issue]:
    """Convert non-passing/non-skipped Blender rule results into issues."""
    issues: list[Issue] = []
    for rule in rules:
        if rule.status in ("passed", "skipped"):
            continue
        hints, auto = _BLENDER_CODE_HINTS.get(rule.rule, ([], False))
        tools = list(rule.suggested_tools or hints)
        owner = rule.owner
        if rule.rule == "blender.connection":
            owner = "environment"
        severity = "blocked" if rule.status == "blocked" else (
            "warning" if rule.status == "warning" else "error")
        actionable = owner == "blender"
        issues.append(Issue(
            code=rule.rule,
            stage=f"blender_validation:{rule.stage}",
            message=rule.message,
            owner=owner,
            severity=severity,
            details=dict(rule.details or {}),
            suggested_tools=tools,
            remediation=rule.remediation,
            actionable=actionable,
            action=("fix_and_reexport" if owner == "blender" else None),
        ))
    return issues


# ---------------------------------------------------------------------------
# Unreal verification report -> issues + semantic checks
# ---------------------------------------------------------------------------

def classify_import_issue(
    code: str,
    message: str,
    *,
    owner_hint: str | None = None,
    severity_hint: str | None = None,
    details: dict | None = None,
) -> Issue:
    mapped = _IMPORT_CODE_MAP.get(code)
    if owner_hint in ("blender", "unreal", "environment"):
        # An explicit hint from the caller who knows the context wins over the
        # generic code table (e.g. collision_missing_after_import is Blender's
        # fault for UCX exports but Unreal's when the convex fallback failed).
        owner = owner_hint
        tools, actionable = (mapped[1], mapped[2]) if mapped else ([], owner != "environment")
    elif mapped:
        owner, tools, actionable = mapped
    else:
        owner = "unreal"
        tools, actionable = [], True
    if severity_hint in ("error", "warning"):
        severity = severity_hint
    elif code in _WARNING_DEFAULT_CODES:
        severity = "warning"
    else:
        severity = "error"
    if code == "import_blocked":
        severity = "blocked"
    if owner == "blender":
        action = "fix_and_reexport"
    elif owner == "unreal":
        action = "reimport"
    else:
        action = "operator_action"
    stage = "unreal_verification" if code in (
        "mesh_missing_after_import", "texture_missing_after_import",
        "material_instance_missing", "material_not_assigned",
        "collision_missing_after_import", "lod_count_mismatch",
        "mesh_empty_geometry", "report_fingerprint_mismatch") else "unreal_import"
    return Issue(
        code=code, stage=stage, message=message, owner=owner,
        severity=severity, details=dict(details or {}),
        suggested_tools=list(tools), actionable=actionable, action=action)


def normalize_import_report(report) -> dict:
    """Validate the basic shape of a verification report."""
    if not isinstance(report, dict):
        raise ReportError("Unreal verification report must be a JSON object.")
    status = report.get("status")
    if not isinstance(status, str) or status not in (
            "verified", "warning", "failed", "blocked", "skipped_unchanged"):
        raise ReportError(
            "Unreal verification report needs a 'status' of verified, warning, "
            f"failed, blocked or skipped_unchanged; got {status!r}.")
    issues = report.get("issues", [])
    if not isinstance(issues, list):
        raise ReportError("Unreal verification report 'issues' must be a list.")
    return report


def evaluate_import_report(
    manifest: dict,
    report: dict,
    request: dict | None = None,
) -> list[Issue]:
    """Turn a Unreal verification report into classified issues.

    Besides reading the script's own issues this performs semantic checks
    against the manifest/request (mesh, textures, materials, collision, LODs,
    fingerprint, save failures) so an incomplete report cannot look like success.
    """
    report = normalize_import_report(report)
    issues: list[Issue] = []
    seen: set[tuple[str, str]] = set()

    def add(issue: Issue) -> None:
        key = (issue.code, issue.message)
        if key in seen:
            return
        seen.add(key)
        issues.append(issue)

    for raw in report.get("issues") or []:
        if not isinstance(raw, dict):
            continue
        add(classify_import_issue(
            str(raw.get("code") or "unknown_import_issue"),
            str(raw.get("message") or ""),
            owner_hint=raw.get("owner"),
            severity_hint=raw.get("severity"),
            details=raw.get("details") if isinstance(raw.get("details"), dict) else {},
        ))

    expected_fp = manifest.get("fingerprint")
    report_fp = report.get("fingerprint")
    if report_fp and expected_fp and report_fp != expected_fp:
        add(classify_import_issue(
            "report_fingerprint_mismatch",
            "The verification report describes fingerprint "
            f"{report_fp[:12]}… but the manifest fingerprint is "
            f"{expected_fp[:12]}…. Re-run the import for the current export.",
            severity_hint="error",
            details={"report_fingerprint": report_fp,
                     "manifest_fingerprint": expected_fp}))

    status = report.get("status")
    if status == "blocked" and not issues:
        add(classify_import_issue(
            "import_blocked",
            "The Unreal import script reported a blocked state without details."))
    if status == "failed" and not any(i.blocking for i in issues):
        add(classify_import_issue(
            "import_failed",
            "The Unreal import reported failure without a specific issue."))

    if status == "skipped_unchanged":
        return issues

    # Mesh verification.
    mesh_report = report.get("mesh") if isinstance(report.get("mesh"), dict) else {}
    if not mesh_report.get("imported"):
        if not any(i.code in ("mesh_import_failed", "source_mesh_missing",
                              "fbx_options_failed", "unsupported_mesh_format")
                   for i in issues):
            add(classify_import_issue(
                "mesh_missing_after_import",
                "The verification report does not confirm an imported mesh."))
    else:
        collision = mesh_report.get("collision")
        if isinstance(collision, dict) and request:
            policy = request.get("collision") or {}
            if policy.get("expected") and not collision.get("total") and not any(
                    i.code == "collision_missing_after_import" for i in issues):
                owner = ("blender" if policy.get("mode") == "from_ucx_in_fbx"
                         else "unreal")
                add(classify_import_issue(
                    "collision_missing_after_import",
                    "Collision was expected but the imported mesh has none.",
                    owner_hint=owner,
                    details={"collision_policy": policy.get("mode")}))
        if request:
            lod_policy = request.get("lods") or {}
            try:
                expected_lods = int(lod_policy.get("count", 1)) if lod_policy.get("enabled") else 1
            except (TypeError, ValueError):
                expected_lods = 1
            actual_lods = mesh_report.get("lods")
            if expected_lods > 1 and isinstance(actual_lods, int) and actual_lods < expected_lods \
                    and not any(i.code == "lod_count_mismatch" for i in issues):
                add(classify_import_issue(
                    "lod_count_mismatch",
                    f"Expected {expected_lods} LODs but the imported mesh has {actual_lods}.",
                    severity_hint="warning"))

    # Texture verification.
    reported_textures = {
        str(t.get("name")): t for t in (report.get("textures") or [])
        if isinstance(t, dict)
    }
    for tex in (manifest.get("files") or {}).get("textures") or []:
        name = str(tex.get("name") or "")
        if not name:
            continue
        entry = reported_textures.get(name)
        if entry is None:
            add(classify_import_issue(
                "texture_missing_after_import",
                f"Texture '{name}' is in the manifest but missing from the verification report.",
                details={"texture": name}))
        elif not entry.get("imported") and not any(
                i.code in ("texture_import_failed", "source_texture_missing")
                and name in i.message for i in issues):
            add(classify_import_issue(
                "texture_import_failed",
                f"Texture '{name}' was not imported.",
                details={"texture": name}))

    # Material instance verification (only when the request configured parents).
    if request:
        reported_materials = {
            str(m.get("name")): m for m in (report.get("materials") or [])
            if isinstance(m, dict)
        }
        for mat in request.get("materials") or []:
            name = str(mat.get("name") or "")
            if not mat.get("parent_material"):
                continue
            entry = reported_materials.get(name)
            if entry is None or not entry.get("instance_created"):
                if not any(i.code == "material_instance_failed" and name in i.message
                           for i in issues):
                    add(classify_import_issue(
                        "material_instance_missing",
                        f"Material instance for '{name}' was expected but not created.",
                        details={"material": name}))
            elif not entry.get("assigned_slots") and not any(
                    i.code == "material_assign_failed" for i in issues):
                add(classify_import_issue(
                    "material_not_assigned",
                    f"Material instance for '{name}' was created but not assigned "
                    "to any mesh slot.",
                    severity_hint="warning", details={"material": name}))

    # Save failures.
    for path in report.get("save_failures") or []:
        if not any(i.code == "asset_save_failed" and str(path) in i.message for i in issues):
            add(classify_import_issue(
                "asset_save_failed", f"Unreal could not save asset {path}.",
                details={"asset": path}))

    return issues


# ---------------------------------------------------------------------------
# Correction requests
# ---------------------------------------------------------------------------

def _issue_is_auto_fixable(issue: Issue) -> bool:
    if issue.owner != _AUTO_FIX_OWNER or not issue.actionable or not issue.blocking:
        return False
    hints = _BLENDER_CODE_HINTS.get(issue.code)
    return bool(hints and hints[1])


def auto_fixable_issues(issues: Iterable[Issue]) -> list[Issue]:
    """Issues the pipeline may fix itself through existing Blender MCP tools.

    Only conservative, non-destructive fixes are included (transforms and UV
    projection) and only when the issue details name the exact objects.
    """
    return [issue for issue in issues if _issue_is_auto_fixable(issue)]


def build_correction_requests(issues: Iterable[Issue], asset_name: str) -> list[dict]:
    """Group issues into actionable correction requests per target MCP/action."""
    groups: dict[tuple[str, str], list[Issue]] = {}
    for issue in issues:
        if not issue.blocking and issue.severity != "warning":
            continue
        owner = issue.owner
        if owner == "blender":
            action = "fix_and_reexport"
        elif owner == "unreal":
            action = "reimport"
        else:
            action = "operator_action"
        groups.setdefault((owner, action), []).append(issue)

    requests: list[dict] = []
    index = 0
    for (owner, action), group in groups.items():
        index += 1
        target_mcp = "blender" if owner == "blender" else (
            "unreal-mcp" if owner == "unreal" else None)
        tools: list[str] = []
        for issue in group:
            for tool in issue.suggested_tools:
                if tool not in tools:
                    tools.append(tool)
        auto_codes = sorted({i.code for i in group if _issue_is_auto_fixable(i)})
        manual_codes = sorted({i.code for i in group if not _issue_is_auto_fixable(i)})
        instructions = []
        for issue in group:
            text = f"[{issue.code}] {issue.message}"
            if issue.remediation:
                text += f" Remedy: {issue.remediation}"
            instructions.append(text)
        requests.append({
            "id": f"{asset_name}-cr-{index}",
            "asset_name": asset_name,
            "target_mcp": target_mcp,
            "owner": owner,
            "action": action,
            "auto_fixable": bool(auto_codes),
            "auto_fixable_codes": auto_codes,
            "manual_codes": manual_codes,
            "issue_codes": sorted({i.code for i in group}),
            "suggested_tools": tools,
            "instructions": instructions,
            "issues": [i.to_dict() for i in group],
        })
    return requests


# ---------------------------------------------------------------------------
# Bounded feedback loop
# ---------------------------------------------------------------------------

@dataclass
class AttemptOutcome:
    status: str
    issues: list[Issue] = field(default_factory=list)
    summary: dict = field(default_factory=dict)


@dataclass
class LoopReport:
    status: str
    attempts: int
    max_retries: int
    stopped_reason: str
    history: list[dict] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    correction_requests: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status in ("passed", "passed_with_warnings")

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "status": self.status,
            "attempts": self.attempts,
            "max_retries": self.max_retries,
            "retry_budget_remaining": max(0, self.max_retries - (self.attempts - 1)),
            "stopped_reason": self.stopped_reason,
            "issues": [i.to_dict() for i in self.issues],
            "correction_requests": self.correction_requests,
            "history": self.history,
        }


class FeedbackLoop:
    """Bounded validate -> export -> import -> verify loop.

    ``max_retries`` is the number of *additional* attempts after the first, so
    at most ``1 + max_retries`` attempts run. The budget is capped at 5.
    """

    def __init__(self, max_retries: int = 2, hard_cap: int = MAX_RETRIES_HARD_CAP):
        if isinstance(max_retries, bool) or not isinstance(max_retries, int):
            raise ValueError("max_retries must be an integer.")
        if max_retries < 0 or max_retries > hard_cap:
            raise ValueError(f"max_retries must be between 0 and {hard_cap}.")
        self.max_retries = max_retries
        self.hard_cap = hard_cap

    def run(
        self,
        step: Callable[[int], AttemptOutcome],
        *,
        on_corrections: Callable[[list[dict]], dict | None] | None = None,
    ) -> LoopReport:
        history: list[dict] = []
        attempt = 0
        asset_name = ""
        while True:
            outcome = step(attempt)
            issues = list(outcome.issues)
            asset_name = str(outcome.summary.get("asset_name") or asset_name)
            entry = {
                "attempt": attempt + 1,
                "status": outcome.status,
                "issues": [i.to_dict() for i in issues],
                "summary": outcome.summary,
            }
            history.append(entry)
            blocking = [i for i in issues if i.blocking]

            if not blocking:
                if outcome.status == "awaiting_verification":
                    return LoopReport(
                        status="awaiting_verification",
                        attempts=attempt + 1,
                        max_retries=self.max_retries,
                        stopped_reason=(
                            "Export succeeded and verification is pending; record "
                            "the Unreal verification report when the import completes."),
                        history=history, issues=issues)
                status = "passed_with_warnings" if issues else "passed"
                return LoopReport(
                    status=status, attempts=attempt + 1,
                    max_retries=self.max_retries,
                    stopped_reason=("Completed without blocking issues."
                                    if not issues else
                                    "Completed with non-blocking warnings."),
                    history=history, issues=issues)

            corrections = build_correction_requests(issues, asset_name or "asset")
            retryable = any(c["target_mcp"] for c in corrections)
            if not retryable:
                return LoopReport(
                    status="blocked" if any(
                        i.severity == "blocked" or i.owner == "environment"
                        for i in issues) else "failed",
                    attempts=attempt + 1, max_retries=self.max_retries,
                    stopped_reason=(
                        "Issues require operator/environment action; automatic "
                        "retries cannot fix them."),
                    history=history, issues=issues,
                    correction_requests=corrections)

            if attempt >= self.max_retries:
                return LoopReport(
                    status="retries_exhausted",
                    attempts=attempt + 1, max_retries=self.max_retries,
                    stopped_reason=(
                        f"Blocking issues remain after {attempt + 1} attempt(s); "
                        f"retry budget of {self.max_retries} exhausted."),
                    history=history, issues=issues,
                    correction_requests=corrections)

            if on_corrections is None:
                return LoopReport(
                    status="needs_corrections",
                    attempts=attempt + 1, max_retries=self.max_retries,
                    stopped_reason=(
                        "Correction requests were produced. Apply them through the "
                        "target MCP and run the loop again, or enable auto_fix for "
                        "the safe subset."),
                    history=history, issues=issues,
                    correction_requests=corrections)

            handler_result = on_corrections(corrections) or {}
            entry["correction_handler"] = handler_result
            if not handler_result.get("applied"):
                return LoopReport(
                    status="needs_corrections",
                    attempts=attempt + 1, max_retries=self.max_retries,
                    stopped_reason=(
                        handler_result.get("reason")
                        or "No correction could be applied automatically; see "
                           "correction_requests."),
                    history=history, issues=issues,
                    correction_requests=corrections)
            attempt += 1


__all__ = [
    "AttemptOutcome",
    "FeedbackLoop",
    "Issue",
    "LoopReport",
    "ReportError",
    "auto_fixable_issues",
    "build_correction_requests",
    "classify_import_issue",
    "evaluate_import_report",
    "issues_from_rules",
    "normalize_import_report",
]
