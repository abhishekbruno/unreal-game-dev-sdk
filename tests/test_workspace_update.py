from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import install


class WorkspaceUpdateTests(unittest.TestCase):
    def test_update_then_rollback_restores_original_bytes(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            root = Path(temp).resolve()
            install.manage(root, "install")
            target = root / ".agents/skills/sdk-game-director/SKILL.md"
            old = target.read_bytes()
            real_stage = install.stage

            def stage_next(destination):
                names = real_stage(destination)
                source = destination / "game-architect/skills/sdk-game-director/SKILL.md"
                source.write_bytes(source.read_bytes() + b"\nUpgrade fixture.\n")
                return names

            with patch.object(install, "stage", stage_next):
                install.manage(root, "update")
                self.assertNotEqual(target.read_bytes(), old)
                install.manage(root, "rollback")
                self.assertEqual(target.read_bytes(), old)
                install.manage(root, "uninstall")
                self.assertFalse(target.exists())

    def test_cannot_update_an_unmanaged_workspace(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, "installed"):
                install.manage(root, "update")

    def test_disable_and_enable_preserve_skill_bytes(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            root = Path(temp)
            install.manage(root, "install")
            skills = root / ".agents" / "skills"
            old = {p.parent.name: p.read_bytes() for p in skills.glob("sdk-*/SKILL.md")}
            install.manage(root, "disable")
            install.manage(root, "disable")
            self.assertEqual(list(skills.glob("sdk-*/SKILL.md")), [])
            install.manage(root, "enable")
            self.assertEqual({p.parent.name: p.read_bytes() for p in skills.glob("sdk-*/SKILL.md")}, old)

    def test_failed_update_restores_files_already_written(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            root = Path(temp)
            install.manage(root, "install")
            base = root / ".agents" / "skills"
            before = {p.relative_to(base): p.read_bytes() for p in base.rglob("*") if p.is_file()}
            real_stage, real_write = install.stage, install.atomic_write

            def stage_next(destination):
                names = real_stage(destination)
                for skill in destination.glob("*/skills/*/SKILL.md"):
                    skill.write_bytes(skill.read_bytes() + b"\nUpgrade fixture.\n")
                return names

            injected = False

            def fail_second_skill(path, data):
                nonlocal injected
                if path.parent.name == "sdk-game-director" and path.name == ".unreal-sdk-sha256" and not injected:
                    injected = True
                    raise OSError("injected write failure")
                return real_write(path, data)

            with patch.object(install, "stage", stage_next), patch.object(install, "atomic_write", fail_second_skill):
                with self.assertRaisesRegex(OSError, "injected"):
                    install.manage(root, "update")
            after = {p.relative_to(base): p.read_bytes() for p in base.rglob("*") if p.is_file()}
            self.assertEqual(before, after)
