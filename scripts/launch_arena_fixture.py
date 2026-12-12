"""Launch the SDK-only arena with the Third Person game mode."""

import argparse
from pathlib import Path
import socket
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--door-test", action="store_true", help="Enable the disposable scripted exit scenario")
    parser.add_argument("--restart-test", action="store_true", help="Replay the arena after the scripted win")
    parser.add_argument("--physics-test", action="store_true", help="Enable the disposable telekinesis scenario")
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("Disposable project path must not be redirected")
    sys.path.insert(0, str(args.bridge.resolve(strict=True) / "src"))
    from unreal_antigravity_bridge.windows.adapter import WindowsPlatformAdapter

    arena = "/Game/SDKVerticalSlice/Maps/SentinelArena.SentinelArena"
    mode = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode.BP_ThirdPersonGameMode_C"
    section = "[/Script/EngineSettings.GameMapsSettings]"
    arguments = [f"-ini:Engine:{section}:EditorStartupMap={arena},{section}:GlobalDefaultGameMode={mode}"]
    if args.door_test or args.restart_test:
        arguments.append("-SDKFixtureDoorTest")
    if args.restart_test:
        arguments.append("-SDKFixtureRestartTest")
    if args.physics_test:
        arguments.append("-SDKFixturePhysicsTest")
    launch = WindowsPlatformAdapter().launch_editor(project, args.engine.resolve(strict=True), 51182,
                                                    extra_args=arguments)
    print("Launched disposable editor PID", launch["pid"], flush=True)
    for _ in range(34):
        try:
            with socket.create_connection(("127.0.0.1", 51182), timeout=1):
                return
        except OSError:
            time.sleep(2)
    raise SystemExit("Disposable editor listener unavailable")


if __name__ == "__main__":
    main()
