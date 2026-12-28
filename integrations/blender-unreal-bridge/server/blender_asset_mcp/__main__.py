"""Console entry point: `blender-asset-mcp` or `python -m blender_asset_mcp`."""

import sys

from . import paths
from .app import mcp
from . import tools  # noqa: F401  (registers every tool)


def main() -> None:
    try:
        paths.ensure_tree()
    except OSError as exc:
        # A missing workspace is not fatal: Blender creates its own copy, and
        # every path the agent sees comes back from Blender anyway.
        print(f"[blender-asset-mcp] could not prepare workspace: {exc}",
              file=sys.stderr)
    mcp.run()


if __name__ == "__main__":
    main()
