import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sdk import ROOT, registry, safe_child, stage


class PackageTests(unittest.TestCase):
    def test_paths_cannot_escape_package(self):
        for item in ("../SKILL.md", "/SKILL.md", "x:alternate"):
            with self.subTest(item=item), self.assertRaises(ValueError):
                safe_child(ROOT, item)

    def test_bundles_contain_only_manifests_and_unique_skills(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            names = stage(root)
            self.assertEqual(len(names), 7)
            paths = [p.relative_to(root).parts for p in root.rglob("*") if p.is_file()]
            self.assertEqual(len(paths), len(names) + len(registry('skills')))
            skills = [p[-2] for p in paths if p[-1] == "SKILL.md"]
            self.assertEqual(len(set(skills)), len(registry('skills')))

    def test_templates_reference_known_capabilities(self):
        ids = {row["id"] for row in registry("capabilities")}
        data = json.loads((ROOT / "templates" / "genres.json").read_text(encoding="utf-8"))
        self.assertEqual(len({row["id"] for row in data}), 10)
        for row in data:
            self.assertLessEqual(set(row["required_capabilities"]), ids)

    def test_capability_rejects_missing_tool_mapping(self):
        from unittest.mock import patch
        original_registry = registry

        def bad_registry(name):
            rows = original_registry(name)
            if name == "capabilities":
                rows[0]["required_mcp_tools"] = ["missing.tool"]
            return rows

        with TemporaryDirectory() as folder, patch("sdk.registry", bad_registry):
            with self.assertRaisesRegex(ValueError, "Unknown tool mapping"):
                stage(Path(folder))
