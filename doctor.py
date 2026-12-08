"""Report SDK prerequisites without changing project or global configuration."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--agy", type=Path, default=Path.home() / ".gemini/bin/agy.exe")
    args = parser.parse_args()
    result = {"python": sys.version.split()[0], "git_available": bool(shutil.which("git"))}
    result["optional_apps_on_path"] = {
        name: bool(shutil.which(name)) for name in ("blender", "maya", "mayapy")
    }
    if args.agy.is_file():
        version = subprocess.run([str(args.agy), "--version"], capture_output=True,
                                 text=True, timeout=15, check=True)
        result["antigravity_cli"] = version.stdout.strip()
        plugins = subprocess.run([str(args.agy), "plugin", "list", "--json"], capture_output=True,
                                 text=True, timeout=15, check=True)
        matches = [p for p in json.loads(plugins.stdout)
                   if p["name"] == "unreal-antigravity-bridge"]
        result["bridge_enabled"] = len(matches) == 1 and matches[0]["enabled"]
    else:
        result["antigravity_cli"] = None
        result["bridge_enabled"] = False
    if args.engine:
        build = args.engine / "Engine/Build/Build.version"
        if not build.is_file():
            parser.error("--engine must identify an installed Unreal Engine root")
        version = json.loads(build.read_text(encoding="utf-8-sig"))
        result["unreal_version"] = ".".join(
            str(version[key]) for key in ("MajorVersion", "MinorVersion", "PatchVersion")
        )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
