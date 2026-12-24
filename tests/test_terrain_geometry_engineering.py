import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NEW_SKILLS = {
    "ue-computational-geometry-core": ["geometry-mesh-inspect", "geometry-mesh-optimize"],
    "ue-mesh-topology-and-uv-engineering": ["geometry-uv-pack"],
    "ue-procedural-mesh-engineering": ["native-geometry-script-authoring"],
    "ue-sdf-volumetric-modeling": ["geometry-sdf-mesh"],
    "ue-terrain-erosion-simulation": ["terrain-erosion-simulate"],
    "ue-geological-terrain-authoring": ["terrain-hydrology-analyze", "landscape-native-import"],
    "ue-procedural-architecture-generation": ["geometry-architecture-generate"],
}

NEW_CAPABILITIES = {
    "geometry-mesh-inspect": ("NATIVE_RUST", "RUST_NATIVE", "geometry_mesh_inspect"),
    "geometry-mesh-optimize": ("NATIVE_RUST", "RUST_NATIVE", "geometry_mesh_optimize"),
    "geometry-uv-pack": ("NATIVE_RUST", "RUST_NATIVE", "geometry_uv_pack"),
    "geometry-sdf-mesh": ("NATIVE_RUST", "RUST_NATIVE", "geometry_sdf_mesh"),
    "terrain-erosion-simulate": ("NATIVE_RUST", "RUST_NATIVE", "terrain_erosion_simulate"),
    "terrain-hydrology-analyze": ("NATIVE_RUST", "RUST_NATIVE", "terrain_hydrology_analyze"),
    "geometry-architecture-generate": ("NATIVE_RUST", "RUST_NATIVE", "geometry_architecture_generate"),
    "native-geometry-script-authoring": ("KNOWLEDGE_ONLY", "UNREAL_CPP", None),
    "landscape-native-import": ("KNOWLEDGE_ONLY", "UNREAL_CPP", None),
}

EXPECTED_DOCS = (
    "RESEARCH_DISCOVERY.md",
    "SKILL_GAP_ANALYSIS.md",
    "REPOSITORY_SCORECARD.md",
    "RESOURCE_ACCEPTANCE_DECISIONS.md",
    "LICENSE_AND_PROVENANCE.md",
    "ADAPTATION_REPORT.md",
    "SKILL_INVENTORY.md",
    "CAPABILITY_INTEGRATION_MATRIX.md",
    "ROUTING_VERIFICATION.md",
    "GEOMETRY_VERIFICATION.md",
    "HARDWARE_REPORT.md",
    "LIMITATIONS.md",
    "FINAL_RELEASE_REPORT.md",
    "arc02-release-manifest.json",
    "skill-inventory.json",
    "capability-matrix.json",
)

ROUTER_CASES = (
    (
        "Inspect this watertight mesh for non-manifold edges and optimize vertex cache order",
        "computational_geometry",
        "ue-computational-geometry-core",
    ),
    (
        "Pack lightmap UV islands into a UV atlas with consistent texel density",
        "uv_and_topology_engineering",
        "ue-mesh-topology-and-uv-engineering",
    ),
    (
        "Build procedural furniture with Geometry Script primitives and bevels",
        "procedural_mesh_construction",
        "ue-procedural-mesh-engineering",
    ),
    (
        "Model a smooth union SDF of a vase and extract an isosurface mesh",
        "sdf_volumetric_modeling",
        "ue-sdf-volumetric-modeling",
    ),
    (
        "Simulate hydraulic erosion on a heightmap with thermal talus relaxation",
        "terrain_erosion_simulation",
        "ue-terrain-erosion-simulation",
    ),
    (
        "Author geological terrain with strata, hydrology and watershed drainage",
        "terrain_and_geology_authoring",
        "ue-geological-terrain-authoring",
    ),
    (
        "Generate a procedural architecture building facade with storeys, mullions and gable roof",
        "procedural_architecture",
        "ue-procedural-architecture-generation",
    ),
)


class TerrainGeometryEngineeringTests(unittest.TestCase):
    def test_registries_vault_and_new_skills_are_consistent(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "SDK RESOURCE VAULT" / "vault-manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(len(skills), 180)
        self.assertEqual(len(caps), 285)
        self.assertEqual(len({s["name"] for s in skills}), 180)
        self.assertEqual(len({c["id"] for c in caps}), 285)
        self.assertEqual(manifest["total_skills"], 180)
        self.assertEqual(manifest["total_capabilities"], 285)
        self.assertEqual(manifest["skills_by_studio"]["world-studio"], 21)
        status_counts = {}
        for cap in caps:
            status_counts[cap["status"]] = status_counts.get(cap["status"], 0) + 1
        self.assertEqual(status_counts, manifest["capabilities_by_status"])
        self.assertEqual(status_counts["NATIVE_RUST"], 70)
        self.assertEqual(status_counts["KNOWLEDGE_ONLY"], 170)

        inventory = manifest["resource_inventory"]
        self.assertEqual(inventory["terrain_geometry_additions"], 0)
        self.assertEqual(inventory["terrain_geometry_reference_repositories"], 45)
        self.assertEqual(inventory["terrain_geometry_cloned_repositories"], 15)

        skill_map = {s["name"]: s for s in skills}
        for name, expected_caps in NEW_SKILLS.items():
            self.assertIn(name, skill_map)
            record = skill_map[name]
            self.assertEqual(record["studio"], "world-studio")
            self.assertEqual(record["status"], "ACTIVE_V2")
            self.assertEqual(record["capabilities"], expected_caps)
            self.assertEqual(record["path"], f"studios/world-studio/skills/{name}/SKILL.md")
            md = ROOT / record["path"]
            self.assertTrue(md.is_file(), md)
            text = md.read_text(encoding="utf-8").replace("\r\n", "\n")
            self.assertTrue(text.startswith(f"---\nname: {name}\ndescription: "))
            folder = md.parent
            references = sorted((folder / "references").glob("*.md"))
            self.assertEqual(record["reference_count"], len(references))
            self.assertGreaterEqual(len(references), 3)
            workflows = list((folder / "workflows").glob("*.md"))
            self.assertGreaterEqual(len(workflows), 1)
            templates = [p for p in (folder / "templates").iterdir() if p.is_file()]
            self.assertGreaterEqual(len(templates), 2)
            schemas = list((folder / "schemas").glob("*.schema.json"))
            self.assertGreaterEqual(len(schemas), 1)
            for template in templates:
                if template.suffix == ".json":
                    json.loads(template.read_text(encoding="utf-8"))
            for schema in schemas:
                data = json.loads(schema.read_text(encoding="utf-8"))
                self.assertTrue(
                    data.get("type") == "object" or "oneOf" in data or "anyOf" in data,
                    f"{schema} lacks an object/oneOf schema shape",
                )
            source = md.read_text(encoding="utf-8")
            self.assertIn("native", source.lower())
            self.assertIn(".uasset", source)

    def test_new_capabilities_declare_offline_native_and_knowledge_handoffs(self):
        skills = json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))
        caps = json.loads((ROOT / "registry" / "capabilities-v2.json").read_text(encoding="utf-8"))
        skill_names = {s["name"] for s in skills}
        cap_map = {c["id"]: c for c in caps}
        for cid, (status, route, tool) in NEW_CAPABILITIES.items():
            self.assertIn(cid, cap_map)
            cap = cap_map[cid]
            self.assertEqual(cap["status"], status)
            self.assertEqual(cap["unreal_route"], route)
            self.assertEqual(cap["studio"], "world-studio")
            self.assertIn(cap["primary_skill"], skill_names)
            for specialist in cap["specialist_skills"]:
                self.assertIn(specialist, skill_names)
            if status == "NATIVE_RUST":
                self.assertEqual(cap["rust_handler"], tool)
                self.assertEqual(cap["required_mcp_tools"], [tool])
                self.assertEqual(cap["verification_level"], "OFFLINE_VERIFIED")
                self.assertIn("sdk-geometry", cap["dependencies"])
                self.assertTrue(cap["limitations"])
                for evidence in cap["test_evidence"]:
                    self.assertTrue((ROOT / evidence).exists(), evidence)
            else:
                self.assertIsNone(cap["rust_handler"])
                self.assertEqual(cap["required_mcp_tools"], [])
                self.assertEqual(cap["supported_unreal_versions"], ["5.8.4"])

    def test_provenance_records_terrain_research_with_verified_licenses(self):
        prov = json.loads((ROOT / "registry" / "skill-provenance.json").read_text(encoding="utf-8"))
        upstream = json.loads((ROOT / "registry" / "upstream-sources.json").read_text(encoding="utf-8"))
        research = [row for row in prov if row["disposition"].startswith(("TERRAIN_GEOMETRY_", "REJECTED_TERRAIN_"))]
        self.assertEqual(len(research), 45)
        for row in research:
            self.assertIn("archive", row)
            self.assertIn("license", row)
            self.assertIn("note", row)
        rejected = {row["archive"].split("@")[0] for row in research if row["disposition"].startswith("REJECTED_TERRAIN_")}
        self.assertIn("weigert__SimpleHydrology", rejected)
        self.assertNotIn("EL4CTEO__blender-skills", rejected)
        summary = upstream["terrain_geometry_research"]
        self.assertEqual(summary["repositories_discovered"], 45)
        self.assertEqual(summary["repositories_cloned"], 15)
        self.assertEqual(summary["search_queries"], 17)
        self.assertEqual(summary["archives_added"], 0)
        statuses = {}
        for row in upstream["repositories"]:
            statuses[row.get("status")] = statuses.get(row.get("status"), 0) + 1
        self.assertEqual(statuses.get("cloned_reference"), 15)

    def test_docs_complete_and_sanitized(self):
        docs_root = ROOT / "docs" / "terrain-geometry-engineering"
        user_home = str(Path.home())
        user_home_fwd = user_home.replace("\\", "/")
        drive_prefix = "drive.google.com" + "/file/d/"
        for rel in EXPECTED_DOCS:
            path = docs_root / rel
            self.assertTrue(path.is_file(), f"Missing doc: {path}")
            text = path.read_text(encoding="utf-8")
            self.assertGreater(len(text), 200, rel)
            self.assertNotIn(drive_prefix, text, rel)
            self.assertNotIn(user_home, text, rel)
            self.assertNotIn(user_home_fwd, text, rel)
        limitations = (docs_root / "LIMITATIONS.md").read_text(encoding="utf-8")
        self.assertIn("L5", limitations)
        release = (docs_root / "FINAL_RELEASE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("180", release)
        self.assertIn("285", release)
        self.assertIn("Rust", release)
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("arc02-release-manifest.json", "skill-inventory.json", "capability-matrix.json"):
                data = json.loads((docs_root / rel).read_text(encoding="utf-8"))
                self.assertIsInstance(data, dict)

    def test_uv_layout_svg_template_renders_report(self):
        script = (
            ROOT
            / "studios/world-studio/skills/ue-mesh-topology-and-uv-engineering/templates/uv_layout_svg.py"
        )
        report = {
            "atlas_width": 2.0,
            "atlas_height": 2.0,
            "padding": 0.01,
            "occupied_area_ratio": 0.5,
            "placements": [
                {"index": 0, "x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0, "rotated": False},
                {"index": 1, "x": 1.01, "y": 0.0, "width": 0.5, "height": 1.0, "rotated": True},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "pack.json"
            out = tmp_path / "atlas.svg"
            src.write_text(json.dumps({"result": {"structuredContent": {"data": report}}}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script), str(src), str(out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            svg = out.read_text(encoding="utf-8")
            self.assertTrue(svg.startswith("<svg "))
            self.assertIn("islands 2", svg)
            self.assertIn("#1 R", svg)
            self.assertEqual(svg.count("<rect "), 4)

    def test_heightmap_png_template_round_trips_and_rejects_bad_input(self):
        script = ROOT / "studios/world-studio/skills/ue-terrain-erosion-simulation/templates/heightmap_png.py"
        report = {
            "width": 4,
            "height": 3,
            "heights": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "erosion.json"
            out = tmp_path / "height.png"
            map_out = tmp_path / "map.json"
            src.write_text(json.dumps(report), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    str(src),
                    str(out),
                    "--verify",
                    "--min-height",
                    "0",
                    "--max-height",
                    "1.2",
                    "--map-out",
                    str(map_out),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            png = out.read_bytes()
            self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(png[24], 16)
            self.assertEqual(png[25], 0)
            mapping = json.loads(map_out.read_text(encoding="utf-8"))
            self.assertTrue(mapping["verified_roundtrip"])
            self.assertEqual(mapping["mode"], "fixed")
            self.assertEqual(mapping["clipped_cells"], 0)
            self.assertEqual(mapping["height_span_m"], 1.2)

            bad = tmp_path / "bad.json"
            bad.write_text(
                json.dumps({"width": 2, "height": 2, "heights": [0.0, math.nan, 0.0, 0.0]}),
                encoding="utf-8",
            )
            failed = subprocess.run(
                [sys.executable, str(script), str(bad), str(tmp_path / "bad.png")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertNotEqual(failed.returncode, 0)

    def test_terrain_derived_masks_template_computes_layers(self):
        script = (
            ROOT
            / "studios/world-studio/skills/ue-geological-terrain-authoring/templates/terrain_derived_masks.py"
        )
        width, height = 3, 3
        heights = [0.0, 5.0, 10.0, 2.0, 3.0, 7.0, 1.0, 2.0, 4.0]
        accumulation = [1, 4, 16, 2, 1, 8, 1, 1, 2]
        report = {
            "width": width,
            "height": height,
            "filled_heights": heights,
            "accumulation": accumulation,
            "river_threshold": 16,
            "filled_sha256": "0" * 64,
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "hydrology.json"
            out = tmp_path / "masks.json"
            src.write_text(json.dumps(report), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script), str(src), "--out", str(out)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], 1)
            self.assertEqual(data["summary"]["river_cells"], 1)
            self.assertEqual(data["summary"]["has_accumulation"], True)
            for key in ("slope_deg", "cliff", "alluvium", "river", "ridge", "sediment_fan"):
                self.assertEqual(len(data["masks"][key]), width * height)
            self.assertEqual(data["masks"]["river"][2], 1.0)
            self.assertEqual(sum(data["masks"]["river"]), 1.0)
            for key in ("cliff", "alluvium", "ridge", "sediment_fan"):
                self.assertTrue(all(0.0 <= v <= 1.0 for v in data["masks"][key]))
            self.assertEqual(data["source"]["used_filled_heights"], True)

    def test_router_activates_arc02_skills_via_release_binary(self):
        exe = ROOT / "target" / "release" / "uesdk.exe"
        if not exe.is_file():
            self.skipTest("target/release/uesdk.exe not built yet")
        skills = {s["name"] for s in json.loads((ROOT / "registry" / "skills-v2.json").read_text(encoding="utf-8"))}
        for prompt, department, expected_skill in ROUTER_CASES:
            out = subprocess.run(
                [str(exe), "--sdk-root", str(ROOT), "native", "route", "--prompt", prompt],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=True,
            )
            route = json.loads(out.stdout)
            self.assertIn(department, route["matched_departments"], prompt)
            self.assertIn(expected_skill, route["selected_skills"], prompt)
            self.assertLessEqual(set(route["selected_skills"]), skills)
            if "watertight" in prompt or "watershed" in prompt:
                self.assertNotIn("shader_and_gpu_compute", route["matched_departments"], prompt)


if __name__ == "__main__":
    unittest.main()
