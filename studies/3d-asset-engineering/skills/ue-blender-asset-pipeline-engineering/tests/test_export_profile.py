"""Tests for export profile validation. Runs without Blender."""

import json
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(SKILL_DIR, "templates", "export-profile.md")

VALID_FORMATS = {"fbx", "glb", "usd"}
VALID_AXIS_UP = {"Y", "Z"}
VALID_AXIS_FORWARD = {"-Z", "Z"}


def load_example_profile():
    return {
        "format": "fbx",
        "apply_unit_scale": True,
        "apply_scale_options": "FBX_SCALE_ALL",
        "bake_space_transform": True,
        "object_types": ["MESH", "ARMATURE", "EMPTY"],
        "use_mesh_modifiers": True,
        "mesh_smooth_type": "FACE",
        "use_armature_deform_only": True,
        "bake_anim": False,
        "embed_textures": True,
        "path_mode": "COPY",
        "axis_forward": "-Z",
        "axis_up": "Y",
        "texture_max_res": 2048,
    }


def validate_profile(profile):
    errors = []
    if "format" not in profile:
        errors.append("Missing required field: format")
    elif profile["format"] not in VALID_FORMATS:
        errors.append(f"Invalid format: {profile['format']}")
    if "axis_up" in profile and profile["axis_up"] not in VALID_AXIS_UP:
        errors.append(f"Invalid axis_up: {profile['axis_up']}")
    if "axis_forward" in profile and profile["axis_forward"] not in VALID_AXIS_FORWARD:
        errors.append(f"Invalid axis_forward: {profile['axis_forward']}")
    return errors


def test_valid_profile_passes():
    profile = load_example_profile()
    errors = validate_profile(profile)
    assert errors == [], f"Valid profile should pass, got: {errors}"


def test_invalid_format():
    profile = load_example_profile()
    profile["format"] = "obj"
    errors = validate_profile(profile)
    assert any("format" in e for e in errors), f"Should flag invalid format, got: {errors}"


def test_missing_format():
    profile = load_example_profile()
    del profile["format"]
    errors = validate_profile(profile)
    assert any("format" in e for e in errors), f"Should flag missing format, got: {errors}"


def test_invalid_axis_up():
    profile = load_example_profile()
    profile["axis_up"] = "X"
    errors = validate_profile(profile)
    assert any("axis_up" in e for e in errors), f"Should flag invalid axis_up, got: {errors}"


def test_invalid_axis_forward():
    profile = load_example_profile()
    profile["axis_forward"] = "X"
    errors = validate_profile(profile)
    assert any("axis_forward" in e for e in errors), f"Should flag invalid axis_forward, got: {errors}"


def test_glb_profile():
    profile = load_example_profile()
    profile["format"] = "glb"
    profile["axis_up"] = "Y"
    profile["axis_forward"] = "-Z"
    errors = validate_profile(profile)
    assert errors == [], f"Valid glb profile should pass, got: {errors}"


def test_usd_profile():
    profile = load_example_profile()
    profile["format"] = "usd"
    profile["axis_up"] = "Y"
    profile["axis_forward"] = "-Z"
    errors = validate_profile(profile)
    assert errors == [], f"Valid usd profile should pass, got: {errors}"


def test_template_file_exists():
    assert os.path.isfile(TEMPLATE_PATH), f"Template not found: {TEMPLATE_PATH}"
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    assert "format" in content
    assert "axis_up" in content
    assert "axis_forward" in content


def main():
    tests = [
        test_valid_profile_passes,
        test_invalid_format,
        test_missing_format,
        test_invalid_axis_up,
        test_invalid_axis_forward,
        test_glb_profile,
        test_usd_profile,
        test_template_file_exists,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
            print(f"PASS: {test.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL: {test.__name__}: {exc}")
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
