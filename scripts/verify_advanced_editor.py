"""Run an isolated UE Python commandlet using a Rust MCP compute receipt."""
import argparse
import json
from pathlib import Path
import queue
import subprocess
import threading
import uuid


def rust_receipt(root):
    command = [str(root / "target/debug/uesdk.exe"), "--sdk-root", str(root), "mcp-serve"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
        responses = queue.Queue(maxsize=4)

        def read():
            for line in child.stdout:
                responses.put(line, timeout=20)

        threading.Thread(target=read, daemon=True).start()

        def send(message):
            child.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            child.stdin.flush()

        try:
            send({"id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "sdk-editor-fixture", "version": "1"},
            }})
            if "result" not in json.loads(responses.get(timeout=20)):
                raise RuntimeError("SDK MCP initialization failed")
            send({"method": "notifications/initialized"})
            send({"id": 2, "method": "tools/call", "params": {
                "name": "compute_noise_fixture",
                "arguments": {"document": json.dumps({"width": 1, "height": 1,
                                                       "seed": 42, "output_budget_bytes": 4})},
            }})
            result = json.loads(responses.get(timeout=20))["result"]
            return result.get("structuredContent") or json.loads(result["content"][0]["text"])
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def verify(engine):
    root = Path(__file__).resolve().parents[1]
    parent = root / ".local" / "advanced-engineering-evidence"
    if parent.resolve() != parent:
        raise ValueError("evidence directory redirects outside the SDK")
    folder = parent / f"ue-fixture-{uuid.uuid4().hex[:8]}"
    folder.mkdir(parents=True)
    project = folder / "SdkRuntimeEvidence.uproject"
    project.write_text(json.dumps({"FileVersion": 3, "Category": "", "Plugins": [
        {"Name": "PythonScriptPlugin", "Enabled": True}
    ]}), encoding="utf8")
    receipt = rust_receipt(root)
    (folder / "sdk-receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    x = int(receipt["data"]["values"][0]) % 1000 + 150
    script = folder / "verify.py"
    script.write_text(f"""
import unreal
world = unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
assert world is not None
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actor = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(float({x}), 0.0, 100.0))
assert actor is not None
actual = actor.get_actor_location()
assert abs(actual.x - {x}) < 0.01 and abs(actual.z - 100) < 0.01
unreal.log("SDK_ADVANCED_EDITOR_TRANSFORM_VERIFIED x={{}} z={{}}".format(actual.x, actual.z))
""", encoding="utf8")
    log = folder / "unreal.log"
    with (folder / "console.log").open("w", encoding="utf8") as output:
        subprocess.run([str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(project),
                        "-run=pythonscript", f"-script={script}", "-unattended", "-NullRHI",
                        "-NoSound", "-NoSplash", "-NoP4", f"-abslog={log}"],
                       cwd=folder, stdout=output, stderr=subprocess.STDOUT, timeout=150,
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    marker = [line for line in log.read_text(encoding="utf8", errors="replace").splitlines()
              if f"SDK_ADVANCED_EDITOR_TRANSFORM_VERIFIED x={x}.0 z=100.0" in line]
    if not marker:
        raise RuntimeError(f"No transform evidence in {log}")
    print(marker[-1])
    print(log)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    verify(parser.parse_args().engine.resolve())
