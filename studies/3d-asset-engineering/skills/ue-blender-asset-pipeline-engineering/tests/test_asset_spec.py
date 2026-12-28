"""Tests for asset specification validation. Runs without Blender."""

import json
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(SKILL_DIR, "templates", "asset-spec.md")

REQUIRED_FIELDS = [
    "asset_id", "asset_type", "name", "mesh_stats_budget",
    "material_policy", "collision_policy", "export_format",
    "axis_up", "axis_forward", "units", "output_path",
]
VALID_ASSET_TYPES = {"static_mesh", "skeletal_mesh", "prop", "environment_piece"}
VALID_EXPORT_FORMATS = {"fbx", "glb", "usd"}
VALID_AXIS_UP = {"Y", "Z"}
VALID_AXIS_FORWARD = {"-Z", "Z"}
VALID_UNITS = {"meters", "centimeters"}
RENDER_PREFIXES = ("SM_", "SK_")


def load_example_spec():
    example = {
        "asset_id": "prop_chair_01",
        "asset_type": "static_mesh",
        "name": "SM_Chair_01",
        "mesh_stats_budget": {"verts": 50000, "faces": 100000},
        "material_policy": {"shader": "principled_bsdf", "max_slots": 8},
        "collision_policy": "custom",
        "collision_prefix": "UCX_",
        "collision_count": 3,
        "lod_policy": {"count": 4, "screen_sizes": [0.5, 0.25, 0.1, 0.05]},
        "export_format": "fbx",
        "axis_up": "Y",
        "axis_forward": "-Z",
        "units": "meters",
        "unreal_import_settings": {"combine_meshes": False, "auto_collision": False, "generate_lods": False},
        "output_path": "/exports/SM_Chair_01.fbx",
        "tags": ["furniture", "prop", "static"],
    }
    return example


def validate_spec(spec):
    errors = []
    for field in REQUIRED_FIELDS:
        if field not in spec:
            errors.append(f"Missing required field: {field}")
    if "asset_type" in spec and spec["asset_type"] not in VALID_ASSET_TYPES:
        errors.append(f"Invalid asset_type: {spec['asset_type']}")
    if "name" in spec:
        if not any(spec["name"].startswith(p) for p in RENDER_PREFIXES):
            errors.append(f"Name must start with {RENDER_PREFIXES}: {spec['name']}")
    if "export_format" in spec and spec["export_format"] not in VALID_EXPORT_FORMATS:
        errors.append(f"Invalid export_format: {spec['export_format']}")
    if "axis_up" in spec and spec["axis_up"] not in VALID_AXIS_UP:
        errors.append(f"Invalid axis_up: {spec['axis_up']}")
    if "axis_forward" in spec and spec["axis_forward"] not in VALID_AXIS_FORWARD:
        errors.append(f"Invalid axis_forward: {spec['axis_forward']}")
    if "units" in spec and spec["units"] not in VALID_UNITS:
        errors.append(f"Invalid units: {spec['units']}")
    return errors


def test_valid_spec_passes():
    spec = load_example_spec()
    errors = validate_spec(spec)
    assert errors == [], f"Valid spec should pass, got: {errors}"


def test_missing_required_field():
    spec = load_example_spec()
    del spec["asset_id"]
    errors = validate_spec(spec)
    assert any("asset_id" in e for e in errors), f"Should flag missing asset_id, got: {errors}"


def test_invalid_asset_type():
    spec = load_example_spec()
    spec["asset_type"] = "not-a-type"
    errors = validate_spec(spec)
    assert any("asset_type" in e for e in errors), f"Should flag invalid asset_type, got: {errors}"


def test_invalid_export_format():
    spec = load_example_spec()
    spec["export_format"] = "obj"
    errors = validate_spec(spec)
    assert any("export_format" in e for e in errors), f"Should flag invalid export_format, got: {errors}"


def test_invalid_axis_up():
    spec = load_example_spec()
    spec["axis_up"] = "X"
    errors = validate_spec(spec)
    assert any("axis_up" in e for e in errors), f"Should flag invalid axis_up, got: {errors}"


def test_invalid_axis_forward():
    spec = load_example_spec()
    spec["axis_forward"] = "X"
    errors = validate_spec(spec)
    assert any("axis_forward" in e for e in errors), f"Should flag invalid axis_forward, got: {errors}"


def test_invalid_units():
    spec = load_example_spec()
    spec["units"] = "inches"
    errors = validate_spec(spec)
    assert any("units" in e for e in errors), f"Should flag invalid units, got: {errors}"


def test_name_prefix_static_mesh():
    spec = load_example_spec()
    spec["name"] = "Chair_01"
    errors = validate_spec(spec)
    assert any("name" in e.lower() for e in errors), f"Should flag missing SM_/SK_ prefix, got: {errors}"


def test_name_prefix_skeletal_mesh():
    spec = load_example_spec()
    spec["asset_type"] = "skeletal_mesh"
    spec["name"] = "SK_Character_01"
    errors = validate_spec(spec)
    assert errors == [], f"Skeletal mesh with SK_ prefix should pass, got: {errors}"


def test_template_file_exists():
    assert os.path.isfile(TEMPLATE_PATH), f"Template not found: {TEMPLATE_PATH}"
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    assert "asset_id" in content
    assert "export_format" in content
    assert "axis_up" in content


def main():
    tests = [
        test_valid_spec_passes,
        test_missing_required_field,
        test_invalid_asset_type,
        test_invalid_export_format,
        test_invalid_axis_up,
        test_invalid_axis_forward,
        test_invalid_units,
        test_name_prefix_static_mesh,
        test_name_prefix_skeletal_mesh,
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
