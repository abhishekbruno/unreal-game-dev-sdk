"""Shared constants for the AI Bridge extension.

This module must not import bpy at module level beyond what is needed, and it
must never be the place where network or bpy state lives.
"""

BRIDGE_VERSION = "1.0.0"

# Wire protocol version. Bumped only on breaking changes to the request or
# response envelope. v1 = newline delimited JSON, request {"action": ...},
# response {"ok": bool, ...}.
PROTOCOL_VERSION = 1

HOST = "127.0.0.1"
PORT = 9876

# Guard rails for the socket layer.
MAX_REQUEST_BYTES = 16 * 1024 * 1024
DEFAULT_COMMAND_TIMEOUT = 20.0
MAX_COMMAND_TIMEOUT = 900.0

# How often the main-thread pump drains the command queue.
PUMP_INTERVAL = 0.03

# Root package name, e.g. "bl_ext.user_default.ai_bridge". Used by submodules to
# reach the add-on preferences.
PACKAGE = __package__
