"""Run the SDK Blueprint smoke check through a verified local bridge checkout."""

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"
EXPECTED_LEVEL = "/Game/SDKCertification/L_SDKCertification"
EXPECTED_SIGNAL = "Unreal Antigravity Bridge: Blueprint execution successful"


def summarize(report):
    check = report.get("verification", {})
    telemetry = report.get("log_telemetry", {})
    matches = sum(
        "LogBlueprintUserMessages" in event and EXPECTED_SIGNAL in event
        for event in telemetry.get("gameplay_events", [])
    )
    clean = all(check.get(key) is True for key in (
        "successful_pie_startup", "no_runtime_errors_detected", "stop_successful",
    ))
    return {"passed": clean and matches > 0, "expected_signal_matches": matches,
            "pie_started": check.get("successful_pie_startup") is True,
            "pie_stopped": check.get("stop_successful") is True,
            "runtime_errors": len(telemetry.get("errors", []))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--port", type=int, default=51182)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Invalid loopback port")
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The SDK certification project must not be redirected")
    sys.path.insert(0, str((args.bridge.resolve(strict=True) / "src")))
    from unreal_antigravity_bridge.automation.playtest import run_playtest
    from unreal_antigravity_bridge.mcp.session import UnrealSession

    endpoint = f"http://127.0.0.1:{args.port}/mcp"
    session = UnrealSession(endpoint, timeout=15, auto_save=False)
    session.connect()
    session.verify_identity(project, args.engine)
    world = session.invoke("AntigravityWorldState.BridgeWorldStateToolset", "GetWorldState")
    if (world.get("level") != EXPECTED_LEVEL or world.get("pieRunning") is not False
            or world.get("dirtyPackages") != []):
        parser.error("Expected a clean SDK certification map with PIE stopped")
    with contextlib.redirect_stdout(io.StringIO()):
        report = run_playtest(project, endpoint=endpoint, engine=args.engine,
                              duration=5, required_gameplay_signals=1)
    summary = summarize(report)
    (project.parent.parent / "blueprint-runtime-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(summary))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
