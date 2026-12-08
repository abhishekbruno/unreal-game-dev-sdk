import unittest

from scripts.inventory_components import classify, disposition


class InventoryTests(unittest.TestCase):
    def test_game_asset_can_also_be_a_template(self):
        self.assertEqual(classify("Templates/Example.uasset"), {"ASSET", "TEMPLATE"})

    def test_mcp_configuration_is_quarantined(self):
        tags = classify(".mcp.json")
        self.assertIn("MCP_CONFIGURATION", tags)
        self.assertEqual(disposition(tags, "MIT"), "SECURITY_QUARANTINED")

    def test_mixed_license_remains_on_hold(self):
        self.assertEqual(disposition({"SKILL"}, "MIT, CC"), "LICENSE_RESTRICTED")

    def test_permissive_skill_is_only_a_candidate(self):
        self.assertEqual(disposition({"SKILL"}, "MIT"), "ADAPTATION_REQUIRED")

    def test_cpp_and_native_plugin_are_recorded(self):
        self.assertIn("CPP", classify("Source/Foo.hpp"))
        self.assertIn("UNREAL_PLUGIN", classify("Foo.uplugin"))
