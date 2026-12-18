import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "unreal" / "Python"))

from character_sdk.blender_tools_adapter import prepare_guarded_transfer  # noqa: E402
import native_source_index  # noqa: E402


EXPECTED_NEW_EPIC_SKILLS = (
    "ue-native-source-intelligence",
    "ue-native-api-discovery",
    "ue-plugin-architecture",
    "ue-engine-version-compatibility",
    "ue-metahuman-intelligence",
    "ue-legacy-dna-compatibility",
    "ue-live-link-engineering",
    "ue-ml-deformer",
    "ue-human-motion-intelligence",
    "ue-send-to-unreal",
    "ue-rigify-integration",
    "ue-asset-import-validation",
    "ue-shader-engineering",
    "ue-compute-shaders",
    "ue-render-dependency-graph",
    "ue-chaos-engineering",
    "ue-chaos-cloth-and-flesh",
    "ue-structural-engineering",
    "ue-native-debugging",
    "ue-asset-version-management",
    "ue-source-governance",
)

EXPECTED_DOCS = (
    "ARCHITECTURE.md",
    "RESOURCE_MANIFEST.md",
    "NATIVE_SOURCE_INTELLIGENCE.md",
    "ENGINE_COMPATIBILITY.md",
    "SKILL_REGISTRY.md",
    "METAHUMAN_ENGINEERING.md",
    "BLENDER_INTEGRATION.md",
    "SHADER_ENGINEERING.md",
    "GPU_COMPUTE.md",
    "NATIVE_DEBUGGING.md",
    "ASSET_VERSIONING.md",
    "ANTIGRAVITY_INSTALLATION.md",
    "LICENSE_COMPLIANCE.md",
    "SECURITY_MODEL.md",
    "CERTIFICATION_REPORT.md",
    "REMAINING_GAPS.md",
    "vault/RESOURCE_DEDUPLICATION_REPORT.md",
    "vault/RESOURCE_LICENSE_MATRIX.md",
    "vault/RESOURCE_CAPABILITY_MATRIX.md",
    "vault/RESOURCE_TO_SKILL_MATRIX.md",
    "vault/SKILL_COVERAGE_REPORT.md",
    "vault/REFERENCE_INTELLIGENCE_ARCHITECTURE.md",
    "vault/EXECUTABLE_CAPABILITY_REPORT.md",
    "vault/GIT_PUBLICATION_REPORT.md",
)


class EpicNativeEngineeringTests(unittest.TestCase):
    def test_epic_native_skills_and_vault_totals_match_registry(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "SDK RESOURCE VAULT" / "vault-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(skills), manifest["total_skills"])
        self.assertEqual(len(caps), manifest["total_capabilities"])

        skill_map = {s["name"]: s for s in skills}
        self.assertEqual(len(skill_map), len(skills))
        for name in EXPECTED_NEW_EPIC_SKILLS:
            self.assertIn(name, skill_map)
            md = ROOT / skill_map[name]["path"]
            self.assertTrue(md.is_file(), f"Missing {md}")
            text = md.read_text(encoding="utf-8").replace("\r\n", "\n")
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription: "))

    def test_blender_tools_adapter_enforces_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            src = tpath / "sample.fbx"
            src.write_bytes(b"Kaydara FBX Binary  \x00\x1a\x00" + (7400).to_bytes(4, "little") + b"\x00" * 16)
            dest = tpath / "out"
            first = prepare_guarded_transfer(src, dest, allow_overwrite=False)
            self.assertTrue(first["allowed"])
            second = prepare_guarded_transfer(src, dest, allow_overwrite=False)
            self.assertFalse(second["allowed"])
            self.assertIn("allow_overwrite=false", second["error"])

    def test_sqlite_native_indexer_builds_and_queries_mock_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            eng = tpath / "MockUE"
            mod_dir = eng / "Engine" / "Source" / "Runtime" / "Engine" / "Classes"
            mod_dir.mkdir(parents=True)
            (eng / "Engine" / "Source" / "Runtime" / "Engine" / "Engine.Build.cs").write_text(
                'PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject" });',
                encoding="utf-8",
            )
            (mod_dir / "SamplePawn.h").write_text(
                "UCLASS()\nclass ENGINE_API ASamplePawn : public APawn {};\n",
                encoding="utf-8",
            )
            plug_dir = eng / "Engine" / "Plugins" / "RigLogic"
            plug_dir.mkdir(parents=True)
            (plug_dir / "RigLogic.uplugin").write_text('{"FriendlyName": "RigLogic", "VersionName": "1.0"}', encoding="utf-8")

            db = tpath / "idx.sqlite"
            stats = native_source_index.build_index(eng, db)
            self.assertEqual(stats["modules_indexed"], 1)
            self.assertEqual(stats["plugins_indexed"], 1)
            self.assertEqual(stats["symbols_indexed"], 1)
            q = native_source_index.query_index(db, "ASamplePawn")
            self.assertEqual(len(q["symbols"]), 1)

    def test_docs_complete_and_sanitized_from_private_links_or_paths(self):
        import os

        docs_root = ROOT / "docs" / "epic-native-engineering"
        user_home = str(Path.home())
        user_home_fwd = user_home.replace("\\", "/")
        drive_prefix = "drive.google.com" + "/file/d/"
        for rel in EXPECTED_DOCS:
            p = docs_root / rel
            self.assertTrue(p.is_file(), f"Missing doc: {p}")
            txt = p.read_text(encoding="utf-8")
            self.assertNotIn(drive_prefix, txt, f"Private Drive link leaked in {rel}")
            self.assertNotIn(user_home, txt, f"Machine-specific user path leaked in {rel}")
            self.assertNotIn(user_home_fwd, txt, f"Machine-specific user path leaked in {rel}")

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(drive_prefix, readme)
        self.assertNotIn(user_home, readme)

    def test_native_router_only_returns_installed_skills(self):
        exe = ROOT / "target" / "release" / "uesdk.exe"
        if not exe.is_file():
            self.skipTest("target/release/uesdk.exe not built yet")
        skills = {s["name"] for s in json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))}
        out = subprocess.run(
            [str(exe), "--sdk-root", str(ROOT), "native", "route", "--prompt", "Create realistic water simulation with a custom compute shader and diagnose C++ crash"],
            capture_output=True,
            text=True,
            check=True,
        )
        route = json.loads(out.stdout)
        self.assertGreater(len(route["selected_skills"]), 0)
        self.assertLessEqual(set(route["selected_skills"]), skills)


if __name__ == "__main__":
    unittest.main()
