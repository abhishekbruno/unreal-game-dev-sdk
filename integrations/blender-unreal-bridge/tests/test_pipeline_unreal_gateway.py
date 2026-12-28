"""Existing-Unreal-MCP gateway client tests.

The stdio transport is tested against a scripted in-memory process, so no
Unreal Editor and no real MCP server are started.
"""

from __future__ import annotations

import json
import queue
import time

import pytest

from blender_asset_mcp.pipeline.config import UnrealGatewayConfig
from blender_asset_mcp.pipeline.unreal_gateway import (
    MCP_PROTOCOL_VERSION,
    StdioMcpGateway,
    UnconfiguredUnrealGateway,
    UnrealGatewayError,
    gateway_from_config,
    request_import_via_gateway,
    select_import_tool,
)
from blender_asset_mcp.pipeline.unreal_import import UnrealImportPlan

from pipeline_fakes import FakeUnrealGateway, gateway_probe, import_tool


def _plan(tmp_path):
    request_path = tmp_path / "crate_01.unreal_import.json"
    script_path = tmp_path / "crate_01.unreal_import.py"
    report_path = tmp_path / "crate_01.unreal_report.json"
    request = {
        "schema": "blender_asset_unreal_import_request/1",
        "asset_name": "crate_01",
        "fingerprint": "f" * 64,
        "folders": {"root": "/Game/GeneratedAssets/Props/crate_01"},
    }
    return UnrealImportPlan(
        asset_name="crate_01", asset_type="prop", category="Props",
        quality_profile="standard", fingerprint="f" * 64,
        request_path=request_path, script_path=script_path,
        report_path=report_path, request=request)


# ===========================================================================
# select_import_tool
# ===========================================================================

def test_select_import_tool_prefers_dict_payload_argument(tmp_path):
    plan = _plan(tmp_path)
    # Within a tool, a dict payload argument wins over a path argument even if
    # the schema lists the path first.
    both = {"name": "unreal_import_asset", "description": "Import an asset.",
            "inputSchema": {"type": "object", "properties": {
                "request_path": {"type": "string"}, "import_request": {"type": "object"}}}}
    tool, reason, arguments = select_import_tool([both], plan)
    assert tool["name"] == "unreal_import_asset"
    assert reason == ""
    assert arguments == {"import_request": plan.to_request()}
    # Gateway tool order is respected: the first compatible tool is used.
    tools = [
        import_tool("import_asset_request", "import_request", "object"),
        import_tool("unreal_import_asset", "request_path", "string"),
    ]
    tool, _, arguments = select_import_tool(tools, plan)
    assert tool["name"] == "import_asset_request"
    assert arguments == {"import_request": plan.to_request()}


def test_select_import_tool_falls_back_to_request_path(tmp_path):
    plan = _plan(tmp_path)
    tools = [import_tool("unreal_import_asset", "request_path", "string")]
    tool, reason, arguments = select_import_tool(tools, plan)
    assert tool["name"] == "unreal_import_asset"
    assert arguments == {"request_path": str(plan.request_path)}
    assert reason == ""

    # request/import_request -> "request"; payload works too.
    for arg in ("request", "payload"):
        tool, _, arguments = select_import_tool([import_tool("import_asset", arg, "object")], plan)
        assert tool is not None and arguments == {arg: plan.to_request()}


def test_select_import_tool_ignores_non_import_tools(tmp_path):
    plan = _plan(tmp_path)
    tools = [
        {"name": "get_editor_context", "description": "Read the open level.",
         "inputSchema": {"type": "object", "properties": {"request_path": {"type": "string"}}}},
        {"name": "run_console_command", "description": "Execute a console command.",
         "inputSchema": {"type": "object", "properties": {}}},
    ]
    tool, reason, arguments = select_import_tool(tools, plan)
    assert tool is None
    assert arguments == {}
    assert "no import tool" in reason


def test_select_import_tool_requires_recognized_argument_contract(tmp_path):
    plan = _plan(tmp_path)
    tools = [
        {"name": "import_model_file", "description": "Import a model.",
         "inputSchema": {"type": "object", "properties": {"filepath": {"type": "string"}}}},
        {"name": "import_asset", "description": "Import an asset.",
         "inputSchema": {"type": "object", "properties": {"asset_path": {"type": "string"},
                                                           "destination": {"type": "string"}}}},
    ]
    tool, reason, arguments = select_import_tool(tools, plan)
    assert tool is None
    assert arguments == {}
    assert "none accept a recognized" in reason
    assert "import_model_file" in reason and "import_asset" in reason
    assert "asset_path" in reason

    # Missing/odd schema shapes are tolerated.
    tool, reason, _ = select_import_tool([{"name": "import_asset", "inputSchema": "nope"}], plan)
    assert tool is None and "none accept a recognized" in reason


# ===========================================================================
# request_import_via_gateway
# ===========================================================================

def test_request_import_when_gateway_not_configured(tmp_path):
    plan = _plan(tmp_path)
    result = request_import_via_gateway(UnconfiguredUnrealGateway(), plan)
    assert result["ok"] is False
    assert result["executed"] is False
    assert result["status"] == "not_configured"
    assert result["error_type"] == "not_configured"
    assert result["request_path"] == str(plan.request_path)
    assert result["script_path"] == str(plan.script_path)
    assert result["destination"] == "/Game/GeneratedAssets/Props/crate_01"
    assert result["fingerprint"] == "f" * 64
    assert "No import was attempted" in result["message"]


def test_request_import_blocked_by_fail_closed_gateway(tmp_path):
    plan = _plan(tmp_path)
    # Gateway reachable, but only exposes read-only inspection tools.
    read_only = gateway_probe([
        {"name": "get_editor_context", "description": "Read state.",
         "inputSchema": {"type": "object", "properties": {}}},
        {"name": "list_assets", "description": "List project assets.",
         "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}}},
    ])
    gateway = FakeUnrealGateway(read_only)
    result = request_import_via_gateway(gateway, plan)
    assert result["ok"] is False
    assert result["executed"] is False
    assert result["status"] == "blocked_by_gateway"
    assert result["error_type"] == "import_not_allowed_by_gateway"
    assert "fail-closed" in result["message"]
    assert result["tool_names"] == ["get_editor_context", "list_assets"]
    assert gateway.probes == 1
    assert gateway.calls == []  # nothing was called


def test_request_import_reports_unreachable_gateway(tmp_path):
    plan = _plan(tmp_path)
    gateway = FakeUnrealGateway(gateway_probe(ok=False, error_type="gateway_unreachable",
                                              error="connection refused"))
    result = request_import_via_gateway(gateway, plan)
    assert result["status"] == "blocked_by_gateway"
    assert result["executed"] is False
    assert result["error_type"] == "gateway_unreachable"
    assert result["error"] == "connection refused"
    assert gateway.calls == []


def test_request_import_survives_a_broken_gateway(tmp_path):
    plan = _plan(tmp_path)

    class RaisingProbe:
        def probe(self):
            raise RuntimeError("probe exploded")

        def call_tool(self, name, arguments):  # pragma: no cover - not reached
            raise AssertionError("must not be called")

    result = request_import_via_gateway(RaisingProbe(), plan)
    assert result["status"] == "blocked_by_gateway"
    assert result["executed"] is False
    assert result["error_type"] == "gateway_error"
    assert "probe exploded" in result["error"]

    class NonDictProbe:
        def probe(self):
            return ["nope"]

    result = request_import_via_gateway(NonDictProbe(), plan)
    assert result["status"] == "blocked_by_gateway" and result["error_type"] == "gateway_error"


def test_request_import_calls_compatible_tool_once(tmp_path):
    plan = _plan(tmp_path)
    gateway = FakeUnrealGateway(gateway_probe([import_tool("unreal_import_asset", "request_path")]))
    result = request_import_via_gateway(gateway, plan)
    assert result["ok"] is True
    assert result["executed"] is True
    assert result["status"] == "import_requested"
    assert result["tool"] == "unreal_import_asset"
    assert result["result"] == {"content": [{"type": "text", "text": "accepted"}]}
    assert gateway.calls == [("unreal_import_asset",
                              {"request_path": str(plan.request_path)})]
    assert "verification report" in result["message"]

    gateway = FakeUnrealGateway(gateway_probe([import_tool("unreal_import_asset", "import_request",
                                                           "object")]))
    result = request_import_via_gateway(gateway, plan)
    assert result["status"] == "import_requested"
    assert gateway.calls == [("unreal_import_asset", {"import_request": plan.to_request()})]


def test_request_import_tool_failure_is_reported_as_failed(tmp_path):
    plan = _plan(tmp_path)

    def on_call(name, arguments):
        return {"ok": False, "error_type": "tool_error", "error": "Editor is compiling shaders."}

    gateway = FakeUnrealGateway(on_call=on_call)
    result = request_import_via_gateway(gateway, plan)
    assert result["ok"] is False
    assert result["executed"] is True
    assert result["status"] == "failed"
    assert result["error_type"] == "tool_error"
    assert result["tool"] == "unreal_import_asset"
    assert "compiling shaders" in result["error"]
    assert result["result"] == {"ok": False, "error_type": "tool_error",
                                "error": "Editor is compiling shaders."}

    def raising(name, arguments):
        raise TimeoutError("no answer")

    result = request_import_via_gateway(FakeUnrealGateway(on_call=raising), plan)
    assert result["status"] == "failed" and result["executed"] is True
    assert result["error_type"] == "gateway_error"
    assert "TimeoutError" in result["error"]
    assert "raised" in result["error"]

    result = request_import_via_gateway(FakeUnrealGateway(on_call=lambda n, a: "text"), plan)
    assert result["status"] == "failed" and result["error_type"] == "gateway_error"


# ===========================================================================
# Unconfigured gateway + config factory
# ===========================================================================

def test_unconfigured_gateway_never_pretends():
    gateway = UnconfiguredUnrealGateway()
    probe = gateway.probe()
    assert probe["ok"] is False and probe["error_type"] == "not_configured"
    assert probe["policy"] == "not_configured"
    assert probe["tools"] == [] and probe["tool_names"] == []
    call = gateway.call_tool("unreal_import_asset", {})
    assert call["ok"] is False and call["error_type"] == "not_configured"


def test_gateway_from_config():
    assert isinstance(gateway_from_config(UnrealGatewayConfig()), UnconfiguredUnrealGateway)
    gateway = gateway_from_config(UnrealGatewayConfig(
        command="python", args=("-m", "unreal_bridge"), timeout_s=12))
    assert isinstance(gateway, StdioMcpGateway)
    assert gateway.command == "python"
    assert gateway.args == ("-m", "unreal_bridge")
    assert gateway.timeout_s == 12.0


# ===========================================================================
# StdioMcpGateway transport (scripted process)
# ===========================================================================

class _LineStream:
    """Blocking line iterator fed by the scripted server; ends on sentinel."""

    def __init__(self, lines):
        self._lines = lines

    def __iter__(self):
        while True:
            line = self._lines.get()
            if line is None:
                return
            yield line


class _Stdin:
    def __init__(self, proc):
        self._proc = proc
        self.closed = False
        self.writes = []

    def write(self, text):
        if self.closed:
            raise ValueError("I/O operation on closed file")
        self.writes.append(text)
        self._proc.handle(text)
        return len(text)

    def flush(self):
        return None

    def close(self):
        self.closed = True


class ScriptedProcess:
    """A fake MCP server process speaking newline-delimited JSON-RPC."""

    def __init__(self, handler=None, *, stderr_lines=()):
        self.handler = handler or self.default_handler
        self.to_client = queue.Queue()
        self.from_client = queue.Queue()
        self.stderr = _LineStream(self._fill(stderr_lines, close=False))
        self.stdout = _LineStream(self.to_client)
        self.stdin = _Stdin(self)
        self.requests: list[dict] = []
        self.terminated = False
        self.killed = False
        self.wait_calls = 0
        self._closed = False

    def _fill(self, lines, close=True):
        q = queue.Queue()
        for line in lines:
            q.put(line if line.endswith("\n") else line + "\n")
        if close:
            q.put(None)
        return q

    def handle(self, text):
        for raw in text.splitlines():
            if not raw.strip():
                continue
            try:
                message = json.loads(raw)
            except ValueError:
                self.from_client.put(raw)
                continue
            self.requests.append(message)
            self.handler(self, message)

    def reply(self, request_id, result):
        self.to_client.put(json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}) + "\n")

    def reply_error(self, request_id, code, message):
        self.to_client.put(json.dumps({"jsonrpc": "2.0", "id": request_id,
                                       "error": {"code": code, "message": message}}) + "\n")

    def default_handler(self, proc, message):
        method = message.get("method")
        if "id" not in message:  # notification
            return
        if method == "initialize":
            proc.reply(message["id"], {"protocolVersion": MCP_PROTOCOL_VERSION,
                                       "capabilities": {"tools": {}},
                                       "serverInfo": {"name": "fake-unreal", "version": "0"}})
        elif method == "tools/list":
            proc.reply(message["id"], {"tools": [import_tool()]})
        elif method == "tools/call":
            proc.reply(message["id"], {"content": [{"type": "text", "text": "ok"}]})

    # process interface
    def poll(self):
        return 0 if (self.terminated or self.killed) else None

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        self.wait_calls += 1
        return 0 if self.terminated else None

    def kill(self):
        self.killed = True


def _gateway(proc, timeout=5.0):
    spawned = []

    def spawn(argv):
        spawned.append(argv)
        return proc

    gateway = StdioMcpGateway("fake-unreal-mcp", ["--flag"], timeout_s=timeout, spawn=spawn)
    return gateway, spawned


def test_stdio_gateway_probe_initializes_lists_and_reads_tools():
    proc = ScriptedProcess()
    gateway, spawned = _gateway(proc)
    probe = gateway.probe()
    assert probe["ok"] is True
    assert probe["policy"] == "discovered"
    assert probe["tool_names"] == ["unreal_import_asset"]
    assert probe["tools"][0]["name"] == "unreal_import_asset"
    assert spawned == [["fake-unreal-mcp", "--flag"]]
    methods = [m["method"] for m in proc.requests]
    assert methods == ["initialize", "notifications/initialized", "tools/list"]
    init = proc.requests[0]
    assert init["jsonrpc"] == "2.0" and init["id"] == 1
    assert init["params"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert init["params"]["clientInfo"]["name"] == "blender-asset-mcp-pipeline"
    note = proc.requests[1]
    assert "id" not in note and note["params"] == {}
    # Process is reused for later calls: no second initialize.
    call = gateway.call_tool("unreal_import_asset", {"request_path": "x.json"})
    assert call["ok"] is True
    assert call["result"] == {"content": [{"type": "text", "text": "ok"}]}
    assert [m["method"] for m in proc.requests][-1] == "tools/call"
    assert proc.requests[-1]["params"] == {
        "name": "unreal_import_asset", "arguments": {"request_path": "x.json"}}
    assert len(spawned) == 1
    gateway.close()
    assert proc.terminated is True
    assert proc.stdin.closed is True


def test_stdio_gateway_ignores_non_json_log_lines_on_stdout():
    def handler(proc, message):
        if "id" not in message:
            return
        proc.to_client.put("INFO starting tools/list handler\n")
        proc.to_client.put(json.dumps({"jsonrpc": "2.0", "id": 999, "result": {"stale": True}}) + "\n")
        proc.default_handler(proc, message)

    proc = ScriptedProcess(handler)
    gateway, _ = _gateway(proc)
    probe = gateway.probe()
    assert probe["ok"] is True
    assert probe["tool_names"] == ["unreal_import_asset"]


def test_stdio_gateway_tool_iserror_is_reported_as_tool_error():
    def handler(proc, message):
        if message.get("method") == "tools/call":
            proc.reply(message["id"], {
                "isError": True,
                "content": [{"type": "text", "text": "Import failed: destination is dirty."}]})
            return
        proc.default_handler(proc, message)

    proc = ScriptedProcess(handler)
    gateway, _ = _gateway(proc)
    call = gateway.call_tool("unreal_import_asset", {"request_path": "x.json"})
    assert call["ok"] is False
    assert call["error_type"] == "tool_error"
    assert "destination is dirty" in call["error"]
    assert call["result"]["isError"] is True


def test_stdio_gateway_tool_iserror_without_text_uses_fallback():
    def handler(proc, message):
        if message.get("method") == "tools/call":
            proc.reply(message["id"], {"isError": True, "content": []})
            return
        proc.default_handler(proc, message)

    gateway, _ = _gateway(ScriptedProcess(handler))
    call = gateway.call_tool("x", {})
    assert call["ok"] is False and call["error_type"] == "tool_error"
    assert "reported an error" in call["error"]


def test_stdio_gateway_jsonrpc_error_is_unreachable_in_probe():
    def handler(proc, message):
        if message.get("method") in ("tools/list", "tools/call"):
            proc.reply_error(message["id"], -32601, "Method not found")
            return
        proc.default_handler(proc, message)

    gateway, _ = _gateway(ScriptedProcess(handler))
    probe = gateway.probe()
    assert probe["ok"] is False
    assert probe["error_type"] == "gateway_unreachable"
    assert "-32601" in probe["error"] and "Method not found" in probe["error"]
    # call_tool turns transport errors into a structured failure.
    call = gateway.call_tool("x", {})
    assert call["ok"] is False and call["error_type"] == "gateway_error"


def test_stdio_gateway_timeout_is_reported():
    def handler(proc, message):
        return  # never answers

    gateway, _ = _gateway(ScriptedProcess(handler), timeout=0.05)
    probe = gateway.probe()
    assert probe["ok"] is False
    assert probe["error_type"] == "gateway_unreachable"
    assert "Timed out after 0.05s" in probe["error"]


def test_stdio_gateway_process_eof_includes_stderr_tail():
    proc = ScriptedProcess(stderr_lines=["Traceback: ImportError", "ModuleNotFoundError: unreal"])
    gateway, _ = _gateway(proc)

    def handler(proc, message):
        # stderr is drained by a separate thread; wait for it so the assertion
        # on the tail is deterministic, then close stdout without answering.
        deadline = time.monotonic() + 2.0
        while len(gateway._stderr) < 2 and time.monotonic() < deadline:
            time.sleep(0.005)
        proc.to_client.put("not json at all\n")
        proc.to_client.put(None)

    proc.handler = handler
    probe = gateway.probe()
    assert probe["ok"] is False and probe["error_type"] == "gateway_unreachable"
    assert "closed its output" in probe["error"]
    assert "ModuleNotFoundError: unreal" in probe["error"]
    # Only the last few stderr lines are kept in the error message.
    assert "Traceback: ImportError" in gateway.stderr_tail()


def test_stdio_gateway_spawn_failure_is_reported():
    def spawn(argv):
        raise FileNotFoundError("nope.exe")

    gateway = StdioMcpGateway("nope.exe", [], timeout_s=1, spawn=spawn)
    probe = gateway.probe()
    assert probe["ok"] is False and probe["error_type"] == "gateway_unreachable"
    assert "Could not start" in probe["error"] and "nope.exe" in probe["error"]
    call = gateway.call_tool("x", {})
    assert call["ok"] is False and call["error_type"] == "gateway_error"


def test_stdio_gateway_close_handles_unkillable_process():
    class Stubborn(ScriptedProcess):
        def poll(self):
            return None

        def terminate(self):
            self.terminated = True

        def wait(self, timeout=None):
            raise TimeoutError("still running")

        def kill(self):
            self.killed = True

    gateway, _ = _gateway(Stubborn())
    gateway.probe()
    gateway.close()
    gateway.close()  # idempotent

    class Stubborn2(ScriptedProcess):
        def poll(self):
            return None

        def terminate(self):
            raise OSError("cannot terminate")

    gateway, _ = _gateway(Stubborn2())
    gateway.probe()
    gateway.close()  # never raises
