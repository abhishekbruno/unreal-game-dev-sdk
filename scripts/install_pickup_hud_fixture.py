"""Install the compiled pickup HUD plugin in the closed SDK certification project."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / ".local/SdkCertification/SdkCertification.uproject"
NAME = "SDKPickupHUD"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--editor-build", action="store_true", help="Use the completed editor portion of BuildPlugin")
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    project = PROJECT.resolve(strict=True)
    if project != PROJECT:
        parser.error("The disposable project path must not be redirected")

    command = """Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ForEach-Object CommandLine"""
    editors = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command],
                             capture_output=True, text=True, check=True, timeout=15)
    if str(project).casefold() in editors.stdout.casefold():
        parser.error("Close the disposable editor before installing the runtime plugin")

    package = ROOT / ".local/Build" / NAME
    if args.editor_build:
        package = package / "HostProject/Plugins" / NAME
    binary = package / "Binaries/Win64"
    manifest = json.loads((binary / "UnrealEditor.modules").read_text(encoding="utf-8-sig"))
    engine_manifest = args.engine / "Engine/Binaries/Win64/UnrealEditor.modules"
    engine_id = json.loads(engine_manifest.read_text(encoding="utf-8-sig"))["BuildId"]
    module = manifest["Modules"][NAME]
    if manifest["BuildId"] != engine_id or Path(module).name != module or not (binary / module).is_file():
        parser.error("The packaged module does not match this Unreal Editor build")

    dest = project.parent / "Plugins" / NAME
    if dest.resolve() != dest or (dest.exists() != args.update):
        parser.error("Existing or redirected runtime plugin preserved; use --update for an installed fixture")
    raw = project.read_bytes()
    doc = json.loads(raw.decode("utf-8-sig"))
    plugins = doc.setdefault("Plugins", [])
    existing = [row for row in plugins if row.get("Name") == NAME]
    if args.update:
        if len(existing) != 1 or existing[0].get("Enabled") is not True or not (dest / (NAME + ".uplugin")).is_file():
            parser.error("The installed fixture did not match the registered local plugin")
    else:
        if existing:
            parser.error("Project already declares the plugin")
        plugins.append({"Name": NAME, "Enabled": True})
    if project.read_bytes() != raw:
        parser.error("Project configuration changed during preflight")
    with tempfile.NamedTemporaryFile(prefix="SdkCertification-pre-pickup-hud-", suffix=".bak",
                                     dir=ROOT / ".local", delete=False) as backup:
        backup.write(raw)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".sdk-stage-") as folder:
        ready = Path(folder) / NAME
        (ready / "Binaries/Win64").mkdir(parents=True)
        for file in (binary / module, binary / "UnrealEditor.modules"):
            shutil.copy2(file, ready / "Binaries/Win64" / file.name)
        shutil.copy2(package / (NAME + ".uplugin"), ready / (NAME + ".uplugin"))
        old = None
        if args.update:
            backup_folder = Path(tempfile.mkdtemp(prefix="pickup-hud-backup-", dir=ROOT / ".local"))
            old = backup_folder / NAME
            dest.rename(old)
        try:
            ready.rename(dest)
        except OSError:
            if old is not None:
                old.rename(dest)
            raise
    updated = json.dumps(doc, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(dir=project.parent, delete=False) as staged_config:
        staged_config.write(updated.encode("utf-8"))
    Path(staged_config.name).replace(project)
    if not (dest / "Binaries/Win64" / module).is_file() or not any(
        row.get("Name") == NAME and row.get("Enabled")
        for row in json.loads(project.read_text())["Plugins"]
    ):
        raise RuntimeError("Fixture installation failed readback")
    print("Installed and enabled SDKPickupHUD in SdkCertification")


if __name__ == "__main__":
    main()
