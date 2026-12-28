"""Antigravity plugin bundle: source files, staging, and real `agy` validation.

The staged plugin is additionally connected through a real MCP stdio client to
prove the bundled launcher starts the existing Blender Asset MCP server. No
Blender session is involved, so every Blender-dependent tool remains untested.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "antigravity" / "blender-bridge"
SKILL_DIR = PLUGIN / "skills" / "blender-asset-specialist"
SCRIPT = REPO / "scripts" / "stage_antigravity_plugin.py"


def _load_stage_module():
    spec = importlib.util.spec_from_file_location("stage_antigravity_plugin", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stage = _load_stage_module()


# ===========================================================================
# Source bundle
# ===========================================================================

def test_plugin_manifest_is_native_antigravity():
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://antigravity.google/schemas/v1/plugin.json"
    assert manifest["name"] == "blender-bridge"
    assert manifest["displayName"] == "Blender Asset Bridge"
    assert not manifest["displayName"].lower().startswith(("antigravity", "gemini", "claude", "cursor"))
    assert manifest["version"] == "0.1.0"
    assert manifest["license"] == "MIT"
    assert 1 <= len(manifest["suggestedPrompts"]) <= 3
    assert all(isinstance(p, str) and p.strip() for p in manifest["suggestedPrompts"])
    assert (PLUGIN / manifest["logo"]).is_file()
    assert manifest["logo"] == "assets/logo.svg"
    # Only keys the Antigravity loader accepts.
    allowed = {
        "$schema", "name", "displayName", "description", "version", "disabled",
        "logo", "suggestedPrompts", "skills", "author", "homepage", "repository",
        "license", "keywords", "extensions",
    }
    assert set(manifest) <= allowed


def test_mcp_config_reuses_existing_blender_server_key_and_launcher():
    data = json.loads((PLUGIN / "mcp_config.json").read_text(encoding="utf-8"))
    assert list(data["mcpServers"]) == ["blender"]
    server = data["mcpServers"]["blender"]
    assert server["command"] == "python"
    assert server["args"] == ["${PLUGIN_ROOT}/scripts/run_server.py"]
    assert server["timeoutSeconds"] == 240
    # No duplicate server, no URL, no variables that would disable the plugin
    # until the user fills them in.
    assert "serverUrl" not in server and "url" not in server
    assert "variables" not in server
    assert (PLUGIN / "scripts" / "run_server.py").is_file()


def test_skill_frontmatter_matches_directory_and_covers_the_tool_surface():
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    assert match, "SKILL.md needs YAML frontmatter"
    front = match.group(1)
    assert re.search(r"^name:\s*blender-asset-specialist\s*$", front, re.M)
    desc = re.search(r"^description:\s*(.+)$", front, re.M)
    assert desc and len(desc.group(1)) > 120
    assert "Blender Asset MCP" in desc.group(1) and "Unreal MCP" in desc.group(1)
    for tool in ("pipeline_status", "pipeline_validate_asset", "pipeline_export_asset",
                 "pipeline_plan_unreal_import", "pipeline_request_unreal_import",
                 "pipeline_record_import_result", "pipeline_run_feedback_loop",
                 "pipeline_get_manifest", "pipeline_list_assets"):
        assert tool in text, tool
    for honesty in ("not_configured", "blocked_by_gateway", "awaiting_verification",
                    "needs_corrections", "retries_exhausted", "render_preview"):
        assert honesty in text, honesty
    # The skill must not tell an agent to bypass the gateway or install Blender.
    assert "Do not route around it" in text
    for ref in ("references/asset-workflow.md", "references/unreal-handoff.md",
                "references/troubleshooting.md"):
        assert (SKILL_DIR / ref).is_file(), ref


def test_rule_has_valid_trigger_and_size_cap():
    text = (PLUGIN / "rules" / "blender-pipeline-safety.md").read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    assert match and re.search(r"^trigger:\s*(always_on|model_decision|glob|manual)\s*$",
                               match.group(1), re.M)
    assert len(text.encode("utf-8")) < 24_000
    assert "Never write a report, manifest, fingerprint" in text


def test_source_bundle_has_no_private_absolute_paths_or_legacy_client_artifacts():
    forbidden = re.compile(r"(?i)(?:[A-Z]:\\\\?(?:Users|work|blender-asset)|/home/|/Users/)")
    for path in PLUGIN.rglob("*"):
        if not path.is_file():
            continue
        assert path.name not in (".mcp.json", "mcp.json", "AGENTS.md"), path
        text = path.read_text(encoding="utf-8")
        # Docs may mention Windows-style instructions generically, but must not
        # embed a private absolute path from a developer machine.
        assert not forbidden.search(text), f"private path in {path.relative_to(PLUGIN)}"


# ===========================================================================
# Staging
# ===========================================================================

def test_stage_builds_self_contained_bundle(tmp_path):
    out = tmp_path / "blender-bridge"
    build = stage.build_plugin(out)
    assert Path(build["output"]) == out.resolve()
    assert build["file_count"] > 30
    for rel in ("plugin.json", "mcp_config.json", "assets/logo.svg",
                "scripts/run_server.py", "scripts/../server/server.py",
                "server/blender_asset_mcp/__main__.py",
                "server/blender_asset_mcp/pipeline/pipeline.py",
                "server/blender_asset_mcp/tools/pipeline.py",
                "skills/blender-asset-specialist/SKILL.md",
                "skills/blender-asset-specialist/references/unreal-handoff.md",
                "rules/blender-pipeline-safety.md"):
        assert (out / rel).is_file(), rel
    assert not list(out.rglob("__pycache__"))
    assert not list(out.rglob("*.pyc"))
    # The bundle is independent of the repository checkout.
    check = stage.check_launcher(out)
    assert check["ok"] is True, check
    assert Path(check["result"]["server_dir"]) == (out / "server").resolve()
    assert check["result"]["mcp_version"]


def test_stage_refuses_to_replace_non_stage_directories(tmp_path):
    out = tmp_path / "not-a-stage"
    out.mkdir()
    (out / "keep.txt").write_text("user data", encoding="utf-8")
    with pytest.raises(FileExistsError, match="--force"):
        stage.build_plugin(out)
    assert (out / "keep.txt").is_file()
    # An explicit --force replaces it (the staging script's documented escape).
    stage.build_plugin(out, force=True)
    assert not (out / "keep.txt").exists()
    assert (out / stage._STAGE_MARKER).is_file()
    # Re-staging into a previous stage output works without --force.
    stage.build_plugin(out)
    # Refuses to use a source directory as output.
    with pytest.raises(ValueError, match="source directory"):
        stage.build_plugin(REPO, force=True)
    with pytest.raises(ValueError, match="source directory"):
        stage.build_plugin(PLUGIN.parent, force=True)


def test_stage_cli_no_validate_and_launcher_check(tmp_path):
    out = tmp_path / "cli-stage"
    import subprocess
    import sys
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(out), "--no-validate"],
        capture_output=True, text=True, timeout=120, cwd=str(REPO))
    assert completed.returncode == 0, completed.stderr
    summary = json.loads(completed.stdout)
    assert summary["validation"] == {"skipped": True}
    assert summary["launcher_check"]["ok"] is True
    assert (out / "server" / "blender_asset_mcp" / "__main__.py").is_file()
    assert "install" not in summary


def test_stage_cli_refuses_install_when_validation_skipped(tmp_path):
    out = tmp_path / "no-install"
    import subprocess
    import sys
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(out), "--no-validate", "--install"],
        capture_output=True, text=True, timeout=120, cwd=str(REPO))
    assert completed.returncode == 1
    summary = json.loads(completed.stdout)
    assert summary["install"]["ok"] is False and summary["install"]["skipped"] is True


# ===========================================================================
# Real Antigravity CLI validation
# ===========================================================================

def test_staged_plugin_passes_real_agy_strict_validation(tmp_path):
    agy = stage.find_agy()
    if not agy:
        pytest.skip("agy CLI is not available on this machine")
    out = tmp_path / "agy-stage"
    stage.build_plugin(out)
    result = stage.validate_plugin(out, agy)
    assert result["returncode"] == 0, result
    report = result["report"]
    assert report["name"] == "blender-bridge"
    assert report["components"]["mcpServers"] == 1
    assert report["components"]["skills"] == 1
    assert report["components"]["rules"] == 1
    assert not [f for f in report["findings"] if f["severity"] in ("error", "warning")]
    assert report["findings"] == []


# ===========================================================================
# Real MCP stdio handshake against the staged launcher (no Blender needed)
# ===========================================================================

def test_staged_launcher_serves_the_existing_mcp_tools_over_stdio(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    out = tmp_path / "mcp-stage"
    stage.build_plugin(out)
    workspace = tmp_path / "workspace"

    async def run():
        params = StdioServerParameters(
            command=os.sys.executable,
            args=[str(out / "scripts" / "run_server.py")],
            cwd=str(out),
            env={**os.environ, "BLENDER_MCP_WORKSPACE": str(workspace)})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                tools = await session.list_tools()
                names = [t.name for t in tools.tools]
                result = await session.call_tool("pipeline_status", {})
                return init, names, result

    init, names, result = asyncio.run(asyncio.wait_for(run(), timeout=90))
    assert init.server_info.name == "Blender Asset MCP"
    assert len(names) == 135 and len(set(names)) == 135
    assert len([n for n in names if n.startswith("pipeline_")]) == 9
    assert result.is_error in (False, None)
    payload = json.loads(result.content[0].text)
    assert payload["ok"] is True
    assert payload["assets"] == 0
    assert payload["config"]["library_root"] == str((workspace / "library").resolve())
    # Offline by default: nothing is probed or written by status.
    assert "blender" not in payload and "unreal" not in payload
    assert not (workspace / "library").exists()
