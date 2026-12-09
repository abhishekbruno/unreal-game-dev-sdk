from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.stage_third_person_fixture import stage


class ThirdPersonFixtureTests(unittest.TestCase):
    def test_existing_asset_blocks_copy_before_any_write(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            project = root / "SdkCertification.uproject"
            content = root / "Content"
            content.mkdir()
            source = root / "Source.uasset"
            source.write_bytes(b"source")
            existing = content / "Existing.uasset"
            existing.write_bytes(b"existing")
            with patch("scripts.stage_third_person_fixture.subprocess.run",
                       return_value=SimpleNamespace(stdout="")):
                with self.assertRaises(FileExistsError):
                    stage(project, [(source, Path("New.uasset")), (source, Path("Existing.uasset"))])
            self.assertFalse((content / "New.uasset").exists())
            self.assertEqual(existing.read_bytes(), b"existing")

    def test_open_disposable_editor_blocks_staging(self):
        project = Path(r"D:\Fixture\SdkCertification.uproject")
        with patch("scripts.stage_third_person_fixture.subprocess.run",
                   return_value=SimpleNamespace(stdout=f'UnrealEditor.exe "{project}"')):
            with self.assertRaisesRegex(ValueError, "Close the disposable editor"):
                stage(project, [])
