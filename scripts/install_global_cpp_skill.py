"""Install the reviewed global C++ skill without replacing existing folders."""
import argparse
from pathlib import Path
import shutil
import tempfile

SOURCE = Path(__file__).resolve().parents[1] / "global-skills/unreal-engine-cpp-pro"
ROOT = Path.home() / ".gemini/config/skills"


def install(root):
    target = root / SOURCE.name
    if root.resolve() != root or target.resolve() != target:
        raise ValueError("Redirected Antigravity skill directory")
    if target.exists():
        if target.is_dir() and all((target / name).is_file() and
                (target / name).read_bytes() == (SOURCE / name).read_bytes()
                for name in ("SKILL.md", "LICENSE")):
            return "already installed"
        raise FileExistsError("Existing global skill preserved")
    root.mkdir(parents=True, exist_ok=True)
    # The temporary folder has no SKILL.md at discovery depth.
    with tempfile.TemporaryDirectory(prefix=".sdk-stage-", dir=root) as temporary:
        staged = Path(temporary) / SOURCE.name
        shutil.copytree(SOURCE, staged)
        staged.rename(target)
    if any((target / name).read_bytes() != (SOURCE / name).read_bytes()
           for name in ("SKILL.md", "LICENSE")):
        raise ValueError("Installed skill failed verification")
    return "installed and verified"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", required=True)
    parser.parse_args()
    print(install(ROOT))
