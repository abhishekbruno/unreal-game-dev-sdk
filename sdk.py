"""Build and validate skill-only Antigravity packages from the SDK registry."""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IDENTIFIER = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def registry(name):
    return json.loads((ROOT / "registry" / f"{name}.json").read_text(encoding="utf-8"))


def safe_child(root, relative):
    item = Path(relative)
    if item.anchor or ".." in item.parts or any(":" in part for part in item.parts):
        raise ValueError(f"Invalid relative path: {relative}")
    target = (root / item).resolve()
    if not target.is_relative_to(root.resolve()) or target == root.resolve():
        raise ValueError(f"Path escapes source root: {relative}")
    return target


def stage(destination):
    skills = {}
    for row in registry("skills"):
        name = row["name"]
        if not IDENTIFIER.fullmatch(name) or name in skills:
            raise ValueError(f"Invalid or duplicate skill: {name}")
        path = safe_child(ROOT / "skills", Path(row["path"]).relative_to("skills"))
        if path != ROOT / "skills" / name / "SKILL.md":
            raise ValueError(f"Noncanonical skill path: {name}")
        source = path.read_text(encoding="utf-8")
        if not source.startswith(f"---\nname: {name}\ndescription: ") or "\n---\n" not in source:
            raise ValueError(f"Invalid skill metadata: {name}")
        skills[name] = path

    assigned = set()
    names = set()
    for row in registry("plugins"):
        name = row["name"]
        if not IDENTIFIER.fullmatch(name) or name in names:
            raise ValueError(f"Invalid or duplicate plugin: {name}")
        names.add(name)
        source = safe_child(ROOT / "plugins", Path(name) / "plugin.json")
        if json.loads(source.read_text(encoding="utf-8"))["name"] != name:
            raise ValueError(f"Manifest name mismatch: {name}")
        target = destination / name
        target.mkdir()
        shutil.copyfile(source, target / "plugin.json")
        for skill in row["skills"]:
            if skill not in skills or skill in assigned:
                raise ValueError(f"Unknown or repeated plugin skill: {skill}")
            assigned.add(skill)
            folder = target / "skills" / skill
            folder.mkdir(parents=True)
            shutil.copyfile(skills[skill], folder / "SKILL.md")

    if assigned != set(skills):
        raise ValueError("A skill lacks a package assignment")
    mappings = registry("tool-mappings")["live_mappings"]
    mapping_ids = {row["id"] for row in mappings}
    if len(mapping_ids) != len(mappings):
        raise ValueError("Duplicate tool mapping identifiers")
    seen = set()
    for item in registry("capabilities"):
        key = item["id"]
        if not IDENTIFIER.fullmatch(key) or key in seen or item["skill"] not in skills:
            raise ValueError(f"Invalid capability or skill mapping: {key}")
        seen.add(key)
        required = set(item["required_mcp_tools"])
        optional = set(item["optional_mcp_tools"])
        missing = (required | optional) - mapping_ids
        if missing:
            raise ValueError(f"Unknown tool mapping for {key}: {sorted(missing)}")
        if item["status"] == "LIVE_VERIFIED" and not item["test_evidence"]:
            raise ValueError(f"Missing live evidence: {key}")
    return sorted(names)


def native_validate(agy, destination, names):
    for name in names:
        subprocess.run([agy, "plugin", "validate", str(destination / name), "--strict"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["list", "validate", "build", "audit"])
    parser.add_argument("--agy", help="Path to the Antigravity executable for strict native validation")
    parser.add_argument("--output", type=Path, help="New directory for built bundles")
    args = parser.parse_args()
    if args.command == "audit":
        for module in ("scripts.audit_upstream", "scripts.generate_arc02_reports", "scripts.inventory_components"):
            subprocess.run([sys.executable, "-m", module], cwd=ROOT, check=True)
        return
    with tempfile.TemporaryDirectory() as temp:
        staging = Path(temp)
        names = stage(staging)
        if args.agy:
            native_validate(args.agy, staging, names)
        if args.command == "build":
            if args.output is None or args.output.exists():
                parser.error("build requires --output pointing to a new directory")
            shutil.copytree(staging, args.output)
        print("\n".join(names))


if __name__ == "__main__":
    main()
