"""Stage local Unreal Third Person template assets in the disposable SDK project."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"


def inventory(engine):
    templates = engine / "Templates"
    entries = []
    template = templates / "TP_ThirdPersonBP/Content/ThirdPerson"
    for file in sorted((template / "Blueprints").glob("*.uasset")):
        entries.append((file, Path("ThirdPerson/Blueprints") / file.name))
    names = {source.stem for source, _ in entries}
    if not {"BP_ThirdPersonCharacter", "BP_ThirdPersonGameMode",
            "BP_ThirdPersonPlayerController"} <= names:
        raise ValueError("Third Person template is missing a required player Blueprint")
    for name in ("Input", "Characters", "LevelPrototyping"):
        pack = templates / "TemplateResources/High" / name
        manifest = json.loads((pack / "FeaturePack/manifest.json").read_text(encoding="utf-8-sig"))
        destination = manifest["AdditionalFiles"]["DestinationFilesFolder"]
        if destination != name:
            raise ValueError(f"Unexpected content mount for {name}")
        source = pack / "Content"
        files = sorted(source.rglob("*.uasset"))
        if not files:
            raise ValueError(f"Missing shared template pack: {name}")
        entries.extend((file, Path(name) / file.relative_to(source)) for file in files)
    return entries


def stage(project, entries):
    command = """Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ForEach-Object CommandLine"""
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                            capture_output=True, text=True, timeout=15, check=True)
    if str(project).casefold() in result.stdout.casefold():
        raise ValueError("Close the disposable editor before staging template assets")
    root = project.parent / "Content"
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Disposable content directory is missing or redirected")
    planned = []
    for origin, relative in entries:
        target = root / relative
        if not target.resolve().is_relative_to(root) or target.resolve() != target:
            raise ValueError("Unsafe template target path")
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite {relative}")
        planned.append((origin, target))
    for origin, target in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        with origin.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--stage", action="store_true")
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The SDK certification project must not be redirected")
    entries = inventory(args.engine.resolve(strict=True))
    if args.stage:
        stage(project, entries)
    print(json.dumps({"files": len(entries), "staged": args.stage}))


if __name__ == "__main__":
    main()
