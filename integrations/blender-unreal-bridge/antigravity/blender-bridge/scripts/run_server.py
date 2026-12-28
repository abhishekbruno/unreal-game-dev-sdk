"""Launcher for the bundled Blender Asset MCP server (stdio).

Antigravity starts this file using the ``mcp_config.json`` command. In a staged
plugin the server package sits next to this plugin at ``<plugin>/server/``; in
the source checkout the shared server lives at ``<repo>/server/``.

The launcher adds no tools and changes no protocol. It only makes missing
requirements fail with a readable message on stderr instead of a bare
ModuleNotFoundError traceback in the MCP client log.

    python scripts/run_server.py --check     # print environment diagnostics
    python scripts/run_server.py             # run the MCP server (stdio)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MIN_PYTHON = (3, 10)


def _plugin_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _server_dir(plugin_root: Path) -> Path | None:
    candidates = (plugin_root / "server", plugin_root.parents[1] / "server")
    for candidate in candidates:
        if (candidate / "blender_asset_mcp" / "__main__.py").is_file():
            return candidate
    return None


def _mcp_version() -> str | None:
    try:
        from importlib.metadata import PackageNotFoundError, version
    except ImportError:  # pragma: no cover - Python 3.7 fallback
        return None
    try:
        return version("mcp")
    except PackageNotFoundError:
        return None


def check() -> dict:
    """Return a JSON-serialisable diagnostic snapshot without starting a server."""
    server_dir = _server_dir(_plugin_root())
    python_ok = sys.version_info[:2] >= MIN_PYTHON
    mcp_version = _mcp_version()
    problems: list[str] = []
    if not python_ok:
        problems.append(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required; "
            f"this is {sys.version.split()[0]}.")
    if server_dir is None:
        problems.append(
            "Bundled server package not found. Run scripts/stage_antigravity_plugin.py "
            "to build the plugin, or run from the repository checkout.")
    if mcp_version is None:
        problems.append(
            "The Python package 'mcp' (>=2.2) is not installed for this "
            "interpreter. Install it with: python -m pip install -e .")
    return {
        "ok": not problems,
        "python": sys.version.split()[0],
        "python_executable": sys.executable,
        "mcp_version": mcp_version,
        "plugin_root": str(_plugin_root()),
        "server_dir": str(server_dir) if server_dir else None,
        "problems": problems,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="Print launcher diagnostics as JSON and exit")
    args = parser.parse_args(argv)

    info = check()
    if args.check:
        print(json.dumps(info, indent=2))
        return 0 if info["ok"] else 1
    if not info["ok"]:
        print("[blender-bridge] cannot start the Blender Asset MCP server:",
              file=sys.stderr)
        for problem in info["problems"]:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    server_dir = Path(info["server_dir"])
    if str(server_dir) not in sys.path:
        sys.path.insert(0, str(server_dir))
    from blender_asset_mcp.__main__ import main as server_main

    server_main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
