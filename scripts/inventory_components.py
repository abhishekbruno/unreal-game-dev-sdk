"""Inventory upstream snapshot paths without running or importing upstream code."""

import json
from collections import Counter
from pathlib import Path, PurePosixPath

from scripts.audit_upstream import CAT_MAP, SDK_ROOT, SOURCES, UPSTREAM


def classify(relative: str) -> set[str]:
    path = PurePosixPath(relative.lower())
    name, suffix = path.name, path.suffix
    folders = set(path.parts[:-1])
    tags = set()
    for tag, extensions in {
        "PYTHON": {".py"}, "SHELL": {".sh", ".bat", ".cmd"},
        "POWERSHELL": {".ps1", ".psm1"}, "JS_TS": {".js", ".ts", ".mjs", ".cjs", ".jsx", ".tsx"},
        "CPP": {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".inl"},
        "UNREAL_PLUGIN": {".uplugin"},
        "ASSET": {".uasset", ".umap", ".blend", ".fbx", ".glb", ".gltf", ".png", ".jpg", ".wav", ".tga", ".exr"},
    }.items():
        if suffix in extensions:
            tags.add(tag)
    if name == "skill.md":
        tags.add("SKILL")
    elif {"agent", "agents"} & folders and suffix == ".md":
        tags.add("AGENT")
    if name in {"plugin.json", "marketplace.json", "gemini-extension.json", "extension.json"}:
        tags.add("PLUGIN_MANIFEST")
    if name in {".mcp.json", "mcp.json", "mcp_config.json", "mcp-config.json"}:
        tags.add("MCP_CONFIGURATION")
    if name in {"agents.md", "claude.md", "gemini.md", ".cursorrules"} or suffix == ".mdc" or "rules" in folders:
        tags.add("RULE")
    if "hooks" in folders or name in {"hook.json", "hooks.json"}:
        tags.add("HOOK")
    if {"template", "templates", "scaffold", "starter"} & folders:
        tags.add("TEMPLATE")
    if {"reference", "references", "docs"} & folders or name.startswith("readme"):
        tags.add("REFERENCE")
    if path.stem in {"license", "licence", "copying", "notice"} or name in {"license", "licence", "copying", "notice"}:
        tags.add("LICENSE")
    if name in {"package.json", "package-lock.json", "pyproject.toml", "requirements.txt", "cargo.toml", "uv.lock", "go.mod"}:
        tags.add("DEPENDENCY")
    if any("blender" in part or "rigify" in part for part in path.parts) or suffix == ".blend":
        tags.add("BLENDER")
    if any("maya" in part or "artv2" in part for part in path.parts) or suffix in {".ma", ".mb", ".mel"}:
        tags.add("MAYA")
    return tags or {"OTHER"}


def disposition(tags: set[str], license_indicator: str) -> str:
    if license_indicator not in {"MIT", "Apache-2.0"}:
        return "LICENSE_RESTRICTED"
    if tags & {"MCP_CONFIGURATION", "HOOK", "SHELL", "POWERSHELL", "PYTHON", "JS_TS", "CPP", "UNREAL_PLUGIN"}:
        return "SECURITY_QUARANTINED"
    if tags & {"SKILL", "AGENT", "PLUGIN_MANIFEST", "TEMPLATE", "BLENDER", "MAYA"}:
        return "ADAPTATION_REQUIRED"
    return "REFERENCE_ONLY"


def main() -> None:
    reports = SDK_ROOT / "reports"
    raw = json.loads((reports / "_audit_raw.json").read_text(encoding="utf-8"))
    evidence = {row["repo"]: row for row in raw["repo_summaries"]}
    rows = []
    for entry in SOURCES["repositories"]:
        if entry["status"] != "downloaded":
            continue
        repo = entry["repo"]
        root = UPSTREAM / CAT_MAP[entry["category"]] / repo.replace("/", "__")
        files = sorted(p for p in root.rglob("*") if p.is_file())
        audit = evidence[repo]
        if not root.is_dir() or not files or len(files) != audit["files"]:
            raise ValueError(f"Snapshot count changed since audit: {repo}")
        for path in files:
            relative = path.relative_to(root).as_posix()
            tags = classify(relative)
            rows.append({"repo": repo, "path": relative, "categories": sorted(tags),
                         "disposition": disposition(tags, audit["license"])})
    local = reports / "local"
    local.mkdir(exist_ok=True)
    with (local / "component-inventory.jsonl").open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(row) + "\n")

    counts = Counter(tag for row in rows for tag in row["categories"])
    statuses = Counter(row["disposition"] for row in rows)
    lines = ["# Component inventory", "", f"Indexed {len(rows):,} files from recovered snapshots.",
             "Categories can overlap. Dispositions are provisional and approve no component for execution or redistribution.",
             "", "## Categories", "", "| Category | Files |", "| --- | ---: |"]
    lines.extend(f"| {key} | {count:,} |" for key, count in sorted(counts.items()))
    lines.extend(["", "## Dispositions", "", "| Disposition | Files |", "| --- | ---: |"])
    lines.extend(f"| {key} | {count:,} |" for key, count in sorted(statuses.items()))
    lines.extend(["", "Regenerate the local file-level inventory after the ARC 02 scan with",
                  "`python -m scripts.inventory_components`.",
                  "", "Paid-service and security-signal counts are reported in [Security audit](SECURITY_AUDIT.md)."])
    (reports / "COMPONENT_INVENTORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Indexed {len(rows)} files")


if __name__ == "__main__":
    main()
