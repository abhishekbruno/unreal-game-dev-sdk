"""Blender Asset MCP server package.

Layer separation matters here: nothing in this package imports bpy. It talks to
Blender only over the localhost bridge defined in client.py.
"""

__version__ = "1.0.0"
