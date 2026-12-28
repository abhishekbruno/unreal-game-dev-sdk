"""Blender Asset MCP server entry point for running from a source checkout.

    <repo>/.venv/bin/python <repo>/server/server.py

Installed with pip/uv, use the `blender-asset-mcp` command instead. Both start
the same server; this module only fixes up sys.path first.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from blender_asset_mcp.__main__ import main  # noqa: E402


if __name__ == "__main__":
    main()
