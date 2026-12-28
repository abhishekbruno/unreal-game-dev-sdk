"""Tests for the MCP tool layer.

Tool functions are called directly with the bridge client stubbed out, so these
verify the request each tool builds and the validation it does before sending.
"""

import asyncio

import pytest

from blender_asset_mcp.app import mcp
from blender_asset_mcp.tools import (
    advanced,
    camera,
    export,
    files,
    lighting,
    materials,
    modifiers,
    objects,
    render,
    textures,
    validation,
)
from blender_asset_mcp.tools import _common


@pytest.fixture
def sent(monkeypatch):
    """Capture what each tool would send, and reply with a canned success."""
    calls = []

    def fake_send(action, timeout=30.0, **params):
        calls.append({"action": action, "timeout": timeout, **params})
        return {"ok": True, "action": action}

    for module in (objects, camera, export, files, lighting, materials,
                   modifiers, render, textures, validation, advanced):
        monkeypatch.setattr(module, "send", fake_send)
    return calls


# --------------------------------------------------------------------------
# Tool registration
# --------------------------------------------------------------------------

def test_every_tool_has_a_useful_description():
    tools = asyncio.run(mcp.list_tools())
    assert len(tools) > 100, "the toolkit should expose the full surface"

    thin = [t.name for t in tools
            if not t.description or len(t.description.strip()) < 30]
    assert not thin, f"tools need descriptions that say when to call them: {thin}"


def test_tool_names_are_unique():
    tools = asyncio.run(mcp.list_tools())
    names = [t.name for t in tools]
    assert len(names) == len(set(names))


def test_schemas_are_typed_not_freeform():
    """Guards against a tool that takes one opaque blob instead of parameters."""
    tools = asyncio.run(mcp.list_tools())
    by_name = {t.name: t for t in tools}

    schema = by_name["create_primitive"].input_schema
    assert schema["properties"]["primitive"]["enum"]
    assert "cube" in schema["properties"]["primitive"]["enum"]
    assert schema["required"] == ["primitive"]

    rotation = by_name["rotate_object"].input_schema["properties"]["rotation"]
    assert "DEGREES" in rotation["description"]


def test_render_preview_description_demands_looking_at_the_image():
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    description = tools["render_preview"].description
    assert "image_path" in description
    assert "LOOK AT IT" in description.upper()


# --------------------------------------------------------------------------
# Request building
# --------------------------------------------------------------------------

def test_create_primitive_forwards_only_given_options(sent):
    objects.create_primitive(primitive="cylinder", name="Barrel",
                             location=[1, 2, 3], vertices=16)

    call = sent[0]
    assert call["action"] == "create_primitive"
    assert call["primitive"] == "cylinder"
    assert call["vertices"] == 16
    assert call["location"] == [1, 2, 3]
    # Untouched options must not be invented.
    assert call.get("radius") is None


def test_create_cube_keeps_the_legacy_shape(sent):
    objects.create_cube(name="AI_Cube", x=1, y=2, z=3)

    call = sent[0]
    assert call["action"] == "create_cube"
    assert call["location"] == [1, 2, 3]


def test_create_material_packs_properties(sent):
    materials.create_material(name="Rust", base_color=[0.4, 0.2, 0.1],
                              roughness=0.8, metallic=1.0)

    properties = sent[0]["properties"]
    assert properties == {"base_color": [0.4, 0.2, 0.1], "roughness": 0.8,
                          "metallic": 1.0}


def test_set_material_properties_rejects_an_empty_change(sent):
    result = materials.set_material_properties(name="Rust")

    assert result["ok"] is False
    assert result["error_type"] == "invalid_parameter"
    assert not sent, "nothing should reach Blender"


def test_add_bevel_builds_the_right_settings(sent):
    modifiers.add_bevel(name="Crate", width=0.01, segments=3, angle_limit=45)

    call = sent[0]
    assert call["action"] == "add_modifier"
    assert call["type"] == "BEVEL"
    assert call["settings"]["angle_limit"] == 45
    assert call["settings"]["segments"] == 3


def test_add_array_selects_the_offset_mode(sent):
    modifiers.add_array(name="Fence", count=5, constant_offset=[2.0, 0, 0])

    settings = sent[0]["settings"]
    assert settings["use_constant_offset"] is True
    assert settings["constant_offset_displace"] == [2.0, 0, 0]
    assert settings["count"] == 5


def test_add_boolean_hides_the_cutter(sent):
    modifiers.add_boolean(name="Wall", cutter="WindowCut")

    assert sent[0]["settings"]["object"] == "WindowCut"
    assert sent[1]["action"] == "hide_object"
    assert sent[1]["name"] == "WindowCut"


def test_add_boolean_can_leave_the_cutter_visible(sent):
    modifiers.add_boolean(name="Wall", cutter="WindowCut", hide_cutter=False)

    assert len(sent) == 1


def test_validate_game_asset_only_sends_active_constraints(sent):
    validation.validate_game_asset(objects=["Crate"], max_triangles=5000,
                                   require_uvs=True)

    constraints = sent[0]["constraints"]
    assert constraints == {"max_triangles": 5000, "require_uvs": True}


def test_create_lod_defaults_to_three_levels(sent):
    validation.create_lod(name="Crate")

    assert sent[0]["ratios"] == [1.0, 0.5, 0.25]


def test_texture_node_requires_an_image_source(sent):
    result = textures.create_image_texture_node(material="Rust")

    assert result["ok"] is False
    assert result["error_type"] == "invalid_parameter"
    assert not sent


def test_look_at_requires_a_target(sent):
    result = camera.look_at(name="Camera")

    assert result["ok"] is False
    assert not sent


def test_look_at_accepts_an_object_target(sent):
    camera.look_at(name="Camera", target_object="Crate")

    assert sent[0]["target_object"] == "Crate"


def test_set_light_properties_rejects_an_empty_change(sent):
    result = lighting.set_light_properties(name="Key")

    assert result["ok"] is False
    assert not sent


# --------------------------------------------------------------------------
# Path validation happens before anything crosses the bridge
# --------------------------------------------------------------------------

@pytest.mark.parametrize("filename", ["../escape", "/abs/path", "C:/evil"])
def test_exports_reject_paths_outside_the_workspace(sent, filename):
    for tool in (export.export_glb, export.export_gltf, export.export_fbx,
                 export.export_obj):
        result = tool(filename=filename)
        assert result["ok"] is False, f"{tool.__name__} accepted {filename}"
        assert result["error_type"] == "invalid_parameter"
    assert not sent


def test_save_blend_as_rejects_a_traversal_path(sent):
    result = files.save_blend_as(filename="../../outside")

    assert result["ok"] is False
    assert not sent


def test_export_glb_forwards_export_options(sent):
    export.export_glb(filename="crate", objects=["Crate"], draco=True,
                      export_tangents=True)

    call = sent[0]
    assert call["action"] == "export_glb"
    assert call["filename"] == "crate"
    assert call["draco"] is True
    assert call["export_tangents"] is True


# --------------------------------------------------------------------------
# Timeouts
# --------------------------------------------------------------------------

def test_rendering_gets_a_long_timeout(sent):
    render.render_preview(objects=["Crate"])
    assert sent[0]["timeout"] >= _common.TIMEOUT_RENDER


def test_python_execution_gets_a_long_timeout(sent):
    advanced.execute_blender_python(code="pass")
    assert sent[0]["timeout"] >= _common.TIMEOUT_PYTHON


def test_quick_lookups_are_not_given_render_timeouts(sent):
    objects.deselect_all()
    assert sent[0]["timeout"] <= _common.TIMEOUT_DEFAULT


# --------------------------------------------------------------------------
# read_preview_image path confinement
# --------------------------------------------------------------------------

def test_read_preview_image_refuses_paths_outside_previews(tmp_path, monkeypatch):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))
    outside = tmp_path.parent / "secret.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\n")

    result = render.read_preview_image(str(outside))

    assert isinstance(result, str)
    assert "Refused" in result


def test_read_preview_image_reports_a_missing_file(tmp_path, monkeypatch):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))

    result = render.read_preview_image("no_such_render.png")

    assert isinstance(result, str)
    assert "No such preview" in result


def test_read_preview_image_returns_an_image_for_a_real_preview(tmp_path,
                                                                monkeypatch):
    monkeypatch.setenv("BLENDER_MCP_WORKSPACE", str(tmp_path))
    previews = tmp_path / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    (previews / "shot.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)

    result = render.read_preview_image("shot.png")

    assert not isinstance(result, str), result
    assert result.path.name == "shot.png"
