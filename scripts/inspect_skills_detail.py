"""Inspect skill lists, security contexts, and license details across licensed upstream repos."""

from __future__ import annotations

import json
import pathlib
import re

SDK = pathlib.Path(__file__).resolve().parents[1]
RAW = json.loads((SDK / "reports" / "_audit_raw.json").read_text(encoding="utf-8"))

print("=== 1. LICENSED UNREAL-SPECIFIC & BLENDER & UE-PLUGIN SKILLS ===")
target_repos = {
    "EpicGames/unreal-engine-skills-for-claude-code-plugin",
    "quodsoler/unreal-engine-skills",
    "ehartye/agent-unreal",
    "TayHD/game-agent-skills",
    "CarlxsMG/UEAgent",
    "PinWright/pinwright-ue",
    "majidmanzarpour/blender-game-skills",
    "ThiagoFdaSLopes/game-dev-skills",
    "setcodes/gamedev-skills",
    "sbenson2/game-development",
    "Xyloforge/claude-game-skills",
    "twglhk/gamedev-agent-skills",
}
for s in RAW["skills"]:
    if s["repo"] in target_repos:
        print(f"[{s['repo']}] {s['name']} | {s['path']} | lines={s['lines']} refs={s['has_refs']} scripts={s['has_scripts']} paid={s['paid_mention']} | {s['description'][:90]}")

print("\n=== 2. UNREAL/DESIGN/AUDIO/AI/PRODUCER SKILLS IN LARGE REPOS ===")
kw = re.compile(r"unreal|ue5|blueprint|metahuman|niagara|behavior|state.?tree|combat|inventory|ui|hud|audio|sound|level|landscape|pcg|multiplayer|save|test|perf|optim|design|architect|narrative|balanc|director|rig|anim|material|light|sequencer|blender", re.I)
for repo in [
    "gamedev-skills/awesome-gamedev-agent-skills",
    "jammyfu/open-game-skills",
    "abagames/agentic-gamedev-skills",
    "Donchitos/Claude-Code-Game-Studios",
    "pa4uslf/Codex-Game-Studios",
]:
    matches = [s for s in RAW["skills"] if s["repo"] == repo and (kw.search(s["name"]) or kw.search(s["description"]) or kw.search(s["path"]))]
    print(f"\n-- {repo} ({len(matches)}/{sum(1 for s in RAW['skills'] if s['repo']==repo)} matched) --")
    for s in matches[:60]:
        print(f"  {s['name']:36} | {s['path']:65} | paid={s['paid_mention']}")

print("\n=== 3. SECURITY HIT DETAILS FOR KEY REPOS ===")
for r in RAW["repo_summaries"]:
    if r["status"] == "downloaded" and r["repo"] in target_repos | {"ChiR24/Unreal_mcp", "ZigZagBoi1/unreal-mcp", "GenOrca/unreal-mcp"}:
        if r["sec_samples"] or r["paid_samples"]:
            print(f"{r['repo']}: paid={r['paid_samples'][:4]} | sec={r['sec_samples'][:6]}")
