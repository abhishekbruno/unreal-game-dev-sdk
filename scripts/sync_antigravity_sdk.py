"""Synchronize the canonical SDK through the supported Antigravity plugin installer."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "unreal-sdk-specialists"
MASTER_NAME = "unreal-game-development-sdk"


def run(*args):
    completed = subprocess.run(
        args, cwd=ROOT, text=True, encoding="utf-8", capture_output=True, check=True
    )
    return completed.stdout


def sdk_command(*args):
    exe = ROOT / "target/release/uesdk.exe"
    return run(str(exe), "--sdk-root", str(ROOT), *args)


def installed_plugin():
    return next(
        (item for item in json.loads(run("agy", "plugin", "list", "--json"))
         if item["name"] == PLUGIN_NAME),
        None,
    )


def digest_tree(folder):
    return {
        file.relative_to(folder).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in sorted(folder.rglob("*"))
        if file.is_file() and not file.name.startswith(".unreal-sdk-v2-")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "sync", "status", "rollback"))
    parser.add_argument("--receipt", type=Path, help="Previous sync receipt for rollback")
    args = parser.parse_args()
    existing = installed_plugin()
    if args.action == "status":
        print(json.dumps(existing, indent=2))
        return

    local = ROOT / ".local" / "antigravity-sdk-releases"
    local.mkdir(parents=True, exist_ok=True)
    if args.action == "rollback":
        if not args.receipt:
            parser.error("rollback requires --receipt")
        receipt = args.receipt.resolve()
        if not receipt.is_relative_to(local.resolve()):
            parser.error("receipt must be within the canonical SDK release backups")
        backup = receipt.parent / "previous-plugin"
        if not backup.is_dir():
            parser.error("previous plugin backup is unavailable")
        run("agy", "plugin", "install", str(backup))
        print(json.dumps(installed_plugin(), indent=2))
        return

    registry = json.loads((ROOT / "registry/skills-v2.json").read_text(encoding="utf-8"))
    expected = {item["name"] for item in registry}
    commit = run("git", "rev-parse", "HEAD").strip()
    previous = (
        {entry if isinstance(entry, str) else entry["name"] for entry in existing["skills"]}
        if existing else set()
    )
    if args.action == "preview":
        print(json.dumps({
            "commit": commit, "total": len(expected), "new": len(expected - previous),
            "existing": len(expected & previous), "retired": sorted(previous - expected)
        }, indent=2))
        return

    if run("git", "status", "--porcelain").strip():
        parser.error("sync requires a clean verified release checkout")
    remote = run("git", "ls-remote", "origin", "refs/heads/main").split()
    if not remote or remote[0] != commit:
        parser.error("checkout does not match the verified remote release")

    release = Path(tempfile.mkdtemp(prefix=f"{commit[:12]}-", dir=local))
    stage = release / "plugin"
    stage.mkdir()
    config = json.loads(
        (ROOT / "antigravity/plugins/unreal-game-development-sdk/plugin.json")
        .read_text(encoding="utf-8")
    )
    config.update(name=PLUGIN_NAME, displayName="Unreal SDK Specialist Skills")
    (stage / "plugin.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    sdk_command("install", "--workspace", str(release))
    shutil.copytree(
        release / ".agents/skills", stage / "skills",
        ignore=shutil.ignore_patterns(".unreal-sdk-v2-*"),
    )
    source_digests = digest_tree(stage / "skills")
    validation = json.loads(run("agy", "plugin", "validate", str(stage), "--json"))
    if validation["components"]["skills"] != len(expected):
        raise RuntimeError("Antigravity loader inventory differs from the SDK registry")

    if existing:
        old_path = Path(existing["path"])
        saved_manifest = json.loads((old_path / "plugin.json").read_text(encoding="utf-8"))
        if saved_manifest.get("name") != PLUGIN_NAME:
            raise RuntimeError("existing plugin manifest does not match the SDK identity")
        shutil.copytree(old_path, release / "previous-plugin")
    master = Path.home() / ".gemini/config/skills" / MASTER_NAME
    if master.is_dir():
        shutil.copytree(master, release / "previous-master")
    sdk_command("install", "--global")
    run("agy", "plugin", "install", str(stage))
    current = installed_plugin()
    if not current or not current["enabled"]:
        raise RuntimeError("Antigravity did not enable the SDK specialists plugin")
    names = {entry if isinstance(entry, str) else entry["name"] for entry in current["skills"]}
    if names != expected or digest_tree(Path(current["path"]) / "skills") != source_digests:
        raise RuntimeError("installed specialist files differ from the release")
    master_source = ROOT / "antigravity/skills" / MASTER_NAME / "SKILL.md"
    if (master / "SKILL.md").read_bytes() != master_source.read_bytes():
        raise RuntimeError("installed master skill differs from the release")
    receipt = {
        "commit": commit, "previous_version": existing["version"] if existing else None,
        "version": current["version"], "plugin_path": current["path"],
        "master_path": str(master), "new_skills": len(expected - previous),
        "existing_skills": len(expected & previous), "discovered_skills": sorted(names),
        "file_sha256": source_digests,
    }
    (release / "receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in receipt.items()
                      if key not in ("file_sha256", "discovered_skills")}, indent=2))
    print(f"Receipt: {release / 'receipt.json'}")


if __name__ == "__main__":
    main()
