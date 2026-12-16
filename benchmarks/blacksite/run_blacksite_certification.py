"""Independent SDK V2 certification runner for Project Blacksite."""

import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
BLACKSITE = ROOT / "benchmarks" / "blacksite"
PROJECT = BLACKSITE / "Blacksite.uproject"
PORT = 51184


def verify_and_install_blacksite_plugins(engine: Path) -> dict:
    engine_manifest = engine / "Engine" / "Binaries" / "Win64" / "UnrealEditor.modules"
    engine_id = json.loads(engine_manifest.read_text(encoding="utf-8-sig"))["BuildId"]

    pkg_dir = ROOT / ".local" / "Build" / "BlacksiteCore"
    host_plugin = pkg_dir / "HostProject" / "Plugins" / "BlacksiteCore"
    src_bin = (pkg_dir / "Binaries" / "Win64") if (pkg_dir / "Binaries" / "Win64").is_dir() else (host_plugin / "Binaries" / "Win64")
    manifest = json.loads((src_bin / "UnrealEditor.modules").read_text(encoding="utf-8-sig"))
    if manifest["BuildId"] != engine_id:
        raise RuntimeError(f"BlacksiteCore BuildId {manifest['BuildId']} != Engine {engine_id}")

    dst_bin = BLACKSITE / "Plugins" / "BlacksiteCore" / "Binaries" / "Win64"
    dst_bin.mkdir(parents=True, exist_ok=True)
    for item in src_bin.iterdir():
        if item.is_file():
            shutil.copy2(item, dst_bin / item.name)

    # Stage AntigravityWorldState plugin binaries for UE 5.8.4 if not yet present in Blacksite
    aws_dst = BLACKSITE / "Plugins" / "AntigravityWorldState"
    aws_src = ROOT / ".local" / "SdkCertification" / "Plugins" / "AntigravityWorldState"
    if not (aws_dst / "Binaries" / "Win64" / "UnrealEditor.modules").is_file() and aws_src.is_dir():
        shutil.copytree(aws_src, aws_dst, dirs_exist_ok=True)

    return {
        "engine_build_id": engine_id,
        "blacksite_core_dll": str(dst_bin / manifest["Modules"]["BlacksiteCore"]),
        "antigravity_world_state_present": (aws_dst / "AntigravityWorldState.uplugin").is_file(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    args = parser.parse_args()

    engine = args.engine.resolve(strict=True)
    bridge = args.bridge.resolve(strict=True)
    project = PROJECT.resolve(strict=True)
    uesdk = (ROOT / "target" / "release" / "uesdk.exe").resolve(strict=True)

    plugin_info = verify_and_install_blacksite_plugins(engine)

    # 1. Rust-native project inspection
    rust_inspect = subprocess.run(
        [str(uesdk), "--sdk-root", str(ROOT), "project", "inspect", "--uproject", str(project), "--engine", str(engine)],
        capture_output=True,
        text=True,
        check=True,
    )
    rust_project_meta = json.loads(rust_inspect.stdout)

    # 2. Launch independent Blacksite editor with BlacksiteAutoTest on loopback port 51184
    sys.path.insert(0, str(bridge / "src"))
    from unreal_antigravity_bridge.mcp.session import UnrealSession
    from unreal_antigravity_bridge.windows.adapter import WindowsPlatformAdapter

    launch = WindowsPlatformAdapter().launch_editor(
        project,
        engine,
        PORT,
        extra_args=["-BlacksiteAutoTest"],
    )
    pid = launch["pid"]
    print(f"Launched Blacksite UE 5.8.4 editor PID={pid} on loopback port {PORT}", flush=True)

    listener_up = False
    for _ in range(45):
        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=1):
                listener_up = True
                break
        except OSError:
            time.sleep(2)
    if not listener_up:
        raise RuntimeError("Blacksite UnrealEditor MCP listener did not open on 127.0.0.1:51184")

    # 3. Rust-native bridge status check
    rust_bridge = subprocess.run(
        [str(uesdk), "--sdk-root", str(ROOT), "bridge", "status", "--endpoint", f"http://127.0.0.1:{PORT}/mcp"],
        capture_output=True,
        text=True,
        check=True,
    )
    rust_bridge_status = json.loads(rust_bridge.stdout)

    # 3b. Exercise Rust sdk-mcp stdio server live against the running Blacksite UE 5.8.4 editor
    mcp_proc = subprocess.Popen(
        [str(uesdk), "--sdk-root", str(ROOT), "mcp-serve"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert mcp_proc.stdin and mcp_proc.stdout
    mcp_reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "blacksite-cert", "version": "2.0.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "unreal_read_tool",
                "arguments": {
                    "endpoint": f"http://127.0.0.1:{PORT}/mcp",
                    "uproject_path": str(project),
                    "engine_root": str(engine),
                    "toolset_name": "AntigravityWorldState.BridgeWorldStateToolset",
                    "tool_name": "GetWorldState",
                    "arguments": {},
                },
            },
        },
    ]
    for msg in mcp_reqs:
        mcp_proc.stdin.write(json.dumps(msg) + "\n")
    mcp_proc.stdin.flush()
    mcp_init = json.loads(mcp_proc.stdout.readline())
    mcp_world_call = json.loads(mcp_proc.stdout.readline())
    mcp_proc.stdin.close()
    mcp_proc.wait(timeout=10)

    session = UnrealSession(f"http://127.0.0.1:{PORT}/mcp", timeout=30, auto_save=False)
    session.connect()
    session.verify_identity(project, engine)
    world_before = session.invoke("AntigravityWorldState.BridgeWorldStateToolset", "GetWorldState")

    # Save an independent Blacksite map if not already persisted on disk
    map_disk = BLACKSITE / "Content" / "Blacksite" / "Maps" / "Blacksite_Main.umap"
    log_path = BLACKSITE / "Saved" / "Logs" / "Blacksite.log"
    offset = log_path.stat().st_size if log_path.is_file() else 0

    started = False
    pie_stopped = False
    try:
        session.invoke(
            "EditorToolset.EditorAppToolset",
            "StartPIE",
            options={"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 1},
        )
        started = True
        if session.invoke("EditorToolset.EditorAppToolset", "IsPIERunning") is not True:
            raise RuntimeError("Blacksite PIE failed to enter running state")
        time.sleep(5)
    finally:
        if started and session.invoke("EditorToolset.EditorAppToolset", "IsPIERunning") is True:
            session.invoke("EditorToolset.EditorAppToolset", "StopPIE")
        pie_stopped = session.invoke("EditorToolset.EditorAppToolset", "IsPIERunning") is False

    # Gracefully close editor so log flushes cleanly
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", f"Stop-Process -Id {pid} -ErrorAction SilentlyContinue"],
        check=False,
    )
    time.sleep(2)

    rows = []
    if log_path.is_file():
        with log_path.open("rb") as fh:
            fh.seek(offset)
            rows = fh.read().decode("utf-8", "replace").splitlines()

    markers = [
        "BLACKSITE_STAGE_READY",
        "BLACKSITE_HUD clearance=0 integrity=100 state=INFILTRATING",
        "BLACKSITE_GATE_LOCKED clearance=0 required=3",
        "BLACKSITE_BEACON_ACTIVATED index=1",
        "BLACKSITE_BEACON_ACTIVATED index=2",
        "BLACKSITE_BEACON_ACTIVATED index=3",
        "BLACKSITE_SUIT_DEPLETED",
        "BLACKSITE_GATE_OPEN clearance=3",
        "BLACKSITE_STATE: EXTRACTED",
    ]
    matched = []
    cursor = "\n".join(rows)
    pos = 0
    for m in markers:
        idx = cursor.find(m, pos)
        if idx != -1:
            matched.append(m)
            pos = idx + len(m)

    physics_hits = [r for r in rows if "BLACKSITE_PHYSICS_HIT" in r]
    drone_waypoints = [r for r in rows if "BLACKSITE_DRONE_WAYPOINT" in r]
    runtime_errors = [r for r in rows if "LogScript: Error" in r or "Blueprint Runtime Error" in r]

    result = {
        "project": rust_project_meta,
        "plugin_info": plugin_info,
        "rust_bridge_status": rust_bridge_status,
        "rust_mcp_live_world": {
            "init_ok": "result" in mcp_init,
            "world_call": mcp_world_call,
        },
        "world_before_pie": world_before,
        "map_disk_exists": map_disk.is_file(),
        "pie_stopped": pie_stopped,
        "matched_markers": matched,
        "missing_markers": [m for m in markers if m not in matched],
        "physics_hits": physics_hits,
        "drone_waypoints_count": len(drone_waypoints),
        "runtime_errors": runtime_errors,
        "verified": (
            len(matched) == len(markers)
            and len(physics_hits) >= 1
            and len(drone_waypoints) >= 2
            and len(runtime_errors) == 0
            and pie_stopped
        ),
    }

    out_path = ROOT / "reports" / "local" / "blacksite-certification.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
