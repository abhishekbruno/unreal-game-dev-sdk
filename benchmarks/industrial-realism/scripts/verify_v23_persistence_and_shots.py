"""
SDK V2.3 Live Reopen Persistence, Loopback MCP Verification, and DX12 Lumen Screenshot Capture.
Runs inside UnrealEditor.exe (with real D3D12 Lumen viewport), verifies:
  1. Reopened level & Blender assets persisted cleanly (0 dirty packages)
  2. Live loopback MCP (http://127.0.0.1:51196/mcp) initialize + tools/list + GetWorldState
  3. 3 settled D3D12 Lumen screenshots saved to <SDK>/evidence/After/
  4. Clean automatic quit_editor()
"""

import json
import shutil
import threading
import time
import urllib.request
from pathlib import Path

import unreal

BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
SDK_ROOT = BENCHMARK_ROOT.parents[1]
EVIDENCE_AFTER = SDK_ROOT / "evidence" / "After"
EVIDENCE_RUNTIME = SDK_ROOT / "evidence" / "Runtime"
SHOTS_DIR = BENCHMARK_ROOT / "Saved" / "Screenshots" / "WindowsEditor"

SHOT_PLANS = [
    {
        "filename": "v23_blender_manifold_hall.png",
        "cam_loc": (1010.0, 75.0, 125.0),
        "look_at": (1160.0, 300.0, 62.0),
        "description": "Close-up of Blender-manufactured SM_HighPressureManifold in Machinery Hall showing front valve tree and brass gauge",
    },
    {
        "filename": "v23_blender_switchgear_powerroom.png",
        "cam_loc": (2960.0, 1265.0, 128.0),
        "look_at": (2720.0, 1120.0, 108.0),
        "description": "Unobstructed close-up of Blender-manufactured SM_SwitchgearCabinet in Power Room",
    },
    {
        "filename": "v23_blender_machinery_hall.png",
        "cam_loc": (890.0, -390.0, 225.0),
        "look_at": (1620.0, 180.0, 90.0),
        "description": "Machinery Hall wide view showing integrated Blender manifold, switchgear, turbines, and volumetric haze",
    },
]

STATE = {
    "phase": "warmup",
    "next_action_at": time.monotonic() + 5.0,
    "shot_idx": 0,
    "waiting_copy": False,
    "mcp_thread_done": False,
    "mcp_result": {},
    "captured": [],
    "handle": None,
}


def probe_loopback_mcp():
    sid = None

    def rpc(method, params, mid=1):
        nonlocal sid
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if sid:
            headers["Mcp-Session-Id"] = sid
        payload = {"jsonrpc": "2.0", "method": method, "params": params}
        if mid is not None:
            payload["id"] = mid
        req = urllib.request.Request("http://127.0.0.1:51196/mcp", data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=8) as r:
            if r.headers.get("Mcp-Session-Id"):
                sid = r.headers.get("Mcp-Session-Id")
            raw = r.read().decode()
        if not raw.strip():
            return {}
        for line in raw.splitlines():
            if line.startswith("data:"):
                raw = line[5:].strip()
        return json.loads(raw)

    try:
        init_res = rpc(
            "initialize",
            {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "sdk-v23-verifier", "version": "2.3"}},
            1,
        )
        try:
            rpc("notifications/initialized", {}, None)
        except Exception:
            pass
        tools_res = rpc("tools/list", {}, 2)
        tool_names = [t["name"] for t in tools_res.get("result", {}).get("tools", [])]

        # Call GetWorldState directly or via meta-tool execute_tool/call_tool if present
        ws_res = None
        if "GetWorldState" in tool_names:
            ws_res = rpc("tools/call", {"name": "GetWorldState", "arguments": {}}, 3)
        elif "call_tool" in tool_names:
            ws_res = rpc(
                "tools/call",
                {"name": "call_tool", "arguments": {"toolset_name": "AntigravityWorldState.BridgeWorldStateToolset", "tool_name": "GetWorldState", "arguments": {}}},
                3,
            )
        elif "execute_tool" in tool_names:
            ws_res = rpc(
                "tools/call",
                {"name": "execute_tool", "arguments": {"toolset": "AntigravityWorldState.BridgeWorldStateToolset", "tool": "GetWorldState", "arguments": {}}},
                3,
            )
        elif "list_toolsets" in tool_names:
            ws_res = rpc("tools/call", {"name": "list_toolsets", "arguments": {}}, 3)

        STATE["mcp_result"] = {
            "endpoint": "http://127.0.0.1:51196/mcp",
            "session_id": sid,
            "server_info": init_res.get("result", {}),
            "exposed_tools": tool_names,
            "tool_call_probe": ws_res,
        }
    except Exception as exc:
        STATE["mcp_result"] = {"endpoint": "http://127.0.0.1:51196/mcp", "error": str(exc)}
    finally:
        STATE["mcp_thread_done"] = True


def verify_disk_and_world_state():
    eal = unreal.EditorAssetLibrary
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.EditorLevelLibrary.get_editor_world()

    required_assets = [
        "/Game/IndustrialRealism/Props/SM_HighPressureManifold",
        "/Game/IndustrialRealism/Props/SM_SwitchgearCabinet",
        "/Game/IndustrialRealism/Props/Textures/T_IndustrialSteel_D",
        "/Game/IndustrialRealism/Props/Textures/T_IndustrialSteel_N",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_PaintedSteel",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_BrushedSteel",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_DarkIron",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_SafetyRed",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_BrassGauge",
        "/Game/IndustrialRealism/Props/Materials/MI_M_Blender_AmberIndicator",
    ]
    asset_checks = {p: bool(eal.does_asset_exist(p)) for p in required_assets}

    blender_actors = []
    all_actors = list(actor_sub.get_all_level_actors())
    for act in all_actors:
        lbl = act.get_actor_label()
        if lbl.startswith("Blender_"):
            loc = act.get_actor_location()
            rot = act.get_actor_rotation()
            mesh_name = None
            if hasattr(act, "static_mesh_component") and act.static_mesh_component:
                sm = act.static_mesh_component.static_mesh
                mesh_name = sm.get_path_name() if sm else None
            blender_actors.append(
                {
                    "label": lbl,
                    "mesh": mesh_name,
                    "location": [round(loc.x, 2), round(loc.y, 2), round(loc.z, 2)],
                    "rotation": [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
                }
            )

    dirty_maps = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    dirty_content = [str(p.get_name()) for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]

    return {
        "world_name": world.get_name() if world else None,
        "total_actors": len(all_actors),
        "dirty_maps": dirty_maps,
        "dirty_content": dirty_content,
        "asset_checks": asset_checks,
        "all_assets_persisted": all(asset_checks.values()),
        "blender_actors": sorted(blender_actors, key=lambda x: x["label"]),
    }


def on_slate_tick(_delta):
    now = time.monotonic()
    if now < STATE["next_action_at"]:
        return

    phase = STATE["phase"]

    if phase == "warmup":
        # Start loopback MCP server and launch thread probe
        unreal.SystemLibrary.execute_console_command(None, "ModelContextProtocol.StartServer 51196")
        STATE["world_check"] = verify_disk_and_world_state()
        t = threading.Thread(target=probe_loopback_mcp, daemon=True)
        t.start()
        STATE["phase"] = "wait_mcp"
        STATE["next_action_at"] = now + 2.0
        return

    if phase == "wait_mcp":
        if not STATE["mcp_thread_done"] and now < STATE["next_action_at"] + 6.0:
            STATE["next_action_at"] = now + 0.5
            return
        EVIDENCE_AFTER.mkdir(parents=True, exist_ok=True)
        EVIDENCE_RUNTIME.mkdir(parents=True, exist_ok=True)
        persistence_report = {
            **STATE["world_check"],
            "mcp_live_probe": STATE["mcp_result"],
        }
        (EVIDENCE_RUNTIME / "reopen_persistence_v23.json").write_text(
            json.dumps(persistence_report, indent=2), encoding="utf-8"
        )
        STATE["phase"] = "move_camera"
        STATE["next_action_at"] = now + 0.5
        return

    if phase == "move_camera":
        idx = STATE["shot_idx"]
        if idx >= len(SHOT_PLANS):
            STATE["phase"] = "finish"
            STATE["next_action_at"] = now + 0.5
            return
        plan = SHOT_PLANS[idx]
        loc = unreal.Vector(*plan["cam_loc"])
        rot = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(*plan["look_at"]))
        ue_sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        ue_sub.set_level_viewport_camera_info(loc, rot)
        # Clear any old screenshot of same name first
        for p in SHOTS_DIR.glob(f"{Path(plan['filename']).stem}*"):
            try:
                p.unlink()
            except OSError:
                pass
        STATE["phase"] = "trigger_shot"
        STATE["next_action_at"] = now + 1.5
        return

    if phase == "trigger_shot":
        plan = SHOT_PLANS[STATE["shot_idx"]]
        unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, plan["filename"])
        STATE["phase"] = "collect_shot"
        STATE["shot_deadline"] = now + 7.0
        STATE["next_action_at"] = now + 2.0
        return

    if phase == "collect_shot":
        plan = SHOT_PLANS[STATE["shot_idx"]]
        src = SHOTS_DIR / plan["filename"]
        if not src.is_file():
            matches = sorted(SHOTS_DIR.glob(f"*{Path(plan['filename']).stem}*.png"))
            src = matches[0] if matches else None
        if (src is None or not src.is_file() or src.stat().st_size < 10_000) and now < STATE.get("shot_deadline", now):
            STATE["next_action_at"] = now + 0.5
            return
        if src and src.is_file():
            dst = EVIDENCE_AFTER / plan["filename"]
            shutil.copy2(src, dst)
            STATE["captured"].append({"path": str(dst), "size_bytes": dst.stat().st_size, "description": plan["description"]})
        STATE["shot_idx"] += 1
        STATE["phase"] = "move_camera"
        STATE["next_action_at"] = now + 0.5
        return

    if phase == "finish":
        (EVIDENCE_RUNTIME / "v23_screenshots_manifest.json").write_text(
            json.dumps({"captured": STATE["captured"]}, indent=2), encoding="utf-8"
        )
        if STATE["handle"] is not None:
            unreal.unregister_slate_post_tick_callback(STATE["handle"])
            STATE["handle"] = None
        print(f"V23_VERIFICATION_COMPLETE shots={len(STATE['captured'])}")
        unreal.SystemLibrary.quit_editor()


def main():
    STATE["handle"] = unreal.register_slate_post_tick_callback(on_slate_tick)


if __name__ == "__main__":
    main()
