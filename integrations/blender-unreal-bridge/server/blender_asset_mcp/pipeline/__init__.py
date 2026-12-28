"""Blender -> Unreal asset pipeline layer.

This package sits on top of the existing Blender Asset MCP tools and adds the
pieces needed for a production asset hand-off:

* configuration and directory conventions (:mod:`config`, :mod:`directories`)
* quality profiles and naming rules (:mod:`profiles`, :mod:`naming`)
* manifest handling (:mod:`manifest`)
* Blender-side validation and file header checks (:mod:`validators`)
* export orchestration (:mod:`export_pipeline`)
* Unreal import planning, request generation and a generated Unreal Python
  script (:mod:`unreal_import`) plus a client for the existing Unreal MCP
  gateway (:mod:`unreal_gateway`)
* owned-issue classification and a bounded feedback loop (:mod:`feedback`)
* the orchestrator (:mod:`pipeline`)

The package uses the Python standard library only. It never imports ``bpy`` or
``unreal``; Blender is reached through the existing MCP tool functions and
Unreal is reached through the existing Unreal MCP or an explicitly generated
script.
"""

from __future__ import annotations

__all__ = [
    "blender_gateway",
    "config",
    "directories",
    "export_pipeline",
    "feedback",
    "logging_utils",
    "manifest",
    "naming",
    "pipeline",
    "profiles",
    "rules",
    "unreal_gateway",
    "unreal_import",
    "validators",
]
