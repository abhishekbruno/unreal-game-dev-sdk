"""Submit the disposable vertical-slice map, geometry, or HUD to bridge review."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"
NAMESPACE = "/Game/SDKVerticalSlice/"
LEVEL = NAMESPACE + "Maps/SentinelArena"


def build_actor_plan(spec, project, engine):
    """Bind only the already authored collectible and door assets to the fixture map."""
    scene = "editor_toolset.toolsets.scene.SceneTools"
    actor = "editor_toolset.toolsets.actor.ActorTools"
    assets = "editor_toolset.toolsets.asset.AssetTools"
    instances = [
        (f"SDK_EnergyCore_{index}", spec["collectibles"]["blueprint_name"], position)
        for index, position in enumerate(spec["collectibles"]["locations"], start=1)
    ]
    instances.append(("SDK_ExitDoor", spec["exit_door"]["blueprint_name"],
                      spec["exit_door"]["location"]))
    operations, checks = [], []
    for label, name, position in instances:
        asset = NAMESPACE + "Blueprints/" + name
        if not (project.parent / "Content" / (asset.removeprefix("/Game/") + ".uasset")).is_file():
            raise ValueError(f"Required saved Blueprint not found: {asset}")
        index = len(operations)
        operations.append({"toolset_name": scene, "tool_name": "add_to_scene_from_asset",
                           "arguments": {"asset_path": asset, "name": label,
                                         "xform": {"location": position}}})
        checks.append([{"toolset_name": actor, "tool_name": "get_label",
                        "arguments": {"actor": {"refPath": f"$result:{index}"}},
                        "expected": label}])
    operations.append({"toolset_name": assets, "tool_name": "save_assets",
                       "arguments": {"asset_paths": [LEVEL]}})
    checks.append([{"toolset_name": assets, "tool_name": "is_dirty",
                    "arguments": {"asset_path": LEVEL}, "expected": False}])
    return {"version": 2, "project": str(project), "engine": str(engine), "level": LEVEL,
            "operations": operations, "postconditions": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("bootstrap", "arena", "hud", "actors", "finish-arena"))
    parser.add_argument("--bridge", type=Path, required=True)
    parser.add_argument("--engine", type=Path, required=True)
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The SDK certification project must not be redirected")
    bridge = args.bridge.resolve(strict=True)
    engine = args.engine.resolve(strict=True)
    sys.path.insert(0, str(bridge / "src"))
    from unreal_antigravity_bridge.automation.game_spec import (
        build_arena_geometry_plan, build_ui_review_proposal, sentinel_game_spec,
        validate_game_dependencies, validate_game_spec,
    )

    spec = validate_game_spec(sentinel_game_spec(NAMESPACE))
    if spec["level"] != LEVEL or not validate_game_dependencies(spec)["valid"]:
        parser.error("Certification map or dependencies did not match")

    command = [
        sys.executable, str(bridge / "scripts/inspection_gateway.py"),
        "--project", str(project), "--engine", str(engine),
        "--endpoint", "http://127.0.0.1:51182/mcp", "--operator-review",
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as gateway:
        call_id = 0

        def invoke(method, params):
            nonlocal call_id
            call_id += 1
            gateway.stdin.write(json.dumps({"jsonrpc": "2.0", "id": call_id,
                                            "method": method, "params": params}) + "\n")
            gateway.stdin.flush()
            line = gateway.stdout.readline()
            if not line:
                raise RuntimeError("The gateway closed before replying")
            result = json.loads(line)
            if result.get("id") != call_id:
                raise RuntimeError("Unexpected gateway response ID")
            if "error" in result:
                raise RuntimeError(result["error"].get("message", "Gateway rejected request"))
            return result["result"]

        def call(name, arguments):
            result = invoke("tools/call", {"name": name, "arguments": arguments})
            body = result["content"][0]["text"]
            if result.get("isError"):
                raise RuntimeError(body)
            return json.loads(body)

        try:
            invoke("initialize", {"protocolVersion": "2025-03-26"})
            if args.step == "bootstrap":
                print("Waiting for human review of the new disposable map.", flush=True)
                outcome = call("bootstrap_level", {"level_path": LEVEL, "set_startup_map": False})
            else:
                if args.step in {"actors", "finish-arena"}:
                    plan = build_actor_plan(spec, project, engine)
                    if args.step == "finish-arena":
                        # The prior journal stopped before the hazard spawn. Require the
                        # exact saved map and verify the hazard label is absent on reopen.
                        scene = "editor_toolset.toolsets.scene.SceneTools"
                        actor = "editor_toolset.toolsets.actor.ActorTools"
                        world = call("get_world_status", {})
                        if world.get("level") != LEVEL or not world.get("mutations_ready"):
                            raise RuntimeError("The saved arena is not ready for reconciliation")
                        found = call("call_tool", {"toolset_name": scene, "tool_name": "find_actors",
                                                  "arguments": {"name": "Sentinel_HazardZone",
                                                                "tag": "", "collision_channels": []}})
                        if found.get("returnValue") != []:
                            raise RuntimeError("Expected exact absence of the pending hazard actor")
                        hazard = spec["arena"]["hazard_zone"]
                        index = len(plan["operations"]) - 1
                        plan["operations"].insert(index, {
                            "toolset_name": scene, "tool_name": "add_to_scene_from_asset",
                            "arguments": {"asset_path": "/Engine/BasicShapes/Cube",
                                          "name": hazard["label"],
                                          "xform": {"location": hazard["location"], "scale": hazard["scale"]}},
                        })
                        plan["postconditions"].insert(index, [{
                            "toolset_name": actor, "tool_name": "get_label",
                            "arguments": {"actor": {"refPath": f"$result:{index}"}},
                            "expected": hazard["label"],
                        }])
                else:
                    builder = build_arena_geometry_plan if args.step == "arena" else build_ui_review_proposal
                    plan = builder(spec, project=str(project), engine=str(engine))
                proposal = call("propose_scene_plan", {"plan": plan})
                if not proposal.get("ready_for_review"):
                    keys = ("active_level", "world_clean", "dirty_packages", "note")
                    detail = {key: proposal.get(key) for key in keys}
                    raise RuntimeError(f"The bridge declined review: {detail}")
                print("Waiting for human review of the exact proposal.", flush=True)
                outcome = call("review_scene_plan", {"proposal_id": proposal["id"]})
            detail = {key: outcome[key] for key in ("status", "executed", "umap_bytes", "persistence")
                      if key in outcome}
            print(json.dumps(detail, indent=2))
            return 0 if detail.get("status") in {"bootstrapped", "complete"} else 1
        finally:
            gateway.stdin.close()


if __name__ == "__main__":
    sys.exit(main())
