"""Tests for mesh validation logic. Runs without Blender (pure functions)."""

import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_PATH = os.path.join(SKILL_DIR, "scripts", "validate_mesh.py")

COLLISION_PREFIXES = ("UCX_", "UBX_", "USP_", "UCP_")
RENDER_PREFIXES = ("SM_", "SK_")


def check_naming(name, render_name=None):
    """Pure naming check (mirrors validate_mesh.validate_naming)."""
    errors = []
    if any(name.startswith(p) for p in RENDER_PREFIXES):
        pass
    elif any(name.startswith(p) for p in COLLISION_PREFIXES):
        if render_name is None:
            errors.append("Collision hull requires a render_name for naming check")
        else:
            prefix = next(p for p in COLLISION_PREFIXES if name.startswith(p))
            if not name.startswith(f"{prefix}{render_name}"):
                errors.append("Collider name must match render mesh name with prefix")
    else:
        errors.append(f"Object name must start with {RENDER_PREFIXES} (render) or {COLLISION_PREFIXES} (collision)")
    return errors


def test_render_mesh_naming_valid():
    for prefix in RENDER_PREFIXES:
        errors = check_naming(f"{prefix}Chair_01")
        assert errors == [], f"Valid render name {prefix}Chair_01 failed: {errors}"


def test_collision_naming_valid():
    errors = check_naming("UCX_SM_Chair_01_01", render_name="SM_Chair_01")
    assert errors == [], f"Valid collision name failed: {errors}"


def test_collision_naming_mismatch():
    errors = check_naming("UCX_SM_Table_01", render_name="SM_Chair_01")
    assert any("match" in e for e in errors), f"Should flag mismatch, got: {errors}"


def test_unknown_prefix():
    errors = check_naming("GEO_Chair_01")
    assert any("must start with" in e for e in errors), f"Should flag unknown prefix, got: {errors}"


def test_collision_without_render_name():
    errors = check_naming("UCX_SM_Chair_01_01", render_name=None)
    assert any("render_name" in e for e in errors), f"Should require render_name, got: {errors}"


def test_script_file_exists():
    assert os.path.isfile(SCRIPT_PATH), f"Script not found: {SCRIPT_PATH}"
    with open(SCRIPT_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    assert "validate_mesh" in content
    assert "validate_collision" in content
    assert "COLLISION_PREFIXES" in content


def main():
    tests = [
        test_render_mesh_naming_valid,
        test_collision_naming_valid,
        test_collision_naming_mismatch,
        test_unknown_prefix,
        test_collision_without_render_name,
        test_script_file_exists,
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
