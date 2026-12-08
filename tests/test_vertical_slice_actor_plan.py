from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.review_vertical_slice import LEVEL, build_actor_plan


class VerticalSliceActorPlanTests(unittest.TestCase):
    def test_requires_saved_packages_and_scopes_save_to_fixture_map(self):
        spec = {
            "collectibles": {"blueprint_name": "BP_EnergyCore",
                             "locations": [{"x": 0, "y": 0, "z": 100}]},
            "exit_door": {"blueprint_name": "BP_ExitDoor",
                          "location": {"x": 100, "y": 0, "z": 100}},
        }
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "SdkCertification.uproject"
            with self.assertRaisesRegex(ValueError, "Required saved Blueprint"):
                build_actor_plan(spec, project, root)
            folder = root / "Content/SDKVerticalSlice/Blueprints"
            folder.mkdir(parents=True)
            for name in ("BP_EnergyCore", "BP_ExitDoor"):
                (folder / (name + ".uasset")).touch()
            plan = build_actor_plan(spec, project, root)
            self.assertEqual(plan["level"], LEVEL)
            self.assertEqual(plan["operations"][-1]["arguments"]["asset_paths"], [LEVEL])
            self.assertEqual(len(plan["postconditions"]), len(plan["operations"]))
            self.assertEqual(plan["postconditions"][0][0]["expected"], "SDK_EnergyCore_1")
