"""Tests for the server-side workspace path rules."""

from pathlib import Path

import pytest

from blender_asset_mcp import paths


@pytest.mark.parametrize("value", [
    "crate.glb",
    "props/crate.glb",
    "crate_v2",
    "a b c.fbx",
])
def test_valid_output_names_are_accepted(value):
    assert paths.check_output_name(value) == value


@pytest.mark.parametrize("value", [
    "",
    "   ",
    "/etc/passwd",
    "C:/Windows/system32/evil.dll",
    "../outside.glb",
    "props/../../outside.glb",
    "bad|name.glb",
    "what?.glb",
])
def test_unsafe_output_names_are_rejected(value):
    with pytest.raises(paths.WorkspaceError):
        paths.check_output_name(value)


def test_backslash_traversal_is_rejected():
    with pytest.raises(paths.WorkspaceError):
        paths.check_output_name(r"props\..\..\outside.glb")


def test_subdir_rejects_unknown_category():
    with pytest.raises(paths.WorkspaceError):
        paths.subdir("secrets")


def test_subdir_creates_known_category(tmp_path, monkeypatch):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))
    created = paths.subdir("previews")
    assert created.is_dir()
    assert created.parent == tmp_path


def test_workspace_root_honours_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))
    assert paths.workspace_root() == tmp_path.resolve()


def test_workspace_root_defaults_under_home(monkeypatch):
    monkeypatch.delenv("BLENDER_MCP_WORKSPACE", raising=False)
    assert paths.workspace_root() == paths.default_root()
    assert paths.default_root().parent.name == "blender-asset-mcp"


def test_default_root_matches_blender_extension():
    # The two processes only agree without configuration if these match.
    source = (Path(__file__).resolve().parent.parent / "blender_extension"
              / "workspace.py").read_text(encoding="utf-8")
    assert 'Path.home() / "blender-asset-mcp" / "workspace"' in source


def test_describe_reports_every_subdirectory(monkeypatch, tmp_path):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))
    described = paths.describe()
    for key in ("root", "previews", "checkpoints", "exports", "logs"):
        assert key in described
