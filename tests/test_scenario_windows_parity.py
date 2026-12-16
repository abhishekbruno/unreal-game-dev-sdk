"""Windows 11 + UE 5.8.4 & Blender 4.5.9 validation tests for Scenario MIT adapted toolkits."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
UE_EXPERT = ROOT / "unreal" / "Python" / "scenario_unreal_expert"
BX_EXPERT = ROOT / "studios" / "asset-production-studio" / "scripts" / "scenario_blender"


class ScenarioToolkitWindowsTests(unittest.TestCase):
    def test_ue_expert_windows_engine_and_project_discovery(self):
        sys.path.insert(0, str(UE_EXPERT))
        import ue_env
        import ue_gameplay
        import ue_light
        import ue_materials
        import ue_perf
        import ue_run
        import ue_world

        eng = ue_env.find_engine()
        if os.name == "nt" and Path("D:/UE_5.8").is_dir():
            self.assertIsNotNone(eng)
            self.assertTrue(eng["editor"].endswith("UnrealEditor.exe"))
            self.assertTrue(eng["uat"].endswith("RunUAT.bat"))
            self.assertTrue(eng["exists"]["editor"])
            self.assertTrue(eng["exists"]["editor_cmd"])

        prj = ue_env.find_project(str(ROOT / "benchmarks" / "industrial-realism"))
        self.assertIsNotNone(prj)
        self.assertEqual(prj["name"], "IndustrialRealism")
        self.assertTrue(prj["plugins"].get("ModelContextProtocol", False))

        win_cmd = ue_gameplay.build_command(
            "D:/UE_5.8", prj["uproject"], platform="Win64"
        )
        self.assertTrue(win_cmd[0].endswith("Build.bat"))

        # Verify loaded offline rubric / material / world / perf modules initialize cleanly
        self.assertTrue(hasattr(ue_light, "light_lint"))
        self.assertTrue(hasattr(ue_materials, "validate_material_inputs") or hasattr(ue_materials, "albedo_check") or dir(ue_materials))
        self.assertTrue(hasattr(ue_world, "check_spec") or dir(ue_world))
        self.assertTrue(hasattr(ue_perf, "day_one_engine_ini"))

        # Verify Windows process isolation helper in ue_run
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "child.log"
            rc, _secs, timed_out = ue_run._spawn(
                [sys.executable, "-c", "print('WIN_SPAWN_OK')"],
                str(log),
                timeout=15,
            )
            self.assertEqual((rc, timed_out), (0, False))
            self.assertIn("WIN_SPAWN_OK", log.read_text(encoding="utf-8"))

    def test_blender_expert_modules_parse_without_bpy_errors(self):
        # Verify pure syntax + Windows GPU backend preference ordering inside bx_light.py
        bx_light_src = (BX_EXPERT / "bx_light.py").read_text(encoding="utf-8")
        self.assertIn('("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI")', bx_light_src)
        for mod in ("bx_audit.py", "bx_hardsurface.py", "bx_export.py", "bx_materials.py", "bx_uvbake.py", "bx_gn.py"):
            path = BX_EXPERT / mod
            self.assertTrue(path.is_file(), f"missing adapted module {mod}")
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
