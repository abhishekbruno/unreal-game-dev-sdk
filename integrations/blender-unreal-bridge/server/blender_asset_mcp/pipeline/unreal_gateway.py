"""Client for the *existing* Unreal MCP server (``unreal-antigravity-bridge``).

The pipeline never starts Unreal Editor, never installs a new Unreal plugin and
never bypasses the Unreal MCP gateway's policy. It can optionally spawn the
already-configured Unreal MCP command, discover which tools the gateway
currently exposes, and call an import tool **only if** the gateway allows one
with a request-shaped argument contract. Otherwise it reports
``blocked_by_gateway_policy`` and the operator uses the generated import
request + Unreal Python script through the existing operator-review flow.

The transport is MCP over stdio (JSON-RPC 2.0, newline-delimited messages).
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from collections import deque
from typing import Any, Callable, Protocol, Sequence, runtime_checkable

from .config import UnrealGatewayConfig
from .unreal_import import UnrealImportPlan

MCP_PROTOCOL_VERSION = "2025-06-18"

_IMPORT_TOOL_HINTS = (
    "import_asset", "asset_import", "import_assets", "importtask",
    "assetimporttask", "import_mesh", "import_model", "import_file",
)
# Argument names this pipeline knows how to fill, in priority order.
_DICT_REQUEST_ARGS = ("import_request", "request", "payload")
_PATH_REQUEST_ARGS = ("request_path",)


class UnrealGatewayError(RuntimeError):
    """Transport or protocol failure talking to the Unreal MCP gateway."""


@runtime_checkable
class UnrealGateway(Protocol):
    """Interface the pipeline uses for the existing Unreal MCP."""

    def probe(self) -> dict:  # pragma: no cover - protocol
        ...

    def call_tool(self, name: str, arguments: dict) -> dict:  # pragma: no cover - protocol
        ...


class UnconfiguredUnrealGateway:
    """Used when no Unreal MCP command is configured.

    It never pretends to have executed anything.
    """

    def probe(self) -> dict:
        return {
            "ok": False,
            "error_type": "not_configured",
            "error": (
                "No existing Unreal MCP command is configured for the pipeline. "
                "The Antigravity agent should call the existing unreal-mcp server "
                "directly, or set BLENDER_ASSET_UNREAL_MCP_COMMAND/ARGS to the "
                "existing gateway launcher."),
            "tools": [],
            "tool_names": [],
            "policy": "not_configured",
        }

    def call_tool(self, name: str, arguments: dict) -> dict:
        return {
            "ok": False,
            "error_type": "not_configured",
            "error": f"Cannot call {name!r}: no Unreal MCP gateway is configured.",
        }


class StdioMcpGateway:
    """Minimal MCP stdio client for the existing Unreal MCP gateway command."""

    def __init__(
        self,
        command: str,
        args: Sequence[str] = (),
        *,
        timeout_s: float = 60.0,
        env: dict[str, str] | None = None,
        spawn: Callable | None = None,
    ) -> None:
        self.command = command
        self.args = tuple(args)
        self.timeout_s = float(timeout_s)
        self._extra_env = dict(env or {})
        self._spawn = spawn
        self._proc = None
        self._lines: queue.Queue = queue.Queue()
        self._stderr: deque[str] = deque(maxlen=40)
        self._lock = threading.Lock()
        self._next_id = 0
        self._initialized = False

    # -- process management ------------------------------------------------
    def _start(self) -> None:
        if self._proc is not None:
            return
        argv = [self.command, *self.args]
        if self._spawn is not None:
            try:
                self._proc = self._spawn(argv)
            except Exception as exc:  # noqa: BLE001 - same contract as Popen
                raise UnrealGatewayError(
                    f"Could not start Unreal MCP command {self.command!r}: {exc}") from exc
        else:
            env = os.environ.copy()
            env.update(self._extra_env)
            try:
                self._proc = subprocess.Popen(
                    argv,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    env=env,
                )
            except OSError as exc:
                raise UnrealGatewayError(
                    f"Could not start Unreal MCP command {self.command!r}: {exc}") from exc
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()

    def _read_stdout(self) -> None:
        stream = getattr(self._proc, "stdout", None)
        if stream is None:
            self._lines.put(None)
            return
        try:
            for line in stream:
                self._lines.put(line)
        except Exception:  # noqa: BLE001 - stream closed mid-read
            pass
        finally:
            self._lines.put(None)

    def _read_stderr(self) -> None:
        stream = getattr(self._proc, "stderr", None)
        if stream is None:
            return
        try:
            for line in stream:
                text = str(line).rstrip()
                if text:
                    self._stderr.append(text[:400])
        except Exception:  # noqa: BLE001
            pass

    def stderr_tail(self) -> str:
        return " | ".join(list(self._stderr)[-5:])

    def close(self) -> None:
        proc = self._proc
        self._proc = None
        self._initialized = False
        if proc is None:
            return
        try:
            if getattr(proc, "stdin", None) is not None and not proc.stdin.closed:
                proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except Exception:  # noqa: BLE001
                    proc.kill()
        except Exception:  # noqa: BLE001
            pass

    def __enter__(self) -> "StdioMcpGateway":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    # -- JSON-RPC over newline-delimited stdio ------------------------------
    def _send(self, payload: dict) -> None:
        stdin = getattr(self._proc, "stdin", None)
        if stdin is None:
            raise UnrealGatewayError("Unreal MCP process has no stdin pipe.")
        try:
            stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
            stdin.flush()
        except (OSError, ValueError) as exc:
            raise UnrealGatewayError(
                f"Could not write to Unreal MCP stdin: {exc}") from exc

    def _request(self, method: str, params: dict, timeout: float | None = None) -> dict:
        with self._lock:
            try:
                self._start()
            except UnrealGatewayError:
                raise
            self._next_id += 1
            request_id = self._next_id
            self._send({"jsonrpc": "2.0", "id": request_id, "method": method,
                        "params": params})
            deadline = time.monotonic() + (timeout if timeout is not None else self.timeout_s)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise UnrealGatewayError(
                        f"Timed out after {self.timeout_s:g}s waiting for the "
                        f"Unreal MCP response to {method!r}.")
                try:
                    line = self._lines.get(timeout=remaining)
                except queue.Empty:
                    raise UnrealGatewayError(
                        f"Timed out after {self.timeout_s:g}s waiting for the "
                        f"Unreal MCP response to {method!r}.") from None
                if line is None:
                    tail = self.stderr_tail()
                    raise UnrealGatewayError(
                        "Unreal MCP process closed its output before answering "
                        f"{method!r}." + (f" stderr: {tail}" if tail else ""))
                text = line.strip()
                if not text:
                    continue
                try:
                    message = json.loads(text)
                except ValueError:
                    # Servers sometimes log to stdout; ignore non-JSON lines.
                    continue
                if not isinstance(message, dict) or message.get("id") != request_id:
                    continue
                if "error" in message:
                    error = message.get("error") or {}
                    if isinstance(error, dict):
                        raise UnrealGatewayError(
                            f"Unreal MCP {method} error {error.get('code')}: "
                            f"{error.get('message')}")
                    raise UnrealGatewayError(f"Unreal MCP {method} error: {error}")
                result = message.get("result")
                return result if isinstance(result, dict) else {"value": result}

    def initialize(self) -> dict:
        result = self._request("initialize", {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "blender-asset-mcp-pipeline", "version": "1.0.0"},
        })
        # Notification (no id) — the server does not answer it.
        with self._lock:
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized",
                        "params": {}})
            self._initialized = True
        return result

    def list_tools(self) -> list[dict]:
        if not self._initialized:
            self.initialize()
        result = self._request("tools/list", {})
        tools = result.get("tools") if isinstance(result, dict) else None
        return [t for t in (tools or []) if isinstance(t, dict)]

    def call_tool(self, name: str, arguments: dict) -> dict:
        try:
            if not self._initialized:
                self.initialize()
            result = self._request("tools/call", {"name": name, "arguments": arguments})
        except UnrealGatewayError as exc:
            return {"ok": False, "error": str(exc), "error_type": "gateway_error"}
        is_error = bool(result.get("isError")) if isinstance(result, dict) else False
        payload = {"ok": not is_error, "result": result}
        if is_error:
            payload["error_type"] = "tool_error"
            payload["error"] = _summarize_tool_error(result)
        return payload

    def probe(self) -> dict:
        try:
            tools = self.list_tools()
        except UnrealGatewayError as exc:
            return {
                "ok": False,
                "error_type": "gateway_unreachable",
                "error": str(exc),
                "tools": [],
                "tool_names": [],
                "policy": "unavailable",
            }
        names = sorted(str(t.get("name")) for t in tools if t.get("name"))
        return {
            "ok": True,
            "error_type": None,
            "error": None,
            "tools": tools,
            "tool_names": names,
            "policy": "discovered",
        }


def _summarize_tool_error(result: dict) -> str:
    content = result.get("content")
    if isinstance(content, list):
        texts = [str(c.get("text")) for c in content
                 if isinstance(c, dict) and c.get("type") == "text"]
        if texts:
            return " ".join(texts)[:500]
    return "Unreal MCP import tool reported an error."


def gateway_from_config(config: UnrealGatewayConfig) -> UnrealGateway:
    if not config.configured:
        return UnconfiguredUnrealGateway()
    return StdioMcpGateway(config.command or "", config.args, timeout_s=config.timeout_s)


def _schema_properties(tool: dict) -> dict:
    schema = tool.get("inputSchema") or tool.get("input_schema") or {}
    if isinstance(schema, dict) and isinstance(schema.get("properties"), dict):
        return schema["properties"]
    return {}


def select_import_tool(
    tools: list[dict], plan: UnrealImportPlan
) -> tuple[dict | None, str, dict]:
    """Pick a gateway-allowed import tool and build its arguments.

    Only tools that look like an import capability *and* accept a request
    payload/path argument are eligible. Returns
    ``(tool, reason, arguments)``; ``tool`` is ``None`` when no compatible
    tool is exposed, with ``reason`` explaining why.
    """
    candidates = []
    for tool in tools:
        name = str(tool.get("name") or "")
        description = str(tool.get("description") or "")
        haystack = f"{name} {description}".lower()
        if any(hint in haystack for hint in _IMPORT_TOOL_HINTS):
            candidates.append(tool)
    if not candidates:
        return None, (
            "The configured Unreal MCP gateway exposes no import tool "
            "(no tool matching asset/mesh import capabilities was found)."), {}
    reasons = []
    for tool in candidates:
        properties = _schema_properties(tool)
        for arg in _DICT_REQUEST_ARGS:
            if arg in properties:
                return tool, "", {arg: plan.to_request()}
        for arg in _PATH_REQUEST_ARGS:
            if arg in properties:
                return tool, "", {arg: str(plan.request_path)}
        reasons.append(
            f"{tool.get('name')} (arguments: {sorted(properties) or 'none'})")
    return None, (
        "The gateway exposes import-like tool(s) but none accept a recognized "
        "request payload/path argument: " + "; ".join(reasons)), {}


def request_import_via_gateway(
    gateway: UnrealGateway, plan: UnrealImportPlan
) -> dict:
    """Probe the gateway and request the import if policy allows it.

    Never raises for transport/policy problems; returns a structured result
    with ``executed`` telling the caller whether an import tool was called.
    """
    try:
        probe = gateway.probe()
    except Exception as exc:  # noqa: BLE001 - a broken gateway is a reported state
        probe = {"ok": False, "error_type": "gateway_error",
                 "error": f"Unreal MCP gateway probe raised {type(exc).__name__}: {exc}",
                 "tools": [], "tool_names": []}
    if not isinstance(probe, dict):
        probe = {"ok": False, "error_type": "gateway_error",
                 "error": "Unreal MCP gateway probe returned a non-object.",
                 "tools": [], "tool_names": []}
    base = {
        "request_path": str(plan.request_path),
        "script_path": str(plan.script_path),
        "report_path": str(plan.report_path),
        "destination": plan.destination_root,
        "fingerprint": plan.fingerprint,
    }
    if not probe.get("ok"):
        error_type = probe.get("error_type") or "gateway_unreachable"
        status = "not_configured" if error_type == "not_configured" else "blocked_by_gateway"
        return {
            **base,
            "ok": False,
            "executed": False,
            "status": status,
            "error_type": error_type,
            "error": probe.get("error"),
            "tool_names": probe.get("tool_names") or [],
            "message": (
                "No import was attempted. The import request and Unreal Python "
                "script are ready for the existing Unreal MCP / operator review "
                "flow."),
        }
    tools = probe.get("tools") or []
    tool, reason, arguments = select_import_tool(tools, plan)
    if tool is None:
        return {
            **base,
            "ok": False,
            "executed": False,
            "status": "blocked_by_gateway",
            "error_type": "import_not_allowed_by_gateway",
            "error": reason,
            "tool_names": probe.get("tool_names") or [],
            "message": (
                "The existing Unreal MCP gateway does not allow an import call "
                "from this pipeline (fail-closed policy). No import was attempted. "
                "Use the generated request/script through the existing Unreal MCP "
                "or operator-review flow."),
        }
    tool_name = str(tool.get("name"))
    try:
        call = gateway.call_tool(tool_name, arguments)
    except Exception as exc:  # noqa: BLE001
        call = {"ok": False, "error_type": "gateway_error",
                "error": f"Unreal MCP tool {tool_name} raised {type(exc).__name__}: {exc}"}
    if not isinstance(call, dict):
        call = {"ok": False, "error_type": "gateway_error",
                "error": f"Unreal MCP tool {tool_name} returned a non-object."}
    if not call.get("ok"):
        return {
            **base,
            "ok": False,
            "executed": True,
            "status": "failed",
            "error_type": call.get("error_type") or "import_tool_failed",
            "error": call.get("error") or "Unreal MCP import tool reported failure.",
            "tool": tool_name,
            "result": call,
            "tool_names": probe.get("tool_names") or [],
            "message": "The Unreal MCP import tool was called but reported failure.",
        }
    return {
        **base,
        "ok": True,
        "executed": True,
        "status": "import_requested",
        "tool": tool_name,
        "result": call.get("result"),
        "tool_names": probe.get("tool_names") or [],
        "message": (
            "Import tool accepted the request. Record the Unreal verification "
            "report with pipeline_record_import_result once the generated "
            "report JSON exists."),
    }


__all__ = [
    "MCP_PROTOCOL_VERSION",
    "StdioMcpGateway",
    "UnconfiguredUnrealGateway",
    "UnrealGateway",
    "UnrealGatewayError",
    "gateway_from_config",
    "request_import_via_gateway",
    "select_import_tool",
]
