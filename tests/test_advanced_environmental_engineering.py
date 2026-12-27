import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NEW_SKILLS = {
    "ue-surface-water-and-capillarity": ("visual-studio", "surface-water-capillarity-authoring"),
    "ue-ocean-and-coastal-simulation": ("visual-studio", "ocean-coastal-simulation-authoring"),
    "ue-weathering-and-decay-simulation": ("visual-studio", "environmental-weathering-decay-authoring"),
    "ue-snow-ice-cryosphere": ("visual-studio", "snow-ice-cryosphere-authoring"),
    "ue-computational-botany": ("world-studio", "computational-botany-authoring"),
    "ue-environmental-disturbance-recovery": ("world-studio", "disturbance-recovery-authoring"),
    "ue-geospatial-world-integration": ("world-studio", "geospatial-world-authoring"),
    "ue-photogrammetry-terrain-reconstruction": ("world-studio", "photogrammetry-reconstruction-authoring"),
    "ue-soil-and-ground-interaction": ("world-studio", "soil-ground-interaction-authoring"),
    "ue-multiscale-environmental-simulation": ("world-studio", "multiscale-environmental-simulation"),
    "ue-environmental-data-assimilation": ("world-studio", "environmental-data-assimilation-authoring"),
    "ue-environmental-fluid-dynamics": ("gameplay-studio", "environmental-fluid-dynamics-authoring"),
    "ue-environmental-visual-assessment": ("production-studio", "environmental-visual-assessment"),
    "ue-environmental-simulation-profiling": ("production-studio", "environmental-simulation-profiling"),
}

SELF_TESTS = (
    "studios/visual-studio/skills/ue-surface-water-and-capillarity/templates/surface_runoff_mask.py",
    "studios/visual-studio/skills/ue-ocean-and-coastal-simulation/templates/sea_state_validate.py",
    "studios/visual-studio/skills/ue-snow-ice-cryosphere/templates/degree_day_model.py",
    "studios/world-studio/skills/ue-computational-botany/scripts/tree_skeleton.py",
    "studios/world-studio/skills/ue-environmental-disturbance-recovery/templates/cellular_spread.py",
    "studios/world-studio/skills/ue-geospatial-world-integration/scripts/wgs84_enu.py",
    "studios/world-studio/skills/ue-photogrammetry-terrain-reconstruction/templates/ground_height_test.py",
    "studios/world-studio/skills/ue-soil-and-ground-interaction/templates/soil_water_balance.py",
    "studios/world-studio/skills/ue-multiscale-environmental-simulation/templates/grid_hierarchy.py",
    "studios/world-studio/skills/ue-environmental-data-assimilation/templates/assimilate_grid.py",
    "studios/gameplay-studio/skills/ue-environmental-fluid-dynamics/templates/fluid_budget.py",
    "studios/gameplay-studio/skills/ue-environmental-fluid-dynamics/templates/shallow_water_1d.py",
    "studios/production-studio/skills/ue-environmental-visual-assessment/scripts/capture_review.py",
    "studios/production-studio/skills/ue-environmental-simulation-profiling/templates/benchmark_ledger.py",
)

EXPECTED_ARC_DOCS = (
    "RESEARCH_DISCOVERY.md",
    "EXTERNAL_SKILL_DISCOVERY.md",
    "EXTERNAL_SKILL_SCORECARD.md",
    "REPOSITORY_INVESTIGATION_REPORT.md",
    "RESOURCE_ACCEPTANCE_DECISIONS.md",
    "RESEARCH_MANIFEST.json",
    "LICENSE_AND_PROVENANCE.md",
    "SKILL_GAP_ANALYSIS.md",
    "MANDATORY_SKILL_COVERAGE.md",
    "ANTIGRAVITY_CONVERSION_REPORT.md",
    "SKILL_INSTALLATION_MANIFEST.json",
    "CAPABILITY_INTEGRATION_MATRIX.md",
    "NATIVE_UNREAL_IMPLEMENTATION.md",
    "CROSS_SYSTEM_ORCHESTRATION.md",
    "ROUTING_VERIFICATION.md",
    "SKILL_LENGTH_REMEDIATION.md",
    "ACTUAL_ANTIGRAVITY_INSTALLATION.md",
    "MATURITY_MATRIX.md",
    "LIMITATIONS.md",
    "FINAL_RELEASE_REPORT.md",
)

ROUTER_CASES = (
    ("Make rain on glass look realistic with rivulets", "ue-surface-water-and-capillarity"),
    ("Create a stormy ocean with rolling waves", "ue-ocean-and-coastal-simulation"),
    ("Add shoreline foam where waves meet the beach", "ue-ocean-and-coastal-simulation"),
    ("Generate procedural trees with realistic branching", "ue-computational-botany"),
    ("Create a wind forest with swaying trees", "ue-environmental-wind"),
    ("Build a volumetric thunderstorm over the valley", "ue-volumetric-clouds"),
    ("Add localized fog around the ruins", "ue-dynamic-weather"),
    ("Simulate snow accumulation and melting on terrain", "ue-snow-ice-cryosphere"),
    ("Show snow footprints after walking through fresh snow", "ue-snow-ice-cryosphere"),
    ("Apply geological weathering to a cliff face", "ue-weathering-and-decay-simulation"),
    ("Build an abandoned weathered building", "ue-weathering-and-decay-simulation"),
    ("Grow moss by moisture on stone walls", "ue-weathering-and-decay-simulation"),
    ("Create forest recovery after a wildfire", "ue-environmental-disturbance-recovery"),
    ("Import geographic terrain from coordinates", "ue-geospatial-world-integration"),
    ("Plan photogrammetry reconstruction from a drone survey", "ue-photogrammetry-terrain-reconstruction"),
    ("Simulate soil and mud response to rainfall", "ue-soil-and-ground-interaction"),
    ("Coordinate rain, wind, materials and water state updates", "ue-material-physics-engineering"),
    ("Preserve biome after save/load", "ue-world-simulation-state"),
    ("Diagnose blurry environmental assets in screenshots", "ue-environmental-visual-assessment"),
    ("Diagnose incorrect water movement in the river", "ue-environmental-fluid-dynamics"),
    ("Optimize a dense forest for RTX 2050", "ue-profiling-and-optimization"),
    ("Optimize volumetric clouds and volumetric fog at 1080p", "ue-volumetric-clouds"),
    ("Diagnose GPU bottlenecks in the environment pass", "ue-environmental-simulation-profiling"),
    ("Implement large-world environmental streaming with a cell hierarchy", "ue-multiscale-environmental-simulation"),
    ("Validate simulation consistency across weather and terrain", "ue-env-simulation-profiling"),
)
ROUTER_CASES = tuple(
    (prompt, "ue-environmental-simulation-profiling" if expected == "ue-env-simulation-profiling" else expected)
    for prompt, expected in ROUTER_CASES
)

NEGATIVE_PROMPTS = (
    "Configure gameplay ability cooldowns",
    "Pack UV islands",
    "Diagnose collision tunneling",
    "Generate a gameplay demo recording",
    "Register a new input action",
    "Review trust and safety policy",
    "Fog of war minimap",
    "Adjust post process exposure",
    "Create a sequencer cinematic camera move",
)


def _body_bytes(text: str) -> int:
    normalized = text.replace("\r\n", "\n")
    return len(normalized.split("---", 2)[2].encode("utf-8"))


class AdvancedEnvironmentalEngineeringTests(unittest.TestCase):
    def test_registries_vault_and_new_skills_are_consistent(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        vault = json.loads((ROOT / "SDK RESOURCE VAULT" / "vault-manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(len(skills), 207)
        self.assertEqual(len(caps), 311)
        self.assertEqual(len(skills), vault["total_skills"])
        self.assertEqual(len(caps), vault["total_capabilities"])
        self.assertEqual(len({s["name"] for s in skills}), len(skills))
        self.assertEqual(len({c["id"] for c in caps}), len(caps))
        studios = {}
        for skill in skills:
            studios[skill["studio"]] = studios.get(skill["studio"], 0) + 1
        self.assertEqual(studios, vault["skills_by_studio"])
        statuses = {}
        for cap in caps:
            statuses[cap["status"]] = statuses.get(cap["status"], 0) + 1
        self.assertEqual(statuses, vault["capabilities_by_status"])
        self.assertEqual(vault["vault_version"], "2.7")
        self.assertEqual(vault["zero_cost_policy_inr"], 0)

        inventory = vault["resource_inventory"]["advanced_environmental_research"]
        self.assertEqual(inventory["combined_repositories"], 57)
        self.assertEqual(inventory["wave_2_repositories"], 29)
        self.assertEqual(inventory["independent_skill_candidates_cloned"], 8)
        self.assertEqual(inventory["remediation"]["legacy_skills_over_24000_bytes_after"], 0)

        skill_map = {s["name"]: s for s in skills}
        cap_map = {c["id"]: c for c in caps}
        for name, (studio, cap_id) in NEW_SKILLS.items():
            self.assertIn(name, skill_map, name)
            record = skill_map[name]
            self.assertEqual(record["studio"], studio)
            self.assertEqual(record["path"], f"studios/{studio}/skills/{name}/SKILL.md")
            self.assertEqual(record["status"], "ACTIVE_V2")
            self.assertEqual(record["capabilities"], [cap_id])
            self.assertTrue(record["path"] and (ROOT / record["path"]).is_file())
            self.assertIn(cap_id, cap_map)
            cap = cap_map[cap_id]
            self.assertEqual(cap["primary_skill"], name)
            self.assertEqual(cap["studio"], studio)
            self.assertEqual(cap["status"], "KNOWLEDGE_ONLY")
            self.assertIsNone(cap["rust_handler"])
            self.assertIn("ROUTING_VERIFICATION.md", " ".join(cap["test_evidence"]))

            skill_text = (ROOT / record["path"]).read_text(encoding="utf-8")
            self.assertTrue(
                skill_text.startswith(f"---\nname: {name}\ndescription: "),
                name,
            )
            self.assertLessEqual(_body_bytes(skill_text), 24000, name)
            package = (ROOT / record["path"]).parent
            files = [p for p in package.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
            self.assertGreaterEqual(len(files), 4, name)
            refs = [p for p in files if p.relative_to(package).as_posix().startswith("references/")]
            self.assertGreaterEqual(len(refs), 1, name)
            for md in package.rglob("*.md"):
                text = md.read_text(encoding="utf-8")
                for match in re.finditer(r"\]\(([^)]+)\)", text):
                    target = match.group(1).split("#")[0].strip()
                    if not target or re.match(r"^[a-z]+://", target):
                        continue
                    self.assertTrue((md.parent / target).exists(), f"{md}: {target}")

    def test_legacy_length_remediation_and_provenance(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        for record in skills:
            path = ROOT / record["path"]
            self.assertTrue(path.is_file(), record["path"])
            text = path.read_text(encoding="utf-8")
            self.assertLessEqual(_body_bytes(text), 24000, record["name"])
            if "references/extended-guidance.md" in text:
                guidance = path.parent / "references" / "extended-guidance.md"
                self.assertTrue(guidance.is_file(), record["name"])
                self.assertGreater(guidance.stat().st_size, 1000, record["name"])

        prov = json.loads((ROOT / "registry" / "skill-provenance.json").read_text(encoding="utf-8"))
        original = [r for r in prov if r["disposition"] == "ORIGINAL_AUTHORED_ARC04_2"]
        self.assertEqual(len(original), 14)
        research = [r for r in prov if r["disposition"].startswith("ENVIRONMENTAL_ARC042_")]
        self.assertEqual(len(research), 57)
        for row in research:
            self.assertTrue(row.get("archive"))
            self.assertTrue(row.get("license"))
            self.assertTrue(row.get("note"))
        master = [r for r in prov if r["archive"] == "unreal-engine-skills-master.zip"]
        self.assertEqual(len(master), 84)
        claude = [
            r
            for r in prov
            if r["archive"] == "unreal-engine-skills-for-claude-code-plugin-main (2).zip"
            and r["disposition"] == "QUARANTINED_CLAUDE_SPECIFIC_OR_UNIX_HOOK"
        ]
        self.assertEqual(len(claude), 3)

        upstream = json.loads((ROOT / "registry" / "upstream-sources.json").read_text(encoding="utf-8"))
        summary = upstream["advanced_environmental_research"]
        self.assertEqual(summary["repositories_discovered"], 57)
        self.assertEqual(summary["independent_skill_repositories_cloned"], 8)
        self.assertEqual(summary["archives_added"], 0)
        self.assertEqual(len(summary["repositories"]), 57)
        decisions = {r["decision"] for r in summary["repositories"]}
        self.assertIn("ACCEPTED_KNOWLEDGE_ADAPTATION", decisions)
        self.assertIn("REJECTED", decisions)

    def test_research_manifest_and_docs_are_complete_and_sanitized(self):
        docs_root = ROOT / "docs" / "environmental-simulation-ecosystem-engineering" / "arc04-2"
        user_home = str(Path.home())
        for rel in EXPECTED_ARC_DOCS:
            path = docs_root / rel
            self.assertTrue(path.is_file(), rel)
            text = path.read_text(encoding="utf-8")
            self.assertGreater(len(text), 200, rel)
            self.assertNotIn("drive.google.com/file/d/", text, rel)
            self.assertNotIn(user_home, text, rel)
            self.assertNotIn(user_home.replace("\\", "/"), text, rel)

        manifest = json.loads((docs_root / "RESEARCH_MANIFEST.json").read_text(encoding="utf-8"))
        summary = manifest["summary"]
        self.assertEqual(len(manifest["repositories"]), 57)
        self.assertEqual(summary["unique_repositories"], 56)
        self.assertEqual(summary["wave_1_repositories"], 28)
        self.assertEqual(summary["wave_2_repositories"], 29)
        self.assertEqual(summary["wave_2_selected_files"], 194)
        self.assertEqual(summary["wave_2_skill_tree_paths"], 439)
        self.assertEqual(summary["new_skill_packages_authored"], 14)
        self.assertEqual(summary["legacy_skill_bodies_remediated"], 24)
        self.assertEqual(len(manifest["independent_skill_candidates"]), 8)
        all_rows = {r["repo"] for r in manifest["repositories"]}
        for mandatory in (
            "CesiumGS/cesium-unreal",
            "tordanik/OSM2World",
            "OpenDroneMap/ODM",
            "PDAL/PDAL",
            "OSGeo/gdal",
            "doyubkim/fluid-engine-dev",
            "InteractiveComputerGraphics/SPlisHSPlasH",
            "OpenFOAM/OpenFOAM-dev",
            "DualSPHysics/DualSPHysics",
            "thunil/mantaflow",
            "NVIDIA/gvdb-voxels",
            "taichi-dev/taichi_elements",
            "wave-harmonic/crest",
            "jbouny/fft-ocean",
            "NOAA-EMC/WW3",
            "openalea/plantgl",
            "openalea/lpy",
            "openalea/mtg",
            "mbedward/farsite",
            "GPUOpen-LibrariesAndSDKs/FidelityFX-SDK",
            "InteractiveComputerGraphics/PositionBasedDynamics",
            "google/filament",
            "Auburn/FastNoiseLite",
            "Scrawk/Brunetons-Atmospheric-Scatter",
            "ebruneton/precomputed_atmospheric_scattering",
            "friggog/tree-gen",
            "jasonwebb/2d-space-colonization-experiments",
            "landlab/landlab",
            "mdbartos/pysheds",
            "jblindsay/whitebox-tools",
            "dandrino/terrain-erosion-3-ways",
            "weigert/SoilMachine",
            "weigert/SimpleHydrology",
            "open-meteo/open-meteo",
            "wrf-model/WRF",
            "projectmesa/mesa",
            "NetLogo/models",
            "NVIDIA/warp",
            "AcademySoftwareFoundation/openvdb",
        ):
            self.assertIn(mandatory, all_rows, mandatory)
        for repo in ("NeroJ7/Scenario-Agent-Skills", "quodsoler/unreal-engine-skills", "EpicGames/unreal-engine-skills-for-claude-code-plugin"):
            self.assertIn(repo, all_rows, repo)
        for record in manifest["repositories"]:
            self.assertIn("decision", record)
            if record["wave"] == "arc04.2" and record.get("scores"):
                components = record["scores"]
                expected = round(
                    0.20 * components["accuracy"]
                    + 0.20 * components["depth"]
                    + 0.20 * components["unreal_applicability"]
                    + 0.15 * components["workflow"]
                    + 0.10 * components["license"]
                    + 0.10 * components["hardware"]
                    + 0.05 * components["maintenance"]
                )
                self.assertEqual(record["score"], expected, record["repo"])

        installation = json.loads((docs_root / "SKILL_INSTALLATION_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(installation["before_skills"], 193)
        self.assertEqual(installation["after_skills"], 207)
        self.assertEqual(installation["after_capabilities"], 311)
        self.assertEqual(installation["new_skills"], 14)
        self.assertEqual(installation["extended_existing_skills"], 13)
        self.assertEqual(installation["remediated_legacy_skills"], 24)

    def test_python_environmental_templates_self_test(self):
        for rel in SELF_TESTS:
            completed = subprocess.run(
                [sys.executable, str(ROOT / rel), "--self-test"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(completed.returncode, 0, f"{rel}: {completed.stderr}")
            self.assertIn("self-test OK", completed.stdout, rel)

    @unittest.skipUnless((ROOT / "target" / "release" / "uesdk.exe").is_file(), "release binary not built")
    def test_release_binary_validates_and_routes_mandatory_prompts(self):
        exe = ROOT / "target" / "release" / "uesdk.exe"
        validation = subprocess.run(
            [str(exe), "--sdk-root", str(ROOT), "skills", "validate"],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(validation.stdout)
        self.assertTrue(payload["valid"])
        self.assertEqual(payload["skill_count"], 207)
        self.assertEqual(payload["capability_summary"]["total"], 311)

        for prompt, expected in ROUTER_CASES:
            route = subprocess.run(
                [str(exe), "--sdk-root", str(ROOT), "native", "route", "--prompt", prompt],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(route.stdout)
            self.assertIn(expected, data["selected_skills"], f"{prompt}: {data['selected_skills']}")

        for prompt in NEGATIVE_PROMPTS:
            route = subprocess.run(
                [str(exe), "--sdk-root", str(ROOT), "native", "route", "--prompt", prompt],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(route.stdout)
            self.assertFalse(
                any(d.startswith("environmental_") or d == "biome_ecosystem" for d in data["matched_departments"]),
                f"{prompt}: {data['matched_departments']}",
            )


if __name__ == "__main__":
    unittest.main()
