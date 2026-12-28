"""Tests for the TCP protocol client.

These run a fake bridge on a loopback socket, so they exercise the real framing
and error handling without needing Blender.
"""

import json
import socket
import threading

import pytest

from blender_asset_mcp import client


class FakeBridge:
    """A one-shot localhost server that speaks the bridge's line protocol."""

    def __init__(self, responder):
        self.responder = responder
        self.requests = []
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self._socket.listen(4)
        self._socket.settimeout(5.0)
        self.port = self._socket.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._running = True
        self._thread.start()

    def _serve(self):
        while self._running:
            try:
                connection, _ = self._socket.accept()
            except (socket.timeout, OSError):
                continue
            try:
                data = bytearray()
                while b"\n" not in data:
                    chunk = connection.recv(65536)
                    if not chunk:
                        break
                    data.extend(chunk)
                if not data:
                    continue
                request = json.loads(data.decode("utf-8").strip())
                self.requests.append(request)
                reply = self.responder(request)
                if reply is not None:
                    connection.sendall(reply)
            except Exception:
                pass
            finally:
                try:
                    connection.close()
                except Exception:
                    pass

    def close(self):
        self._running = False
        try:
            self._socket.close()
        except OSError:
            pass


@pytest.fixture
def bridge(monkeypatch):
    created = []

    def factory(responder):
        server = FakeBridge(responder)
        created.append(server)
        monkeypatch.setattr(client, "BLENDER_PORT", server.port)
        return server

    yield factory
    for server in created:
        server.close()


def json_line(payload):
    return json.dumps(payload).encode("utf-8") + b"\n"


def test_send_round_trip(bridge):
    server = bridge(lambda req: json_line({"ok": True, "echo": req["action"]}))

    result = client.send("ping")

    assert result["ok"] is True
    assert result["echo"] == "ping"
    assert server.requests[0]["action"] == "ping"


def test_none_parameters_are_dropped(bridge):
    server = bridge(lambda req: json_line({"ok": True}))

    client.send("create_primitive", primitive="cube", name=None, location=[1, 2, 3])

    request = server.requests[0]
    assert "name" not in request, "None values must not cross the wire"
    assert request["primitive"] == "cube"
    assert request["location"] == [1, 2, 3]


def test_timeout_is_forwarded_to_blender(bridge):
    server = bridge(lambda req: json_line({"ok": True}))

    client.send("render_preview", timeout=123.0)

    assert server.requests[0]["_timeout"] == 123.0


def test_error_response_is_returned_not_raised(bridge):
    bridge(lambda req: json_line({"ok": False, "error": "no such object",
                                  "error_type": "object_not_found"}))

    result = client.send("get_object", name="Nope")

    assert result["ok"] is False
    assert result["error_type"] == "object_not_found"
    assert result["action"] == "get_object"


def test_connection_refused_gives_actionable_hint(monkeypatch):
    # Port 1 on loopback has nothing listening.
    monkeypatch.setattr(client, "BLENDER_PORT", 1)

    result = client.send("ping")

    assert result["ok"] is False
    assert result["error_type"] == "bridge_unreachable"
    assert "AI Bridge" in result["error"]


def test_malformed_reply_is_reported(bridge):
    bridge(lambda req: b"this is not json\n")

    result = client.send("ping")

    assert result["ok"] is False
    assert result["error_type"] == "protocol_error"


def test_closed_connection_without_reply(bridge):
    bridge(lambda req: None)

    result = client.send("ping")

    assert result["ok"] is False
    assert result["error_type"] == "empty_response"


def test_response_split_across_packets(bridge):
    """The client must keep reading until it sees the newline terminator."""
    payload = {"ok": True, "objects": [{"name": f"Object_{i}"} for i in range(500)]}
    encoded = json_line(payload)

    def responder(request):
        return encoded  # sendall may fragment; the client must reassemble

    bridge(responder)
    result = client.send("list_objects")

    assert result["ok"] is True
    assert len(result["objects"]) == 500


def test_reply_missing_ok_defaults_to_failure(bridge):
    bridge(lambda req: json_line({"message": "hi"}))

    result = client.send("ping")

    assert result["ok"] is False


def test_non_object_reply_is_rejected(bridge):
    bridge(lambda req: json_line([1, 2, 3]))

    result = client.send("ping")

    assert result["ok"] is False
    assert result["error_type"] == "protocol_error"


def test_token_is_sent_when_configured(bridge, monkeypatch):
    server = bridge(lambda req: json_line({"ok": True}))
    monkeypatch.setattr(client, "BLENDER_TOKEN", "secret")

    client.send("ping")

    assert server.requests[0]["_token"] == "secret"


def test_no_token_field_without_configuration(bridge, monkeypatch):
    server = bridge(lambda req: json_line({"ok": True}))
    monkeypatch.setattr(client, "BLENDER_TOKEN", "")

    client.send("ping")

    assert "_token" not in server.requests[0]
