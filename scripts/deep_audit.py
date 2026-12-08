"""Deep audit of agents, missing-license READMEs, security/paid hits, and skill classification."""

from __future__ import annotations

import json
import pathlib
import re

SDK = pathlib.Path(__file__).resolve().parents[1]
RAW = json.loads((SDK / "reports" / "_audit_raw.json").read_text(encoding="utf-8"))

print("=== REPO AUDIT SUMMARY ===")
for r in RAW["repo_summaries"]:
    if r["status"] != "downloaded":
        print(f"UNAVAILABLE: {r['repo']} -> {r['error']}")
        continue
    paid_m = list(dict.fromkeys(x["match"] for x in r["paid_samples"]))
    sec_m = list(dict.fromkeys(x["match"] for x in r["sec_samples"]))
    print(
        f"{r['repo']}: lic={r['license']} | skills={r['skills_count']} | "
        f"paid={r['paid_hits_count']} {paid_m[:4]} | sec={r['sec_hits_count']} {sec_m[:4]} | unix={r['unix_hits_count']}"
    )
    if r["plugin_paths"] or r["mcp_paths"] or r["hook_paths"] or r["rule_paths"]:
        print(f"   plugins={r['plugin_paths'][:6]} mcp={r['mcp_paths']} hooks={r['hook_paths'][:4]} rules={r['rule_paths'][:6]}")

print("\n=== CHECK MISSING-LICENSE REPOS FOR INLINE LICENSE DECLARATIONS ===")
for rel in [
    "unreal-skills/kevinpbuckley__unreal-engine-skills",
    "unreal-skills/edemaistre__unreal-expert-skills",
    "mcp-and-editor-plugins/SunGrow__ue-blueprint-extractor",
]:
    rdir = SDK / "upstream" / rel
    found = []
    for f in rdir.rglob("*"):
        if f.is_file() and f.name.lower() in ("readme.md", "pyproject.toml", "package.json") or f.suffix.lower() == ".uplugin":
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"\blicense\b|\bmit\b|\bapache\b|\bgpl\b|\ball rights reserved\b", txt, re.I):
                lines = [ln.strip() for ln in txt.splitlines() if re.search(r"licen[cs]e|mit|apache|gpl|copyright", ln, re.I)]
                found.append((f.relative_to(rdir).as_posix(), lines[:3]))
    print(rel, "->", found[:4])

print("\n=== CHECK AGENTS IN UPSTREAM ===")
agent_files = []
for p in sorted((SDK / "upstream").rglob("*.md")):
    parts = [x.lower() for x in p.parts]
    if any("agents" == x or x == ".claude" for x in parts) and p.name.lower() != "skill.md":
        if "openai__skills" in parts:
            continue
        agent_files.append(p.relative_to(SDK / "upstream").as_posix())
print(f"Total non-SKILL agent/claude md files: {len(agent_files)}")
for af in agent_files[:35]:
    print(" ", af)

print("\n=== SKILLS BY REPO ===")
from collections import Counter
print(Counter(s["repo"] for s in RAW["skills"]))
