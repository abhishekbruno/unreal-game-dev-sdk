#!/usr/bin/env python3
"""Stage the Antigravity ``blender-bridge`` plugin as a self-contained folder.

The plugin source lives in ``antigravity/blender-bridge/``. This script copies
it next to a bundled copy of the existing Blender Asset MCP server
(``server/blender_asset_mcp`` + ``server/server.py``) into a staging directory
and validates the result with the real Antigravity CLI
(``agy plugin validate <dir> --strict``).

Nothing is installed unless ``--install`` is passed, and ``--install`` only runs
after validation succeeds. The source tree is never modified.

Usage::

    python scripts/stage_antigravity_plugin.py
    python scripts/stage_antigravity_plugin.py --output build/antigravity/blender-bridge
    python scripts/stage_antigravity_plugin.py --no-validate
    python scripts/stage_antigravity_plugin.py --install
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_SOURCE = REPO_ROOT / "antigravity" / "blender-bridge"
SERVER_SOURCE = REPO_ROOT / "server"
DEFAULT_OUTPUT = REPO_ROOT / "build" / "antigravity" / "blender-bridge"

_IGNORE = shutil.ignore_patterns(
    "__pycache__", "*.pyc", "*.pyo", ".pytest_cache", ".DS_Store", "Thumbs.db")

_STAGE_MARKER = Path("server") / "blender_asset_mcp" / "__main__.py"


def find_agy(explicit: str | None = None) -> str | None:
    """Locate the Antigravity CLI: ``--agy``, ``$AGY_BIN``, PATH, default install."""
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    env_bin = os.environ.get("AGY_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    on_path = shutil.which("agy")
    if on_path:
        candidates.append(on_path)
    home = Path.home()
    candidates.extend([
        str(home / "AppData" / "Local" / "agy" / "bin" / "agy.exe"),
        str(home / ".local" / "bin" / "agy"),
        str(home / ".gemini" / "bin" / "agy.exe"),
    ])
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            return str(path)
    return None


def _is_previous_stage(path: Path) -> bool:
    return (path / _STAGE_MARKER).is_file()


def build_plugin(output: Path, *, force: bool = False) -> dict:
    """Copy plugin source + bundled server into *output*. Returns build info."""
    if not (PLUGIN_SOURCE / "plugin.json").is_file():
        raise FileNotFoundError(f"Plugin source not found: {PLUGIN_SOURCE}")
    for required in ("server.py", "blender_asset_mcp/__main__.py"):
        if not (SERVER_SOURCE / required).is_file():
            raise FileNotFoundError(f"Server source missing: {SERVER_SOURCE / required}")

    output = output.resolve()
    if output.exists():
        if not output.is_dir():
            raise FileExistsError(f"Output path exists and is not a directory: {output}")
        if any(output.iterdir()) and not _is_previous_stage(output) and not force:
            raise FileExistsError(
                f"Output directory is non-empty and does not look like a previous "
                f"staging output: {output}. Pass --force to replace it.")
        protected = (
            output in PLUGIN_SOURCE.parents
            or output in SERVER_SOURCE.parents
            or output in (PLUGIN_SOURCE, SERVER_SOURCE)
        )
        if protected:
            raise ValueError(f"Refusing to replace a source directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.parent / f".{output.name}.staging-{os.getpid()}"
    if temp.exists():
        shutil.rmtree(temp)
    try:
        shutil.copytree(PLUGIN_SOURCE, temp, ignore=_IGNORE)
        shutil.copytree(SERVER_SOURCE / "blender_asset_mcp",
                        temp / "server" / "blender_asset_mcp", ignore=_IGNORE)
        shutil.copy2(SERVER_SOURCE / "server.py", temp / "server" / "server.py")
        if not _is_previous_stage(temp):
            raise RuntimeError("Staged bundle is missing the bundled MCP server")
        if output.exists():
            shutil.rmtree(output)
        temp.rename(output)
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise

    files = sorted(
        str(path.relative_to(output)).replace("\\", "/")
        for path in output.rglob("*") if path.is_file())
    return {"output": str(output), "file_count": len(files), "files": files}


def check_launcher(output: Path) -> dict:
    """Run the staged launcher's ``--check`` with the current interpreter."""
    launcher = output / "scripts" / "run_server.py"
    completed = subprocess.run(
        [sys.executable, str(launcher), "--check"],
        capture_output=True, text=True, timeout=60,
        cwd=str(output))
    payload: dict = {"ok": completed.returncode == 0, "returncode": completed.returncode}
    try:
        payload["result"] = json.loads(completed.stdout)
    except ValueError:
        payload["stdout"] = completed.stdout.strip()
    if completed.stderr.strip():
        payload["stderr"] = completed.stderr.strip()
    return payload


def validate_plugin(output: Path, agy: str, timeout_s: float = 120.0) -> dict:
    """Run ``agy plugin validate <output> --strict --json`` and parse the report."""
    completed = subprocess.run(
        [agy, "plugin", "validate", str(output), "--strict", "--json"],
        capture_output=True, text=True, timeout=timeout_s, cwd=str(output))
    report = None
    try:
        report = json.loads(completed.stdout)
    except ValueError:
        pass
    findings = (report or {}).get("findings") or []
    errors = [f for f in findings if f.get("severity") == "error"]
    warnings = [f for f in findings if f.get("severity") == "warning"]
    return {
        "ok": completed.returncode == 0,
        "returncode": completed.returncode,
        "agy": agy,
        "errors": errors,
        "warnings": warnings,
        "findings": findings,
        "report": report,
        "stdout": completed.stdout.strip() if report is None else None,
        "stderr": completed.stderr.strip() or None,
    }


def install_plugin(output: Path, agy: str, timeout_s: float = 120.0) -> dict:
    completed = subprocess.run(
        [agy, "plugin", "install", str(output)],
        capture_output=True, text=True, timeout=timeout_s, cwd=str(output))
    return {
        "ok": completed.returncode == 0,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip() or None,
        "stderr": completed.stderr.strip() or None,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="Staging directory (default: build/antigravity/blender-bridge)")
    parser.add_argument("--force", action="store_true",
                        help="Replace an existing non-empty output directory that is "
                             "not a previous staging output")
    parser.add_argument("--agy", default=None, help="Path to the agy CLI")
    parser.add_argument("--no-validate", action="store_true",
                        help="Skip `agy plugin validate --strict`")
    parser.add_argument("--require-agy", action="store_true",
                        help="Fail when the agy CLI cannot be found")
    parser.add_argument("--skip-launcher-check", action="store_true",
                        help="Do not run the staged launcher --check")
    parser.add_argument("--install", action="store_true",
                        help="Run `agy plugin install <staged dir>` after validation passes")
    parser.add_argument("--quiet", action="store_true", help="Print only the JSON summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        build = build_plugin(args.output, force=args.force)
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(f"staging failed: {exc}", file=sys.stderr)
        return 2

    output = Path(build["output"])
    summary: dict = {"build": {k: build[k] for k in ("output", "file_count")}}
    exit_code = 0

    if not args.skip_launcher_check:
        launcher_check = check_launcher(output)
        summary["launcher_check"] = launcher_check
        if not launcher_check["ok"]:
            exit_code = 2

    agy = find_agy(args.agy)
    validation = None
    if args.no_validate:
        summary["validation"] = {"skipped": True}
    elif agy is None:
        summary["validation"] = {"skipped": True, "reason": "agy CLI not found"}
        if args.require_agy:
            print("agy CLI not found and --require-agy was given", file=sys.stderr)
            exit_code = exit_code or 2
    else:
        validation = validate_plugin(output, agy)
        summary["validation"] = {k: validation[k] for k in (
            "ok", "returncode", "agy", "errors", "warnings", "findings")}
        if validation["stdout"] is not None:
            summary["validation"]["stdout"] = validation["stdout"]
        if validation["stderr"]:
            summary["validation"]["stderr"] = validation["stderr"]
        if not validation["ok"]:
            exit_code = 1

    if args.install:
        if validation is None or not validation["ok"] or exit_code != 0:
            summary["install"] = {"ok": False, "skipped": True,
                                  "reason": "validation did not pass or was skipped"}
            exit_code = exit_code or 1
        else:
            inst = install_plugin(output, agy or find_agy(args.agy) or "agy")
            summary["install"] = inst
            if not inst["ok"]:
                exit_code = exit_code or 1

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
