import importlib.util
import io
import sqlite3
import stat
import zipfile
import zlib
from pathlib import Path

import pytest

from scripts.audit_world_simulation_archives import inspect_members


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "sqlite_checkpoint",
    ROOT / "studios/world-studio/skills/ue-world-simulation-state/templates/sqlite_checkpoint.py",
)
store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store)


@pytest.mark.parametrize("member", ["../escape", "root/../../escape", "root/C:stream", "root/COM1"])
def test_zip_rejects_unsafe_members(member):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(member, b"test")
    with zipfile.ZipFile(buffer) as archive, pytest.raises(ValueError, match="Unsafe"):
        inspect_members(archive)


def test_checkpoint_rolls_back_failed_update_and_round_trips():
    original = '{"world":"world","revision":1}'
    updated = '{"world":"world","revision":2}'
    with sqlite3.connect(":memory:") as database:
        store.create_table(database)
        store.save(database, "world", 1, None, original)
        with pytest.raises(ValueError, match="revision changed"):
            store.save(database, "world", 2, 0, updated)
        database.execute("""
            CREATE TRIGGER fail_update BEFORE UPDATE ON simulation_checkpoint
            BEGIN SELECT RAISE(ABORT, 'injected failure'); END
        """)
        with pytest.raises(sqlite3.IntegrityError, match="injected failure"):
            store.save(database, "world", 2, 1, updated)
        assert not database.in_transaction
        assert store.restore(database, "world") == (1, original)


@pytest.mark.parametrize("bad_blob", [b"invalid", zlib.compress(b"x" * 100_000)])
def test_checkpoint_rejects_corruption_and_excess_expansion(bad_blob):
    with sqlite3.connect(":memory:") as database:
        store.create_table(database)
        store.save(database, "world", 1, None, '{"world":"world","revision":1}')
        database.execute("UPDATE simulation_checkpoint SET compressed = ?", (bad_blob,))
        with pytest.raises(ValueError):
            store.restore(database, "world")


def test_zip_extraction_omits_symlink(tmp_path):
    from scripts.audit_world_simulation_archives import extract

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        member = zipfile.ZipInfo("root/link")
        member.create_system = 3
        member.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(member, "../../outside")
        archive.writestr("root/source.txt", "content")
    with zipfile.ZipFile(buffer) as archive:
        _, members = inspect_members(archive)
        extract(archive, members, tmp_path, tmp_path / "output")
    assert not (tmp_path / "output/root/link").exists()
    assert (tmp_path / "output/root/source.txt").read_text() == "content"
