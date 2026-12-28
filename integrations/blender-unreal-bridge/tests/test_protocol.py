"""Tests for the bridge's request screening (blender_extension/protocol.py).

The module has no bpy import, so it is loaded straight from its file rather
than through the add-on package, whose __init__ needs Blender.
"""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parent.parent / "blender_extension" / "protocol.py"
_spec = importlib.util.spec_from_file_location("ai_bridge_protocol", _PATH)
protocol = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(protocol)


@pytest.mark.parametrize("raw", [
    b"POST / HTTP/1.1\r\n",
    b"GET /favicon.ico HTTP/1.1\r\n",
    b"  options * HTTP/1.1\r\n",
    b"PUT /x HTTP/1.1\r\n",
])
def test_http_request_lines_are_detected(raw):
    assert protocol.looks_like_http(raw)


@pytest.mark.parametrize("raw", [
    b'{"action": "ping"}\n',
    b'  {"action": "GET "}\n',
    b"not json at all\n",
])
def test_json_commands_are_not_mistaken_for_http(raw):
    assert not protocol.looks_like_http(raw)


def test_no_token_configured_lets_everything_through():
    command = {"action": "ping"}
    assert protocol.check_token(command, "") is None


def test_token_is_removed_from_the_command():
    command = {"action": "ping", "_token": "secret"}
    assert protocol.check_token(command, "secret") is None
    assert "_token" not in command, "the token must never reach dispatch or logs"


@pytest.mark.parametrize("supplied", [None, "", "wrong", 123])
def test_wrong_or_missing_token_is_refused(supplied):
    command = {"action": "execute_blender_python", "code": "pass"}
    if supplied is not None:
        command["_token"] = supplied
    denied = protocol.check_token(command, "secret")
    assert denied["ok"] is False
    assert denied["error_type"] == "unauthorized"
    assert "_token" not in command
