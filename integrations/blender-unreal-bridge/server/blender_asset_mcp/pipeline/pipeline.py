"""Asset pipeline orchestrator.

Wires the existing Blender MCP tools, the validation/export package and the
existing (optional) Unreal MCP gateway together:

    validate -> export -> plan import -> request import -> record report
             -> classify issues -> bounded correction loop

The orchestrator never changes existing MCP servers, never starts Blender or
Unreal on its own, and reports ``blocked`` / ``awaiting_verification`` states
honestly whenever a live application or a gateway policy prevents progress.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .blender_gateway import BlenderGateway, ExistingMcpBlenderGateway
from .config import PipelineConfig, default_config
from .directories import (
    AssetLibrary,
    AssetPaths,
    LibraryError,
    normalize_asset_type,
    validate_asset_name,
)
from .export_pipeline import (
    ExportOutcome,
    _validation_summary,
    call_blender_analysis,
    evaluate_blender_calls,
    safe_blender_call,
)
from .export_pipeline import export_asset as run_export_asset
from .feedback import (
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
from .logging_utils import NullLogger, StructuredLogger
from .manifest import (
    ManifestError,
    add_history,
    apply_rule_results,
    atomic_write_json,
    atomic_write_text,
    failing_rules,
    load_manifest,
    new_manifest,
    read_json,
    save_manifest,
    utc_now,
)
from .profiles import get_profile, list_profiles
from .rules import RuleResult
from .unreal_gateway import (
    UnrealGateway,
    gateway_from_config,
    request_import_via_gateway,
)
from .unreal_import import (
    ImportPlanError,
    UnrealImportPlan,
    plan_import,
    render_unreal_script,
    validate_import_request,
)

_READY_VALIDATION_STATUSES = ("passed", "warning")
_AUTO_FIX_TRANSFORM_CODES = ("geometry.transforms_applied", "geometry.negative_scale")


class AssetPipeline:
    """Stateful-by-disk orchestrator: every method reads/writes the manifest."""

    def __init__(
        self,
        config: PipelineConfig | None = None,
        *,
        blender: BlenderGateway | None = None,
        unreal: UnrealGateway | None = None,
        library: AssetLibrary | None = None,
        logger=None,
    ) -> None:
        self.config = config or default_config()
        self.library = library or AssetLibrary(self.config.library_root)
        self.blender: BlenderGateway = blender or ExistingMcpBlenderGateway()
        self.unreal: UnrealGateway = (
            unreal if unreal is not None else gateway_from_config(self.config.unreal)
        )
        if logger is None:
            logger = (
                StructuredLogger(self.config.log_file)
                if isinstance(self.config.log_file, Path)
                else NullLogger()
            )
        self.logger = logger

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    def status(self, *, check_blender: bool = False, check_unreal: bool = False) -> dict:
        payload: dict[str, Any] = {
            "ok": True,
            "config": self.config.to_dict(),
            "profiles": list_profiles(),
            "library_layout": (
                "Assets/{Environment,Characters,Props}/<asset_name>/"
                "{Materials,Textures,Meshes,Exports,Manifests,Validation}"),
            "log_file": str(self.config.log_file),
            "assets": len(self.library.list_assets()),
            "unreal_policy": (
                "The pipeline uses the existing Unreal MCP only. It probes the "
                "gateway for an import capability and never bypasses its "
                "policy; when no import is allowed it produces an operator-ready "
                "request JSON + Unreal Python script instead."),
        }
        if check_blender:
            ping = safe_blender_call(self.blender, "ping_blender")
            payload["blender"] = {
                "ok": ping.get("ok") is not False,
                "error": ping.get("error"),
                "error_type": ping.get("error_type"),
            }
        if check_unreal:
            try:
                probe = self.unreal.probe()
                if not isinstance(probe, dict):
                    raise TypeError("probe returned a non-object")
            except Exception as exc:  # noqa: BLE001 - report, never crash status
                probe = {"ok": False, "error_type": "gateway_error",
                         "error": f"{type(exc).__name__}: {exc}", "tool_names": []}
            payload["unreal"] = {
                key: probe.get(key)
                for key in ("ok", "policy", "error_type", "error", "tool_names")
            }
        return payload

    def _resolve_paths(self, asset_name: str, asset_type: str | None) -> AssetPaths:
        validate_asset_name(asset_name)
        if asset_type is not None:
            return self.library.paths(asset_name, normalize_asset_type(asset_type))
        found = self.library.find_asset(asset_name)
        if found is None:
            raise LibraryError(
                f"Asset {asset_name!r} was not found in the library "
                f"{self.library.assets_root}. Run pipeline_validate_asset or "
                "pipeline_export_asset first.")
        return found

    def get_manifest(self, asset_name: str, asset_type: str | None = None) -> dict:
        paths = self._resolve_paths(asset_name, asset_type)
        manifest = load_manifest(paths.manifest_path)
        return {
            "ok": True,
            "asset_name": paths.asset_name,
            "asset_type": paths.asset_type,
            "category": paths.category,
            "manifest": manifest,
            "manifest_path": str(paths.manifest_path),
            "asset_dir": str(paths.root),
        }

    def list_assets(self, category: str | None = None) -> dict:
        assets = []
        for item in self.library.list_assets(category):
            entry = dict(item)
            try:
                manifest = load_manifest(Path(item["manifest_path"]))
            except ManifestError as exc:
                entry["manifest_error"] = str(exc)
            else:
                validation = manifest.get("validation") or {}
                unreal = manifest.get("unreal") or {}
                entry.update({
                    "asset_type": manifest.get("asset_type"),
                    "quality_profile": manifest.get("quality_profile"),
                    "export_format": manifest.get("export_format"),
                    "validation_overall": validation.get("overall"),
                    "import_status": unreal.get("import_status"),
                    "destination": unreal.get("destination"),
                    "fingerprint": manifest.get("fingerprint"),
                    "mesh": (manifest.get("files") or {}).get("mesh"),
                    "texture_count": len((manifest.get("files") or {}).get("textures") or []),
                    "material_count": len((manifest.get("files") or {}).get("materials") or []),
                })
            assets.append(entry)
        return {
            "ok": True,
            "assets": assets,
            "count": len(assets),
            "library_root": str(self.library.root),
        }

    # ------------------------------------------------------------------
    # Blender-side validation (no export)
    # ------------------------------------------------------------------

    def _write_blender_validation_report(
        self, paths: AssetPaths, manifest: dict, profile, rules: list[RuleResult]
    ) -> None:
        payload = {
            "asset_name": manifest["asset_name"],
            "asset_type": manifest["asset_type"],
            "category": manifest["category"],
            "quality_profile": profile.to_dict(),
            "generated_at": utc_now(),
            "overall": (manifest.get("validation") or {}).get("overall"),
            "stages": {
                key: value
                for key, value in (manifest.get("validation") or {}).items()
                if key != "overall"
            },
            "rules": [rule.to_dict() for rule in rules],
        }
        atomic_write_json(paths.validation_report_path("blender"), payload)

    def validate_asset(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        objects: list[str] | None = None,
    ) -> dict:
        profile = get_profile(profile_name or self.config.default_profile)
        asset_type_n = normalize_asset_type(asset_type)
        paths = self.library.paths(asset_name, asset_type_n).ensure()
        manifest = None
        if paths.manifest_path.is_file():
            try:
                manifest = load_manifest(paths.manifest_path)
            except ManifestError:
                manifest = None
        if manifest is None:
            manifest = new_manifest(
                paths.asset_name, asset_type_n, paths.category,
                quality_profile=profile.name, export_format="fbx")
        manifest["quality_profile"] = profile.name
        # Validation-only runs do not assess exported files, so an earlier
        # export-stage verdict must not leak into this run's overall status.
        manifest.setdefault("validation", {})["export"] = {"status": "skipped", "rules": []}
        add_history(manifest, "validation_started", profile=profile.name,
                    objects=list(objects) if objects else None)

        calls = call_blender_analysis(self.blender, objects, profile)
        rules = evaluate_blender_calls(paths.asset_name, asset_type_n, profile, calls)
        apply_rule_results(manifest, rules)

        source = manifest.setdefault("source", {})
        source["application"] = "blender"
        if calls["analysis_ok"]:
            source["blender_version"] = (
                calls.get("blender_version") or source.get("blender_version"))
            source["objects"] = list(calls["analysis"].get("scope") or [])
            source["analysis"] = calls["analysis"]
            source["blender_validation"] = _validation_summary(calls.get("validation"))
            source.pop("last_analysis_error", None)
        else:
            source["last_analysis_error"] = {
                "error": calls["analysis"].get("error"),
                "error_type": calls["analysis"].get("error_type"),
            }

        overall = (manifest.get("validation") or {}).get("overall", "skipped")
        ok = overall in _READY_VALIDATION_STATUSES
        add_history(manifest, "validation_completed", overall=overall, ok=ok)
        self._write_blender_validation_report(paths, manifest, profile, rules)
        save_manifest(paths.manifest_path, manifest)
        self.logger.event("validation_completed", asset=paths.asset_name,
                          overall=overall, ok=ok, profile=profile.name)

        payload = {
            "ok": ok,
            "status": overall,
            "asset_name": paths.asset_name,
            "asset_type": asset_type_n,
            "category": paths.category,
            "quality_profile": profile.name,
            "overall": overall,
            "blender_connected": bool(calls["analysis_ok"]),
            "blender_version": calls.get("blender_version"),
            "stages": {
                key: (value.get("status") if isinstance(value, dict) else value)
                for key, value in (manifest.get("validation") or {}).items()
                if key != "overall"
            },
            "failing_rules": [rule.to_dict() for rule in rules if rule.failing],
            "warning_rules": [rule.to_dict() for rule in rules if rule.status == "warning"],
            "manifest_path": str(paths.manifest_path),
            "validation_report_path": str(paths.validation_report_path("blender")),
        }
        if not ok:
            issues = issues_from_rules(rules)
            payload["correction_requests"] = build_correction_requests(
                issues, paths.asset_name)
            if overall == "blocked":
                payload["message"] = (
                    "Blender is unreachable or returned no analysis; start Blender "
                    "with the AI Bridge extension, then re-run pipeline_validate_asset.")
            else:
                payload["message"] = (
                    f"Validation found blocking issues (overall '{overall}'); "
                    "see failing_rules / correction_requests.")
        else:
            payload["message"] = (
                f"Validation overall '{overall}'. Export was not run by this tool; "
                "call pipeline_export_asset when ready.")
        return payload

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_asset(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        asset_format: str = "fbx",
        objects: list[str] | None = None,
        export_animations: bool | None = None,
        export_tangents: bool | None = None,
        overwrite: bool = True,
    ) -> dict:
        outcome: ExportOutcome = run_export_asset(
            asset_name, asset_type,
            blender=self.blender, library=self.library, config=self.config,
            profile_name=profile_name, asset_format=asset_format, objects=objects,
            export_animations=export_animations, export_tangents=export_tangents,
            overwrite=overwrite, logger=self.logger)
        return outcome.to_summary()

    # ------------------------------------------------------------------
    # Unreal import planning / request
    # ------------------------------------------------------------------

    def _plan_and_write(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        ue_version: str | None = None,
        rendering_api: str | None = None,
        nanite_requested: bool = False,
        parent_materials: dict[str, str] | None = None,
        allow_overwrite: bool = True,
        force_reimport: bool = False,
        build_lods: bool = True,
    ) -> dict:
        asset_type_n = normalize_asset_type(asset_type)
        paths = self.library.paths(asset_name, asset_type_n)
        if not paths.manifest_path.is_file():
            raise LibraryError(
                f"No manifest for asset {paths.asset_name!r} at "
                f"{paths.manifest_path}. Run pipeline_export_asset first.")
        manifest = load_manifest(paths.manifest_path)

        overall = (manifest.get("validation") or {}).get("overall")
        if overall not in _READY_VALIDATION_STATUSES:
            return {
                "ok": False,
                "status": "blocked_by_validation",
                "error_type": "validation_not_passed",
                "asset_name": paths.asset_name,
                "asset_type": asset_type_n,
                "validation_overall": overall,
                "failing_rules": failing_rules(manifest),
                "message": (
                    f"Unreal import cannot be planned while Blender-side "
                    f"validation overall is '{overall}'. Fix the failing rules, "
                    "re-run pipeline_export_asset (or pipeline_run_feedback_loop), "
                    "then plan the import again."),
            }

        profile = get_profile(
            profile_name or manifest.get("quality_profile") or self.config.default_profile)
        if parent_materials is not None:
            if not isinstance(parent_materials, dict):
                raise ImportPlanError("parent_materials must be an object mapping material name to a /Game/... material path.")
            known = {
                str((m or {}).get("name"))
                for m in (manifest.get("files") or {}).get("materials") or []
            }
            unknown = sorted(k for k in parent_materials if k not in known)
            if unknown:
                raise ImportPlanError(
                    "parent_materials references unknown material(s): "
                    f"{', '.join(unknown)}. Known materials: "
                    f"{', '.join(sorted(known)) or 'none'}.")

        plan: UnrealImportPlan = plan_import(
            manifest, paths, self.config, profile=profile,
            ue_version=ue_version, rendering_api=rendering_api,
            nanite_requested=nanite_requested, parent_materials=parent_materials,
            allow_overwrite=allow_overwrite, force_reimport=force_reimport,
            build_lods=build_lods)
        problems = validate_import_request(plan.request)
        if problems:
            raise ImportPlanError(
                "Generated import request failed validation: " + "; ".join(problems))
        script = render_unreal_script(plan)
        try:
            compile(script, str(plan.script_path), "exec")
        except SyntaxError as exc:
            raise ImportPlanError(
                f"Generated Unreal import script failed to compile: {exc}") from exc

        atomic_write_json(plan.request_path, plan.request)
        atomic_write_text(plan.script_path, script)

        unreal = manifest.setdefault("unreal", {})
        already_imported = (
            bool(unreal.get("imported_fingerprint"))
            and unreal.get("imported_fingerprint") == plan.fingerprint)
        if not already_imported and plan.report_path.is_file():
            # A report from an earlier deliverable must not be mistaken for the
            # result of the import being planned now; its summary stays in the
            # manifest.
            try:
                plan.report_path.unlink()
            except OSError:
                pass

        unreal.update({
            "import_status": "verified" if already_imported else "planned",
            "destination": plan.destination_root,
            "mesh_object_path": plan.mesh_object_path,
            "import_request": paths.relative(plan.request_path),
            "import_script": paths.relative(plan.script_path),
            "fingerprint": plan.fingerprint,
            "nanite": plan.request["nanite"],
            "planned_at": utc_now(),
            "plan": {
                "folders": plan.request["folders"],
                "mesh_format": plan.request["mesh"]["format"],
                "texture_count": len(plan.request["textures"]),
                "material_count": len(plan.request["materials"]),
                "collision_mode": plan.request["collision"]["mode"],
                "lods": plan.request["lods"]["count"],
                "allow_overwrite": plan.request["allow_overwrite"],
                "force_reimport": plan.request["force_reimport"],
            },
        })
        if not already_imported:
            unreal["gateway"] = None
        add_history(manifest, "unreal_import_planned",
                    destination=plan.destination_root, fingerprint=plan.fingerprint,
                    already_imported=already_imported)
        save_manifest(paths.manifest_path, manifest)
        self.logger.event("unreal_import_planned", asset=paths.asset_name,
                          destination=plan.destination_root,
                          fingerprint=plan.fingerprint,
                          already_imported=already_imported)
        return {"ok": True, "plan": plan, "paths": paths, "manifest": manifest}

    def plan_unreal_import(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        ue_version: str | None = None,
        rendering_api: str | None = None,
        nanite_requested: bool = False,
        parent_materials: dict[str, str] | None = None,
        allow_overwrite: bool = True,
        force_reimport: bool = False,
        build_lods: bool = True,
    ) -> dict:
        built = self._plan_and_write(
            asset_name, asset_type, profile_name=profile_name,
            ue_version=ue_version, rendering_api=rendering_api,
            nanite_requested=nanite_requested, parent_materials=parent_materials,
            allow_overwrite=allow_overwrite, force_reimport=force_reimport,
            build_lods=build_lods)
        if not built.get("ok"):
            return built
        plan: UnrealImportPlan = built["plan"]
        manifest: dict = built["manifest"]
        return {
            "ok": True,
            "status": "planned",
            "import_status": manifest["unreal"]["import_status"],
            "already_imported": manifest["unreal"]["import_status"] == "verified",
            "manifest_path": str(built["paths"].manifest_path),
            "message": (
                "Import request and Unreal Python script written. Nothing was "
                "sent to Unreal by this tool; call pipeline_request_unreal_import "
                "to request execution through the existing Unreal MCP, or hand "
                "the script to the operator review flow."),
            **plan.summary(),
            "request": plan.request,
        }

    def _request_for_plan(self, plan: UnrealImportPlan, paths: AssetPaths) -> dict:
        before_mtime = None
        if plan.report_path.is_file():
            try:
                before_mtime = plan.report_path.stat().st_mtime_ns
            except OSError:
                before_mtime = None
        started = time.time_ns()
        result = request_import_via_gateway(self.unreal, plan)

        manifest = load_manifest(paths.manifest_path)
        unreal = manifest.setdefault("unreal", {})
        now = utc_now()
        ingest = None
        status = result.get("status")

        if status == "import_requested":
            unreal["import_status"] = "import_requested"
            unreal["issues"] = []
            add_history(manifest, "unreal_import_requested",
                        tool=result.get("tool"),
                        destination=plan.destination_root,
                        fingerprint=plan.fingerprint)
            # Persist the request state before ingesting a fresh report: the
            # ingest reloads the manifest from disk, and the history entry for
            # the request itself must not be lost in that reload.
            save_manifest(paths.manifest_path, manifest)
            after_mtime = None
            if plan.report_path.is_file():
                try:
                    after_mtime = plan.report_path.stat().st_mtime_ns
                except OSError:
                    after_mtime = None
            fresh_report = (
                after_mtime is not None
                and (before_mtime is None or after_mtime != before_mtime)
                and after_mtime >= started - 2_000_000_000
            )
            if fresh_report:
                ingest = self.ingest_import_report(plan.asset_name, plan.asset_type)
                manifest = load_manifest(paths.manifest_path)
                unreal = manifest["unreal"]
        elif status == "failed":
            issue = classify_import_issue(
                "import_failed",
                str(result.get("error") or "Unreal MCP import tool reported failure."),
                owner_hint="unreal",
                details={"tool": result.get("tool"),
                         "error_type": result.get("error_type")})
            unreal["import_status"] = "failed"
            unreal["issues"] = [issue.to_dict()]
            add_history(manifest, "unreal_import_request_failed",
                        tool=result.get("tool"),
                        error_type=result.get("error_type"))
        elif status == "not_configured":
            unreal["import_status"] = "not_configured"
            add_history(manifest, "unreal_import_not_configured")
        else:
            unreal["import_status"] = "blocked_by_gateway"
            add_history(manifest, "unreal_import_blocked_by_gateway",
                        error_type=result.get("error_type"))

        unreal["gateway"] = {
            "status": status,
            "executed": bool(result.get("executed")),
            "tool": result.get("tool"),
            "error_type": result.get("error_type"),
            "error": result.get("error"),
            "tool_names": list(result.get("tool_names") or [])[:200],
            "checked_at": now,
        }
        unreal["last_attempt_at"] = now
        save_manifest(paths.manifest_path, manifest)
        self.logger.event("unreal_import_request", asset=plan.asset_name,
                          status=status, executed=bool(result.get("executed")),
                          tool=result.get("tool"), fingerprint=plan.fingerprint)

        payload = {
            **result,
            "asset_name": plan.asset_name,
            "asset_type": plan.asset_type,
            "import_status": unreal["import_status"],
            "ingest": ingest,
            "manifest_path": str(paths.manifest_path),
        }
        if ingest is not None:
            payload["issues"] = ingest.get("issues")
            payload["correction_requests"] = ingest.get("correction_requests")
            payload["report_status"] = ingest.get("report_status")
            payload["message"] = (
                f"Import tool ran and the verification report was recorded "
                f"(import_status '{unreal['import_status']}').")
        return payload

    def request_unreal_import(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        ue_version: str | None = None,
        rendering_api: str | None = None,
        nanite_requested: bool = False,
        parent_materials: dict[str, str] | None = None,
        allow_overwrite: bool = True,
        force_reimport: bool = False,
        build_lods: bool = True,
    ) -> dict:
        built = self._plan_and_write(
            asset_name, asset_type, profile_name=profile_name,
            ue_version=ue_version, rendering_api=rendering_api,
            nanite_requested=nanite_requested, parent_materials=parent_materials,
            allow_overwrite=allow_overwrite, force_reimport=force_reimport,
            build_lods=build_lods)
        if not built.get("ok"):
            return built
        return self._request_for_plan(built["plan"], built["paths"])

    # ------------------------------------------------------------------
    # Import report ingestion
    # ------------------------------------------------------------------

    def ingest_import_report(
        self,
        asset_name: str,
        asset_type: str,
        *,
        report: dict | None = None,
        report_path: str | None = None,
    ) -> dict:
        asset_type_n = normalize_asset_type(asset_type)
        paths = self.library.paths(asset_name, asset_type_n)
        if not paths.manifest_path.is_file():
            raise LibraryError(
                f"No manifest for asset {paths.asset_name!r}. Export the asset "
                "and plan the Unreal import first.")
        manifest = load_manifest(paths.manifest_path)

        source_path = paths.import_report_path
        if report is None:
            if report_path:
                candidate = Path(report_path).expanduser()
                if not candidate.is_absolute():
                    candidate = paths.root / candidate
                source_path = candidate
            if not source_path.is_file():
                return {
                    "ok": False,
                    "status": "report_missing",
                    "error_type": "report_missing",
                    "asset_name": paths.asset_name,
                    "report_path": str(source_path),
                    "message": (
                        "No Unreal verification report was found. Run the "
                        "generated import script through the existing Unreal MCP "
                        "/ operator flow, then call pipeline_record_import_result "
                        "with the report JSON."),
                }
            report = read_json(source_path)
        report = normalize_import_report(report)

        request = None
        request_path = paths.import_request_path
        if request_path.is_file():
            try:
                candidate_request = read_json(request_path)
            except ManifestError:
                candidate_request = None
            if (isinstance(candidate_request, dict)
                    and candidate_request.get("fingerprint") == manifest.get("fingerprint")):
                request = candidate_request

        issues = evaluate_import_report(manifest, report, request)
        blocking = [issue for issue in issues if issue.blocking]
        report_status = report.get("status")

        if report_status == "skipped_unchanged":
            import_status = "skipped_unchanged"
        elif report_status == "blocked" or any(i.severity == "blocked" for i in issues):
            import_status = "blocked"
        elif blocking:
            import_status = "failed"
        else:
            import_status = "verified"

        # Persist the canonical report inside the asset package.
        try:
            if source_path.resolve() != paths.import_report_path.resolve() or report_path is None:
                atomic_write_json(paths.import_report_path, report)
        except OSError:
            pass

        mesh_report = report.get("mesh") if isinstance(report.get("mesh"), dict) else {}
        textures_report = [t for t in (report.get("textures") or []) if isinstance(t, dict)]
        materials_report = [m for m in (report.get("materials") or []) if isinstance(m, dict)]
        unreal = manifest.setdefault("unreal", {})
        destination = ((request or {}).get("folders") or {}).get("root") or unreal.get("destination")
        if destination:
            unreal["destination"] = destination
        resolved_mesh_path = mesh_report.get("resolved_object_path")
        if resolved_mesh_path:
            unreal["mesh_object_path"] = resolved_mesh_path
        unreal["import_status"] = import_status
        unreal["fingerprint"] = manifest.get("fingerprint")
        unreal["issues"] = [issue.to_dict() for issue in issues]
        unreal["result"] = {
            "report_status": report_status,
            "report_fingerprint": report.get("fingerprint"),
            "executed_at": report.get("executed_at"),
            "recorded_at": utc_now(),
            "mesh_imported": bool(mesh_report.get("imported")),
            "textures_imported": sum(1 for t in textures_report if t.get("imported")),
            "textures_reported": len(textures_report),
            "material_instances_created": sum(
                1 for m in materials_report if m.get("instance_created")),
            "saved_assets": len(report.get("saved_assets") or []),
            "save_failures": len(report.get("save_failures") or []),
            "report_path": paths.relative(paths.import_report_path),
            "existing_assets": len(report.get("existing_assets") or []),
        }
        unreal["last_attempt_at"] = report.get("executed_at") or utc_now()
        if import_status in ("verified", "skipped_unchanged"):
            unreal["imported_fingerprint"] = manifest.get("fingerprint")
            unreal["verified_at"] = utc_now()

        if import_status in ("verified", "skipped_unchanged"):
            overall = "warning" if issues else "passed"
        elif import_status == "failed":
            overall = "failed"
        else:
            overall = "blocked"
        correction_requests = build_correction_requests(issues, paths.asset_name)
        payload = {
            "ok": import_status in ("verified", "skipped_unchanged"),
            "status": import_status,
            "import_status": import_status,
            "asset_name": paths.asset_name,
            "asset_type": asset_type_n,
            "category": paths.category,
            "overall": overall,
            "report_status": report_status,
            "report_fingerprint": report.get("fingerprint"),
            "manifest_fingerprint": manifest.get("fingerprint"),
            "destination": unreal.get("destination"),
            "issues": [issue.to_dict() for issue in issues],
            "blocking_issue_count": len(blocking),
            "warning_count": sum(1 for i in issues if i.severity == "warning"),
            "correction_requests": correction_requests,
            "report_path": str(paths.import_report_path),
            "manifest_path": str(paths.manifest_path),
            "imported_fingerprint": unreal.get("imported_fingerprint"),
        }
        atomic_write_json(paths.validation_report_path("unreal"), {
            "asset_name": paths.asset_name,
            "asset_type": asset_type_n,
            "generated_at": utc_now(),
            "overall": overall,
            "import_status": import_status,
            "report_status": report_status,
            "report_path": paths.relative(paths.import_report_path),
            "issues": payload["issues"],
            "correction_requests": correction_requests,
        })
        add_history(manifest, "unreal_report_recorded", import_status=import_status,
                    report_status=report_status,
                    blocking_issues=len(blocking),
                    fingerprint=manifest.get("fingerprint"))
        save_manifest(paths.manifest_path, manifest)
        self.logger.event("unreal_report_ingested", asset=paths.asset_name,
                          import_status=import_status, report_status=report_status,
                          blocking_issues=len(blocking))

        if payload["ok"]:
            payload["message"] = (
                f"Unreal verification passed with import_status '{import_status}'"
                + (f" and {payload['warning_count']} warning(s)." if payload["warning_count"] else ".")
            )
        elif import_status == "blocked":
            payload["message"] = (
                "Unreal verification is blocked by an environment/operator "
                "issue; see issues. No automatic retry is attempted.")
        else:
            payload["message"] = (
                f"Unreal verification failed with {len(blocking)} blocking "
                "issue(s); see correction_requests for the owning side.")
        return payload

    # ------------------------------------------------------------------
    # Two-way validation / bounded feedback loop
    # ------------------------------------------------------------------

    def _apply_safe_corrections(self, corrections: list[dict]) -> dict:
        issues: list[Issue] = []
        for correction in corrections:
            if correction.get("owner") != "blender":
                continue
            for raw in correction.get("issues") or []:
                try:
                    issues.append(Issue.from_dict(raw))
                except Exception:  # noqa: BLE001 - defensive against bad payloads
                    continue
        targets = auto_fixable_issues(issues)
        transform_objects = sorted({
            str(obj) for issue in targets if issue.code in _AUTO_FIX_TRANSFORM_CODES
            for obj in (issue.details.get("objects") or []) if isinstance(obj, str)
        })
        uv_objects = sorted({
            str(obj) for issue in targets if issue.code == "uv.uv_maps"
            for obj in (issue.details.get("objects") or []) if isinstance(obj, str)
        })
        actions: list[dict] = []
        if transform_objects:
            response = safe_blender_call(
                self.blender, "apply_transforms", names=transform_objects,
                location=False, rotation=True, scale=True)
            actions.append({
                "tool": "apply_transforms",
                "params": {"names": transform_objects},
                "ok": response.get("ok") is not False,
                "error": response.get("error"),
            })
        if uv_objects:
            response = safe_blender_call(
                self.blender, "smart_uv_project", names=uv_objects,
                angle_limit=66.0, island_margin=0.02)
            actions.append({
                "tool": "smart_uv_project",
                "params": {"names": uv_objects},
                "ok": response.get("ok") is not False,
                "error": response.get("error"),
            })
        applied = any(action["ok"] for action in actions)
        result: dict[str, Any] = {"applied": applied, "actions": actions}
        if not actions:
            result["reason"] = (
                "No automatically fixable Blender issue remains; apply the "
                "correction requests through the target MCP or manually.")
        self.logger.event("auto_fix", applied=applied, actions=actions)
        return result

    def run_feedback_loop(
        self,
        asset_name: str,
        asset_type: str,
        *,
        profile_name: str | None = None,
        asset_format: str = "fbx",
        objects: list[str] | None = None,
        max_retries: int | None = None,
        auto_fix: bool = False,
        execute_unreal: bool = True,
        ue_version: str | None = None,
        rendering_api: str | None = None,
        nanite_requested: bool = False,
        parent_materials: dict[str, str] | None = None,
        allow_overwrite: bool = True,
        force_reimport: bool = False,
        build_lods: bool = True,
        export_animations: bool | None = None,
        export_tangents: bool | None = None,
        overwrite: bool = True,
    ) -> dict:
        asset_type_n = normalize_asset_type(asset_type)
        paths = self.library.paths(asset_name, asset_type_n).ensure()
        retries = self.config.max_retries if max_retries is None else max_retries

        plan_options = dict(
            profile_name=profile_name, ue_version=ue_version,
            rendering_api=rendering_api, nanite_requested=nanite_requested,
            parent_materials=parent_materials, allow_overwrite=allow_overwrite,
            force_reimport=force_reimport, build_lods=build_lods)

        def step(attempt: int) -> AttemptOutcome:
            outcome = run_export_asset(
                paths.asset_name, asset_type_n,
                blender=self.blender, library=self.library, config=self.config,
                profile_name=profile_name, asset_format=asset_format,
                objects=objects, export_animations=export_animations,
                export_tangents=export_tangents, overwrite=overwrite,
                logger=self.logger)
            summary: dict[str, Any] = {
                "asset_name": outcome.manifest.get("asset_name") or paths.asset_name,
                "export_status": outcome.status,
                "export_ok": outcome.ok,
                "fingerprint": outcome.manifest.get("fingerprint"),
            }
            if not outcome.ok:
                issues = issues_from_rules(outcome.rules)
                status = "blocked" if outcome.status == "blocked" else "failed"
                self.logger.event("feedback_attempt", asset=paths.asset_name,
                                  attempt=attempt + 1, outcome=status)
                return AttemptOutcome(status=status, issues=issues, summary=summary)

            built = self._plan_and_write(paths.asset_name, asset_type_n, **plan_options)
            if not built.get("ok"):
                issue = classify_import_issue(
                    "import_blocked",
                    str(built.get("message") or built.get("status")),
                    owner_hint="environment",
                    details={"plan_status": built.get("status")})
                summary["unreal"] = {"status": built.get("status")}
                self.logger.event("feedback_attempt", asset=paths.asset_name,
                                  attempt=attempt + 1, outcome="blocked")
                return AttemptOutcome(status="blocked", issues=[issue], summary=summary)

            plan: UnrealImportPlan = built["plan"]
            summary["unreal"] = {
                "destination": plan.destination_root,
                "request_path": str(plan.request_path),
                "script_path": str(plan.script_path),
                "report_path": str(plan.report_path),
            }
            if not execute_unreal:
                summary["unreal"]["status"] = "planned_only"
                self.logger.event("feedback_attempt", asset=paths.asset_name,
                                  attempt=attempt + 1, outcome="awaiting_verification")
                return AttemptOutcome(status="awaiting_verification", issues=[],
                                      summary=summary)

            request = self._request_for_plan(plan, built["paths"])
            summary["unreal"].update({
                key: request.get(key) for key in (
                    "status", "import_status", "executed", "tool", "error",
                    "error_type", "report_path")
            })
            ingest = request.get("ingest")
            if ingest is not None:
                issues = [Issue.from_dict(raw) for raw in ingest.get("issues") or []]
                blocking = [issue for issue in issues if issue.blocking]
                status = "failed" if blocking else "verified"
                summary["report_status"] = ingest.get("report_status")
                summary["import_status"] = ingest.get("import_status")
                self.logger.event("feedback_attempt", asset=paths.asset_name,
                                  attempt=attempt + 1, outcome=status,
                                  blocking_issues=len(blocking))
                return AttemptOutcome(status=status, issues=issues, summary=summary)

            if request.get("status") == "failed":
                issue = classify_import_issue(
                    "import_failed",
                    str(request.get("error") or "Unreal MCP import tool reported failure."),
                    owner_hint="unreal",
                    details={"tool": request.get("tool"),
                             "error_type": request.get("error_type")})
                self.logger.event("feedback_attempt", asset=paths.asset_name,
                                  attempt=attempt + 1, outcome="failed",
                                  blocking_issues=1)
                return AttemptOutcome(status="failed", issues=[issue], summary=summary)

            self.logger.event("feedback_attempt", asset=paths.asset_name,
                              attempt=attempt + 1, outcome="awaiting_verification",
                              gateway_status=request.get("status"))
            return AttemptOutcome(status="awaiting_verification", issues=[],
                                  summary=summary)

        loop = FeedbackLoop(max_retries=retries)
        report = loop.run(
            step,
            on_corrections=self._apply_safe_corrections if auto_fix else None,
        )
        result = report.to_dict()
        result["asset_name"] = paths.asset_name
        result["asset_type"] = asset_type_n

        last_summary = report.history[-1]["summary"] if report.history else {}
        last_unreal = last_summary.get("unreal") or {}
        if last_summary.get("import_status"):
            result["import_status"] = last_summary["import_status"]
        if last_summary.get("report_status"):
            result["report_status"] = last_summary["report_status"]
        if report.status == "awaiting_verification":
            gateway_status = last_unreal.get("status")
            if gateway_status == "planned_only":
                result["next_step"] = (
                    "Import request and script are ready. Call "
                    "pipeline_request_unreal_import to submit it through the "
                    "configured existing Unreal MCP, or run the script inside "
                    "Unreal and call pipeline_record_import_result.")
            elif gateway_status in ("not_configured", "blocked_by_gateway"):
                result["next_step"] = (
                    "No live Unreal MCP import capability is available to the "
                    "pipeline. Run the generated script inside Unreal (editor "
                    "console: py <script>) or through the existing Unreal MCP "
                    "/ operator review flow, then call "
                    "pipeline_record_import_result with the report JSON.")
            else:
                result["next_step"] = (
                    "The import request was accepted by the existing Unreal MCP. "
                    "Once the import finishes, call pipeline_record_import_result "
                    "with the verification report JSON to complete two-way "
                    "validation.")

        # Persist the loop report next to the other validation artifacts.
        feedback_path = paths.validation / f"{paths.asset_name}.feedback_loop.json"
        atomic_write_json(feedback_path, result)
        try:
            manifest = load_manifest(paths.manifest_path)
        except ManifestError:
            manifest = None
        if manifest is not None:
            manifest["feedback"] = {
                "at": utc_now(),
                "status": report.status,
                "attempts": report.attempts,
                "max_retries": report.max_retries,
                "stopped_reason": report.stopped_reason,
                "report_path": paths.relative(feedback_path),
                "correction_requests": [
                    {key: c.get(key) for key in (
                        "id", "owner", "target_mcp", "action", "auto_fixable",
                        "auto_fixable_codes", "manual_codes")}
                    for c in report.correction_requests
                ],
            }
            add_history(manifest, "feedback_loop_finished", status=report.status,
                        attempts=report.attempts)
            save_manifest(paths.manifest_path, manifest)

        self.logger.event("feedback_loop_finished", asset=paths.asset_name,
                          status=report.status, attempts=report.attempts,
                          stopped_reason=report.stopped_reason)
        result["report_path"] = str(feedback_path)
        result["manifest_path"] = str(paths.manifest_path)
        return result


__all__ = ["AssetPipeline"]
