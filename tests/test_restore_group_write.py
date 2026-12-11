import importlib.util
import io
import os
import stat
from pathlib import Path

import pytest

HELPER_PATH = Path("roles/rollback_deployment/files/restore_group_write.py")


@pytest.fixture
def helper():
    spec = importlib.util.spec_from_file_location("restore_group_write", HELPER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mode(path: Path) -> int:
    return stat.S_IMODE(os.lstat(path).st_mode)


def run_helper(helper, monkeypatch, ioc_dir: Path, paths: list[str]):
    monkeypatch.setattr("sys.argv", ["restore_group_write.py", str(ioc_dir)])
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(paths)))
    assert helper.main() == 0


def test_restores_group_write_without_following_symlinks(helper, monkeypatch, tmp_path):
    ioc = tmp_path / "ioc"
    outside = tmp_path / "outside"
    (ioc / "db" / "new").mkdir(parents=True)
    outside.mkdir()

    regular = ioc / "st.cmd"
    regular.write_text("x")
    nested = ioc / "db" / "new" / "a.db"
    nested.write_text("x")
    target_file = outside / "target"
    target_file.write_text("x")
    target_in_dir = outside / "b.db"
    target_in_dir.write_text("x")
    for p in (regular, nested, target_file, target_in_dir):
        p.chmod(0o644)
    for d in (ioc / "db", ioc / "db" / "new", outside):
        d.chmod(0o755)

    (ioc / "link").symlink_to(target_file)
    (ioc / "linkdir").symlink_to(outside, target_is_directory=True)
    (ioc / "dangling").symlink_to(tmp_path / "missing")

    run_helper(
        helper,
        monkeypatch,
        ioc,
        [
            "st.cmd",
            "db/new/a.db",
            "link",
            "linkdir/b.db",
            "dangling",
            "does/not/exist",
            "../outside/target",
        ],
    )

    assert mode(regular) == 0o664
    assert mode(nested) == 0o664
    assert mode(ioc / "db") == 0o775
    assert mode(ioc / "db" / "new") == 0o775
    assert mode(target_file) == 0o644
    assert mode(target_in_dir) == 0o644
    assert mode(outside) == 0o755
