"""Verify one saved SentinelArena collectible in an isolated editor play session."""

import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"
LEVEL = "/Game/SDKVerticalSlice/Maps/SentinelArena"
PICKUP = "SDK_EnergyCore_1"
EDITOR = "EditorToolset.EditorAppToolset"
SIGNAL = "UAB_COLLECTIBLE_PICKED"


def score_hud_verified(rows):
    marker = "LogSDKPickupHUD: Display: SDK_SCORE_HUD "
    changes = [line.split(marker, 1)[1].strip() for line in rows if marker in line]
    return changes == ["cores=0 score=0 text=Cores: 0 / 3",
                       "cores=1 score=1 text=Cores: 1 / 3"]


def health_hud_verified(rows):
    marker = "LogSDKPickupHUD: Display: SDK_HEALTH_HUD "
    changes = [line.split(marker, 1)[1].strip() for line in rows if marker in line]
    expected = [f"health={value} text=HP: {value} / 100" for value in (100, 65, 30, 0)]
    depletion = sum("LogBlueprintUserMessages" in line and "UAB_HEALTH_DEPLETED" in line
                    for line in rows)
    return changes == expected and depletion == 1


def exit_verified(rows):
    marker = "LogSDKPickupHUD: Display: SDK_EXIT_RESULT "
    outcomes = [line.split(marker, 1)[1].strip() for line in rows if marker in line]
    win = sum("LogSDKPickupHUD: Display: SDK_EXIT_HUD STATE: WON" in line for line in rows)
    score_line = "LogSDKPickupHUD: Display: SDK_SCORE_HUD cores=3 score=3 text=Cores: 3 / 3"
    return (outcomes == ["cores=0 open=0", "cores=3 open=1"]
            and win == 1 and sum(score_line in line for line in rows) == 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--require-score-hud", action="store_true")
    mode.add_argument("--hazard", action="store_true")
    mode.add_argument("--exit", action="store_true")
    mode.add_argument("--restart", action="store_true")
    mode.add_argument("--patrol", action="store_true")
    mode.add_argument("--telekinesis", action="store_true")
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The SDK certification project must not be redirected")
    sys.path.insert(0, str(args.bridge.resolve(strict=True) / "src"))
    from unreal_antigravity_bridge.mcp.session import UnrealSession

    session = UnrealSession("http://127.0.0.1:51182/mcp", timeout=20, auto_save=False)
    session.connect()
    session.verify_identity(project, args.engine.resolve(strict=True))
    world = session.invoke("AntigravityWorldState.BridgeWorldStateToolset", "GetWorldState")
    if world.get("level") != LEVEL or world.get("pieRunning") is not False or world.get("dirtyPackages") != []:
        parser.error(f"Expected clean SentinelArena with PIE stopped; observed {world.get('level')}, PIE={world.get('pieRunning')}, dirty={world.get('dirtyPackages')}")
    target = "SDK_ExitDoor" if (args.exit or args.restart) else ("Sentinel_HazardZone" if args.hazard else PICKUP)
    actors = session.invoke("SceneTools", "find_actors", name=target, tag="", collision_channels=[])
    exact = [actor for actor in actors
             if session.invoke("ActorTools", "get_label", actor=actor) == target]
    if len(exact) != 1:
        parser.error(f"Expected exactly one actor with label {target}")
    transform = session.invoke("ActorTools", "get_actor_transform", actor=exact[0])
    location = dict(transform["location"])
    # Start outside the trigger so gravity crosses its boundary after BeginPlay.
    location["z"] += 240
    log = project.parent / "Saved/Logs/SdkCertification.log"
    offset = log.stat().st_size
    started = False
    runtime_state = {}
    try:
        session.invoke(EDITOR, "StartPIE", options={
            "bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 1,
            "startTransform": {"location": location,
                               "rotation": {"pitch": 0, "yaw": 0, "roll": 0},
                               "scale": {"x": 1, "y": 1, "z": 1}},
        })
        started = True
        if session.invoke(EDITOR, "IsPIERunning") is not True:
            raise RuntimeError("PIE did not report a started state")
        time.sleep(8 if (args.exit or args.restart) else (4 if args.hazard else 2))
        runtime_actors = session.invoke("SceneTools", "find_actors", name="", tag="", collision_channels=[])
        for actor in runtime_actors:
            ref = actor.get("refPath", "")
            if "UEDPIE_" not in ref:
                continue
            if "BP_EnergyCore" in ref and session.invoke("ActorTools", "get_label", actor=actor) == PICKUP:
                state = session.invoke("ObjectTools", "get_properties", instance=actor,
                                       properties=["IsCollected", "bHidden"])
                runtime_state["pickup"] = json.loads(state) if isinstance(state, str) else state
            if "BP_ThirdPersonCharacter" in ref:
                runtime_state["pawn"] = session.invoke("ActorTools", "get_actor_transform", actor=actor)
                component = session.invoke("ActorTools", "get_root_component", actor=actor)
                details = session.invoke("ObjectTools", "get_properties", instance=component,
                                         properties=["bGenerateOverlapEvents", "BodyInstance"])
                details = json.loads(details) if isinstance(details, str) else details
                body = details.get("BodyInstance", {})
                runtime_state["pawn_capsule"] = {
                    "generates_overlap_events": details.get("bGenerateOverlapEvents"),
                    "collision_profile": body.get("collisionProfileName"),
                    "collision_enabled": body.get("collisionEnabled"),
                    "world_dynamic_response": next((item.get("response") for item in
                        body.get("collisionResponses", {}).get("responseArray", [])
                        if item.get("channel") == "WorldDynamic"), None),
                }
    finally:
        if started and session.invoke(EDITOR, "IsPIERunning") is True:
            session.invoke(EDITOR, "StopPIE")
    stopped = session.invoke(EDITOR, "IsPIERunning") is False
    with log.open("rb") as handle:
        handle.seek(offset)
        rows = handle.read().decode("utf-8", "replace").splitlines()
    signals = sum(SIGNAL in row and "LogBlueprintUserMessages" in row for row in rows)
    runtime_errors = sum("Error:" in row or "Blueprint Runtime Error" in row for row in rows)
    pickup = runtime_state.get("pickup", {})
    result = {"map": LEVEL, "fixture": target, "signal_matches": signals,
              "runtime_errors": runtime_errors, "pie_stopped": stopped, "runtime_state": runtime_state,
              "verified": (signals == 1 and runtime_errors == 0 and stopped
                           and pickup.get("IsCollected") is True and pickup.get("bHidden") is True)}
    result["score_hud_verified"] = score_hud_verified(rows)
    if args.require_score_hud:
        result["verified"] = result["verified"] and result["score_hud_verified"]
    if args.hazard:
        result["health_hud_verified"] = health_hud_verified(rows)
        result["verified"] = result["health_hud_verified"] and runtime_errors == 0 and stopped
    if args.exit or args.restart:
        result["exit_verified"] = exit_verified(rows)
        result["verified"] = result["exit_verified"] and signals == 3 and runtime_errors == 0 and stopped
    if args.restart:
        sequence = [row.split("SDK_SCORE_HUD ", 1)[1].strip() for row in rows if "SDK_SCORE_HUD " in row]
        restored = [row for row in rows if "SDK_RESTART locked=1 open=0 text=STATE: PLAYING" in row]
        result["restart_verified"] = (
            sequence == [f"cores={value} score={value} text=Cores: {value} / 3" for value in (0, 1, 2, 3, 0)]
            and len(restored) == 1 and pickup.get("IsCollected") is False and pickup.get("bHidden") is False
        )
        result["verified"] = result["verified"] and result["restart_verified"]
    if args.patrol:
        marker = "LogSDKPickupHUD: Display: SDK_PATROL waypoint="
        arrivals = [row.split(marker, 1)[1].strip() for row in rows if marker in row]
        result["patrol_waypoints"] = arrivals
        result["verified"] = arrivals[:2] == ["1", "0"] and runtime_errors == 0 and stopped
    if args.telekinesis:
        marker = "LogSDKPickupHUD: Display: SDK_TELEKINESIS "
        events = [row.split(marker, 1)[1].strip() for row in rows if marker in row]
        result["telekinesis_events"] = events
        result["verified"] = (events == ["range_rejected", "grabbed", "moved", "released",
                                         "grabbed", "thrown", "wall_hit"]
                              and runtime_errors == 0 and stopped)
    report = "exit-pie-result.json" if (args.exit or args.restart) else ("hazard-pie-result.json" if args.hazard else "pickup-pie-result.json")
    if args.telekinesis:
        report = "telekinesis-pie-result.json"
    if args.patrol:
        report = "patrol-pie-result.json"
    if args.restart:
        report = "restart-pie-result.json"
    (project.parent.parent / report).write_text(json.dumps(result, indent=2))
    print(json.dumps(result))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
