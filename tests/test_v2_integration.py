import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SdkV2IntegrationTests(unittest.TestCase):
    def test_v2_registries_and_studios_present(self):
        skills_v2 = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps_v2 = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        prov = json.loads((ROOT / "registry" / "skill-provenance.json").read_text(encoding="utf-8"))

        self.assertGreaterEqual(len(skills_v2), 138)
        self.assertGreaterEqual(len(caps_v2), 223)
        self.assertTrue((ROOT / "antigravity" / "skills" / "unreal-game-development-sdk" / "SKILL.md").is_file())
        self.assertTrue(
            (ROOT / "studios" / "production-studio" / "skills" / "ue-sdk-quality-certification" / "SKILL.md").is_file()
        )
        self.assertTrue(
            (ROOT / "studios" / "asset-production-studio" / "skills" / "ai-asset-pipeline" / "SKILL.md").is_file()
        )
        self.assertTrue((ROOT / "studios" / "unreal-core" / "skills" / "ue-expert-toolkit" / "SKILL.md").is_file())
        self.assertTrue((ROOT / "studios" / "asset-production-studio" / "skills" / "blender-hard-surface" / "SKILL.md").is_file())
        self.assertTrue((ROOT / "unreal" / "Plugins" / "AgentVerify" / "AgentVerify.uplugin").is_file())
        self.assertTrue((ROOT / "unreal" / "Python" / "scenario_unreal_expert" / "ue_env.py").is_file())
        self.assertTrue((ROOT / "studios" / "asset-production-studio" / "scripts" / "scenario_blender" / "bx_hardsurface.py").is_file())

        # Ensure unlicensed master archive is quarantined, not converted
        master_rows = [r for r in prov if r["archive"] == "unreal-engine-skills-master.zip"]
        self.assertEqual(len(master_rows), 84)
        self.assertTrue(all(r["disposition"] == "QUARANTINED_UNLICENSED_AND_UE59" for r in master_rows))

        # Ensure Claude hooks are quarantined
        claude_rows = [
            r for r in prov
            if r["archive"] == "unreal-engine-skills-for-claude-code-plugin-main (2).zip"
            and r["disposition"] == "QUARANTINED_CLAUDE_SPECIFIC_OR_UNIX_HOOK"
        ]
        self.assertEqual(len(claude_rows), 3)

    def test_release_binary_cli_parity_when_built(self):
        exe = ROOT / "target" / "release" / "uesdk.exe"
        if not exe.is_file():
            self.skipTest("target/release/uesdk.exe not built yet")
        out = subprocess.run(
            [str(exe), "--sdk-root", str(ROOT), "skills", "validate"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(out.stdout)
        self.assertTrue(data["valid"])
        self.assertGreaterEqual(data["skill_count"], 138)

        proj = ROOT / "benchmarks" / "blacksite" / "Blacksite.uproject"
        eng_env = os.environ.get("UE_ENGINE_ROOT")
        eng = Path(eng_env) if eng_env else None
        if proj.is_file() and eng and (eng / "Engine/Build/Build.version").is_file():
            pout = subprocess.run(
                [str(exe), "--sdk-root", str(ROOT), "project", "inspect", "--uproject", str(proj), "--engine", str(eng)],
                capture_output=True,
                text=True,
                check=True,
            )
            pdata = json.loads(pout.stdout)
            self.assertEqual(pdata["project_name"], "Blacksite")
            self.assertEqual(pdata["engine_version"], "5.8.4")
