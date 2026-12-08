from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from install import manage


class WorkspaceInstallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.base = self.workspace / ".agents" / "skills"
        output = redirect_stdout(StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    def test_install_repeat_and_uninstall_preserves_unrelated_skill(self):
        other = self.base / "other-skill"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("unrelated")
        manage(self.workspace, "install")
        manage(self.workspace, "install")
        self.assertEqual(len(list(self.base.glob("sdk-*/SKILL.md"))), 7)
        manage(self.workspace, "uninstall")
        self.assertEqual(list(self.base.iterdir()), [other])

    def test_edited_skill_prevents_bulk_uninstall(self):
        manage(self.workspace, "install")
        skill = self.base / "sdk-game-director" / "SKILL.md"
        skill.write_text("local edit")
        with self.assertRaisesRegex(ValueError, "edited"):
            manage(self.workspace, "uninstall")
        self.assertEqual(skill.read_text(), "local edit")
        self.assertEqual(len(list(self.base.glob("sdk-*/SKILL.md"))), 7)

    def test_collision_is_detected_before_installation(self):
        existing = self.base / "sdk-world-workflow"
        existing.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "not managed"):
            manage(self.workspace, "install")
        self.assertEqual(list(self.base.iterdir()), [existing])
