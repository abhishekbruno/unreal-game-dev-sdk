"""Audit all collected upstream repositories under upstream/ for ARC 02."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from collections import Counter

SDK_ROOT = pathlib.Path(__file__).resolve().parents[1]
UPSTREAM = SDK_ROOT / "upstream"
SOURCES = json.loads((SDK_ROOT / "registry" / "upstream-sources.json").read_text(encoding="utf-8"))

CAT_MAP = {
    "01_unreal_skills": "unreal-skills",
    "02_general_game_skills": "general-game-skills",
    "03_studio_workflows": "studio-workflows",
    "04_blender": "blender-skills",
    "05_mcp_and_editor_plugins": "mcp-and-editor-plugins",
    "06_general_skill_reference": "general-skill-references",
}

PAID_PAT = re.compile(
    r"\b(OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY|MESHY_API_KEY|TRIPO_API_KEY|"
    r"ELEVENLABS_API_KEY|REPLICATE_API_TOKEN|STABILITY_API_KEY|api\.openai\.com|"
    r"api\.anthropic\.com|api\.meshy\.ai|api\.tripo3d\.ai|api\.elevenlabs\.io)\b",
    re.I,
)
SEC_PAT = re.compile(
    r"(curl\s+[^|\r\n]*\|\s*(?:sh|bash)|wget\s+[^|\r\n]*\|\s*(?:sh|bash)|"
    r"rm\s+-rf\s+/|shell\s*=\s*True|0\.0\.0\.0|\beval\s*\(|\bexec\s*\(|"
    r"subprocess\.Popen|os\.system\()",
    re.I,
)
UNIX_ONLY_PAT = re.compile(r"(#!\s*/bin/(?:ba)?sh|/usr/bin/|osascript|pbcopy|brew\s+install)", re.I)


def detect_license(files: list[pathlib.Path], rdir: pathlib.Path) -> tuple[str, list[str]]:
    licenses = [
        p
        for p in files
        if re.match(r"^(licen[cs]e|copying|notice)([.-].*)?$", p.name, re.I)
    ]
    rel_paths = [p.relative_to(rdir).as_posix() for p in licenses]
    if not licenses:
        # Check package.json or pyproject.toml or plugin.json
        for mf in ("package.json", "pyproject.toml", ".claude-plugin/plugin.json"):
            mp = rdir / mf
            if mp.is_file():
                txt = mp.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r'"license"\s*:\s*"([^"]+)"', txt)
                if m:
                    return f"Declared({m.group(1)})", rel_paths
        return "MISSING", []
    detected = []
    for lf in licenses:
        txt = lf.read_text(encoding="utf-8", errors="ignore")[:3000]
        if "MIT License" in txt or "Permission is hereby granted, free of charge" in txt:
            detected.append("MIT")
        elif "Apache License" in txt:
            detected.append("Apache-2.0")
        elif "GNU AFFERO" in txt:
            detected.append("AGPL-3.0")
        elif "GNU GENERAL PUBLIC LICENSE" in txt or "GPL" in txt:
            detected.append("GPL")
        elif "BSD" in txt or "Redistribution and use in source and binary forms" in txt:
            detected.append("BSD")
        elif "ISC License" in txt:
            detected.append("ISC")
        elif "Creative Commons" in txt or "CC-BY" in txt or "CC0" in txt:
            detected.append("CC")
        elif "Unlicense" in txt:
            detected.append("Unlicense")
        else:
            detected.append(f"Custom({lf.name})")
    return ", ".join(dict.fromkeys(detected)), rel_paths


def parse_frontmatter(text: str) -> tuple[str, str]:
    fm = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not fm:
        return "", ""
    block = fm.group(1)
    name = ""
    desc = ""
    nm = re.search(r"^name:\s*(.+)$", block, re.M)
    if nm:
        name = nm.group(1).strip().strip("\"'")
    dm = re.search(r"^description:\s*(.+)$", block, re.M)
    if dm:
        val = dm.group(1).strip()
        if val in (">-", "|", ">", "|-"):
            # grab indented lines after description:
            lines = block[dm.end() :].splitlines()
            parts = []
            for ln in lines:
                if ln.startswith(("  ", "\t")):
                    parts.append(ln.strip())
                elif ln.strip() == "":
                    continue
                else:
                    break
            desc = " ".join(parts)
        else:
            desc = val.strip("\"'")
    return name, desc


def main() -> None:
    repo_summaries = []
    all_skills = []
    all_plugins = []
    all_agents = []
    all_scripts = []

    for entry in SOURCES["repositories"]:
        repo = entry["repo"]
        cat = CAT_MAP[entry["category"]]
        if entry.get("status") != "downloaded":
            repo_summaries.append(
                {
                    "repo": repo,
                    "url": entry["url"],
                    "category": cat,
                    "status": "unavailable",
                    "error": entry.get("error", "unknown"),
                }
            )
            continue

        rdir = UPSTREAM / cat / repo.replace("/", "__")
        if not rdir.is_dir():
            raise FileNotFoundError(f"Missing snapshot: {repo}")
        files = sorted(p for p in rdir.rglob("*") if p.is_file())
        skills = [p for p in files if p.name.lower() == "skill.md"]
        uplugins = [p for p in files if p.suffix.lower() == ".uplugin"]
        plugin_jsons = [
            p
            for p in files
            if p.name in ("plugin.json", "marketplace.json", "gemini-extension.json", "extension.json")
        ]
        mcp_configs = [p for p in files if p.name in (".mcp.json", "mcp.json", "mcp_config.json")]
        hooks = [
            p
            for p in files
            if ("hook" in p.name.lower() or "hooks" in [pt.lower() for pt in p.parts])
            and p.suffix.lower() in (".json", ".sh", ".ps1", ".py", ".js")
        ]
        agents = [
            p
            for p in files
            if {"agent", "agents"}.intersection(part.lower() for part in p.relative_to(rdir).parts[:-1]) and p.name.lower() != "skill.md" and p.suffix.lower() == ".md"
        ]
        rules = [
            p
            for p in files
            if p.name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules")
            or p.suffix.lower() == ".mdc"
        ]
        scripts = [
            p for p in files if p.suffix.lower() in (".py", ".sh", ".ps1", ".bat", ".js", ".ts")
        ]
        templates = [
            p
            for p in files
            if any(k in p.as_posix().lower() for k in ("template", "scaffold", "starter"))
        ]
        deps_files = [
            p.relative_to(rdir).as_posix()
            for p in files
            if p.name in ("requirements.txt", "pyproject.toml", "package.json", "Cargo.toml")
        ]

        lic_str, lic_paths = detect_license(files, rdir)

        paid_hits = []
        sec_hits = []
        unix_hits = []
        for f in files:
            if f.suffix.lower() in (
                ".md",
                ".py",
                ".ts",
                ".js",
                ".sh",
                ".ps1",
                ".bat",
                ".json",
                ".yaml",
                ".yml",
                ".toml",
                ".txt",
                ".cpp",
                ".h",
                ".cs",
            ):
                if f.stat().st_size > 1_000_000:
                    continue
                txt = f.read_text(encoding="utf-8", errors="ignore")
                rel = f.relative_to(rdir).as_posix()
                for m in PAID_PAT.findall(txt):
                    paid_hits.append({"file": rel, "match": m})
                for m in SEC_PAT.findall(txt):
                    sec_hits.append({"file": rel, "match": m.strip()})
                if f.suffix.lower() in (".sh", ".py", ".md"):
                    for m in UNIX_ONLY_PAT.findall(txt):
                        unix_hits.append({"file": rel, "match": m.strip()})

        for sm in skills:
            stxt = sm.read_text(encoding="utf-8", errors="ignore")
            sname, sdesc = parse_frontmatter(stxt)
            if not sname:
                sname = sm.parent.name
            has_refs = (sm.parent / "references").is_dir()
            has_scripts = (sm.parent / "scripts").is_dir()
            has_assets = (sm.parent / "assets").is_dir()
            skill_paid = bool(PAID_PAT.search(stxt))
            skill_sec = SEC_PAT.findall(stxt)
            all_skills.append(
                {
                    "repo": repo,
                    "category": cat,
                    "license": lic_str,
                    "path": sm.relative_to(rdir).as_posix(),
                    "folder": sm.parent.name,
                    "name": sname,
                    "description": sdesc[:200],
                    "lines": len(stxt.splitlines()),
                    "bytes": sm.stat().st_size,
                    "sha256": hashlib.sha256(sm.read_bytes()).hexdigest(),
                    "has_refs": has_refs,
                    "has_scripts": has_scripts,
                    "has_assets": has_assets,
                    "paid_mention": skill_paid,
                    "sec_matches": [m.strip() for m in skill_sec],
                }
            )

        for pj in plugin_jsons:
            all_plugins.append(
                {
                    "repo": repo,
                    "category": cat,
                    "type": "ai_plugin_manifest",
                    "path": pj.relative_to(rdir).as_posix(),
                    "license": lic_str,
                }
            )
        for up in uplugins:
            all_plugins.append(
                {
                    "repo": repo,
                    "category": cat,
                    "type": "unreal_uplugin",
                    "path": up.relative_to(rdir).as_posix(),
                    "license": lic_str,
                }
            )
        for ag in agents:
            all_agents.append(
                {
                    "repo": repo,
                    "category": cat,
                    "path": ag.relative_to(rdir).as_posix(),
                }
            )
        for sc in scripts:
            all_scripts.append(
                {
                    "repo": repo,
                    "category": cat,
                    "ext": sc.suffix.lower(),
                    "path": sc.relative_to(rdir).as_posix(),
                }
            )

        repo_summaries.append(
            {
                "repo": repo,
                "url": entry["url"],
                "category": cat,
                "commit_sha": entry["commit_sha"],
                "sha256": entry["sha256"],
                "status": "downloaded",
                "files": len(files),
                "skills_count": len(skills),
                "agents_count": len(agents),
                "uplugins_count": len(uplugins),
                "plugin_jsons_count": len(plugin_jsons),
                "mcp_configs_count": len(mcp_configs),
                "hooks_count": len(hooks),
                "rules_count": len(rules),
                "scripts_count": len(scripts),
                "templates_count": len(templates),
                "deps_files": deps_files,
                "license": lic_str,
                "license_paths": lic_paths,
                "paid_hits_count": len(paid_hits),
                "paid_samples": paid_hits[:10],
                "sec_hits_count": len(sec_hits),
                "sec_samples": sec_hits[:10],
                "unix_hits_count": len(unix_hits),
                "plugin_paths": [p.relative_to(rdir).as_posix() for p in plugin_jsons + uplugins],
                "mcp_paths": [p.relative_to(rdir).as_posix() for p in mcp_configs],
                "hook_paths": [p.relative_to(rdir).as_posix() for p in hooks],
                "rule_paths": [p.relative_to(rdir).as_posix() for p in rules],
            }
        )

    out = {
        "repo_summaries": repo_summaries,
        "total_skills": len(all_skills),
        "total_plugins": len(all_plugins),
        "total_agents": len(all_agents),
        "total_scripts": len(all_scripts),
        "skills": all_skills,
        "plugins": all_plugins,
        "agents": all_agents,
        "scripts_ext_counts": dict(Counter(s["ext"] for s in all_scripts)),
    }
    audit_path = SDK_ROOT / "reports" / "_audit_raw.json"
    audit_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Repos: {len(repo_summaries)} | Skills: {len(all_skills)} | Plugins: {len(all_plugins)} | Agents: {len(all_agents)} | Scripts: {len(all_scripts)}")
    for s in repo_summaries:
        if s["status"] != "downloaded":
            print(f"UNAVAILABLE {s['repo']}: {s['error']}")
        else:
            print(
                f"{s['repo']:50} cat={s['category']:24} files={s['files']:4} "
                f"sk={s['skills_count']:3} ag={s['agents_count']:2} pl={s['plugin_jsons_count']+s['uplugins_count']:2} "
                f"mcp={s['mcp_configs_count']:1} sc={s['scripts_count']:3} lic={s['license']:12} "
                f"paid={s['paid_hits_count']:2} sec={s['sec_hits_count']:3}"
            )


if __name__ == "__main__":
    main()
