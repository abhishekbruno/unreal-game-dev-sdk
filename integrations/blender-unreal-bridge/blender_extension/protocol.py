"""Request screening for the socket layer.

Pure functions with no bpy import, so they are safe to call from the socket
threads and can be unit tested without Blender.
"""

import hmac

# First words of an HTTP request line. A browser tab can POST to
# 127.0.0.1:9876, so HTTP must never be mistaken for a command.
_HTTP_METHODS = (b"GET ", b"POST ", b"PUT ", b"DELETE ", b"HEAD ", b"OPTIONS ",
                 b"PATCH ", b"CONNECT ", b"TRACE ")


def looks_like_http(raw: bytes) -> bool:
    """True if the first line of a request is an HTTP request line."""
    head = raw.lstrip()[:16].upper()
    return any(head.startswith(method) for method in _HTTP_METHODS)


def check_token(command: dict, expected: str):
    """Remove `_token` from the command and verify it.

    Returns None when the command may proceed, or an error response dict. An
    empty `expected` means no token is configured and every command passes.
    """
    supplied = command.pop("_token", None)
    if not expected:
        return None
    if isinstance(supplied, str) and hmac.compare_digest(
            supplied.encode("utf-8"), expected.encode("utf-8")):
        return None
    return {
        "ok": False,
        "error": ("The AI Bridge requires an access token. Set the "
                  "BLENDER_MCP_TOKEN environment variable for the MCP server "
                  "to the token shown in the AI Bridge add-on preferences."),
        "error_type": "unauthorized",
    }
