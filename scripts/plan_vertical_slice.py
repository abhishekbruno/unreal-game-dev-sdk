"""Validate a disposable vertical-slice plan without contacting or editing Unreal."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"
NAMESPACE = "/Game/SDKVerticalSlice/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The SDK certification project must not be redirected")
    engine = args.engine.resolve(strict=True)
    sys.path.insert(0, str(args.bridge.resolve(strict=True) / "src"))
    from unreal_antigravity_bridge.automation.game_spec import (
        sentinel_game_spec, validate_game_dependencies, validate_game_spec,
    )
    from unreal_antigravity_bridge.orchestrator import WorkflowOrchestrator

    spec = validate_game_spec(sentinel_game_spec(NAMESPACE))
    if not validate_game_dependencies(spec)["valid"]:
        parser.error("Vertical slice dependencies did not validate")
    report = WorkflowOrchestrator.dispatch_game(
        project, engine, "http://127.0.0.1:51182/mcp", spec, mode="dry-run",
    )
    if report["status"] != "DRY_RUN" or any(
        row["status"] != "DRY_RUN" or row["editor_calls"] != 0
        for row in report["blueprints"]
    ):
        parser.error("Expected a fully offline dry run")
    summary = {
        "status": report["status"],
        "level": report["level"],
        "blueprints": [row["asset_path"] for row in report["blueprints"]],
        "arena_proposed_operations": len(report["arena_proposal"]["operations"]),
        "hud_proposed_operations": len(report["ui_proposal"]["operations"]),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
