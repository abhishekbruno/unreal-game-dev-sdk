"""Shared types and helpers for the MCP tool modules."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from ..app import mcp
from ..client import (
    TIMEOUT_DEFAULT,
    TIMEOUT_EXPORT,
    TIMEOUT_FILE,
    TIMEOUT_HEAVY,
    TIMEOUT_PYTHON,
    TIMEOUT_QUICK,
    TIMEOUT_RENDER,
    send,
)

__all__ = [
    "mcp", "send", "Vec3", "Vec3Required", "Color", "Names", "error",
    "TIMEOUT_DEFAULT", "TIMEOUT_QUICK", "TIMEOUT_HEAVY", "TIMEOUT_RENDER",
    "TIMEOUT_EXPORT", "TIMEOUT_FILE", "TIMEOUT_PYTHON",
]

Vec3 = Annotated[
    list[float] | None,
    Field(default=None, description="[x, y, z] in Blender units",
          min_length=3, max_length=3),
]

Vec3Required = Annotated[
    list[float],
    Field(description="[x, y, z] in Blender units", min_length=3, max_length=3),
]

Rotation = Annotated[
    list[float] | None,
    Field(default=None,
          description="[x, y, z] euler rotation in DEGREES",
          min_length=3, max_length=3),
]

Color = Annotated[
    list[float] | None,
    Field(default=None,
          description="[r, g, b] or [r, g, b, a], each 0..1 (linear)",
          min_length=3, max_length=4),
]

Names = Annotated[
    list[str] | None,
    Field(default=None,
          description="Object names. Omit to use the current selection."),
]


def error(message: str, error_type: str = "invalid_parameter", **extra) -> dict:
    """Build a failure result in the same shape Blender returns."""
    return {"ok": False, "error": message, "error_type": error_type, **extra}
