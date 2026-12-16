import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "unreal" / "Python"))

from character_sdk.motion_schema import (  # noqa: E402
    CHARACTER_MOTION_SCHEMA_VERSION,
    normalize_gltf_y_up_to_unreal_z_up,
    validate_motion_clip_dict,
)
from character_sdk.dna_riglogic_adapter import inspect_dna_binary  # noqa: E402


class CharacterEngineeringTests(unittest.TestCase):
    def test_character_registries_and_skills_present(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(skills), 151)
        self.assertGreaterEqual(len(caps), 236)

        skill_names = {s["name"] for s in skills}
        for req in (
            "ue-metahuman-dna",
            "ue-riglogic",
            "ue-video-motion-reconstruction",
            "ue-markerless-mocap",
            "ue-foot-contact-locking",
            "ue-motion-cleanup",
            "ue-facial-blendshapes",
            "ue-facial-animation",
            "ue-lip-synchronization",
            "ue-human-locomotion",
            "ue-motion-matching",
            "ue-blender-character-pipeline",
            "ue-character-certification",
        ):
            self.assertIn(req, skill_names)
            self.assertTrue((ROOT / "studios" / "character-studio" / "skills" / req / "SKILL.md").is_file())

        self.assertTrue((ROOT / "registry" / "schemas" / "character_motion_v1.schema.json").is_file())

    def test_character_motion_schema_and_axis_conversion(self):
        x, y, z = normalize_gltf_y_up_to_unreal_z_up((1.0, 2.0, 3.0))
        self.assertEqual((x, y, z), (100.0, -300.0, 200.0))

        clip = {
            "schema_version": CHARACTER_MOTION_SCHEMA_VERSION,
            "clip_id": "test",
            "skeleton_id": "UE5_Mannequin",
            "axis_up": "UNREAL_Z_UP",
            "unit_system": "centimeters",
            "frame_rate_fps": 30.0,
            "root_motion_enabled": False,
            "bone_hierarchy": [{"name": "pelvis", "parent": None}],
            "frames": [
                {
                    "frame_index": 0,
                    "timestamp_sec": 0.0,
                    "joint_transforms": {
                        "pelvis": {
                            "translation": [0.0, 0.0, 92.0],
                            "rotation_xyzw": [0.0, 0.0, 0.0, 1.0],
                            "confidence": 0.99,
                            "occluded": False,
                        }
                    },
                    "facial_blendshapes": {"JawOpen": 0.3},
                    "missing_joints": ["hand_l"],
                }
            ],
            "provenance": {
                "generator": "unittest",
                "license": "MIT",
                "synthesized_gap_fill": False,
            },
        }
        rep = validate_motion_clip_dict(clip)
        self.assertTrue(rep["valid"])
        self.assertEqual(rep["missing_joint_events"], 1)

        clip["provenance"]["synthesized_gap_fill"] = True
        bad = validate_motion_clip_dict(clip)
        self.assertFalse(bad["valid"])

    def test_dna_inspector_blocks_legacy_calibration_on_missing_or_corrupt(self):
        missing = inspect_dna_binary(ROOT / "nonexistent_character.dna")
        self.assertFalse(missing["exists"])
        self.assertTrue(missing["legacy_calibration_allowed"] is False if "legacy_calibration_allowed" in missing else missing["legacy_dna_calibration_blocked"])

    def test_character_cli_route_only_returns_installed_skills(self):
        exe = ROOT / "target" / "release" / "uesdk.exe"
        if not exe.is_file():
            self.skipTest("target/release/uesdk.exe not built yet")
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        installed = {s["name"] for s in skills}
        out = subprocess.run(
            [str(exe), "--sdk-root", str(ROOT), "character", "route", "--prompt", "Convert video to character animation and MetaHuman audio lip-sync"],
            capture_output=True,
            text=True,
            check=True,
        )
        route = json.loads(out.stdout)
        self.assertLessEqual(set(route["selected_skills"]), installed)


if __name__ == "__main__":
    unittest.main()
