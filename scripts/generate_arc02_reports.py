"""Generate all 6 ARC 02 audit reports from _audit_raw.json with deterministic classification."""

from __future__ import annotations

import json
import pathlib
import re
from collections import Counter

SDK = pathlib.Path(__file__).resolve().parents[1]
RAW = json.loads((SDK / "reports" / "_audit_raw.json").read_text(encoding="utf-8"))
REPORTS = SDK / "reports"

NON_UE_PAT = re.compile(
    r"(?:^|/|-)(unity|godot|roblox|ebitengine|bevy|defold|love2d|pygame|pixijs|threejs|web-mini-game|uefn)(?:-|/|$)",
    re.I,
)
CLAUDE_UNIX_SHELL_PAT = re.compile(r"(curl\s+[^|\r\n]*\|\s*(?:sh|bash)|wget\s+[^|\r\n]*\|\s*(?:sh|bash))", re.I)


def classify_skill(skill: dict, seen_canonical: set[tuple[str, str]]) -> tuple[str, str]:
    repo = skill["repo"]
    name = skill["name"]
    path = skill["path"]
    lic = skill["license"]
    cat = skill["category"]

    if lic == "MISSING":
        return "License restricted", "Upstream repository lacks a LICENSE file in snapshot"
    if cat == "general-skill-references":
        if skill["paid_mention"] or skill["sec_matches"]:
            return "Security quarantined", "Reference skill contains paid API or shell-pipe patterns"
        return "Reference only", "General reference skill (non-game-dev)"
    if skill["paid_mention"]:
        return "Security quarantined", "Mentions a paid service or credential; inspect whether mandatory"
    if any(CLAUDE_UNIX_SHELL_PAT.search(m) for m in skill["sec_matches"]):
        return "Security quarantined", "Contains curl/wget pipe-to-shell command"
    if NON_UE_PAT.search(name) or NON_UE_PAT.search(path):
        return "Incompatible", "Targets non-UE5 engine or UEFN platform"

    fingerprint = (lic, skill["sha256"])
    if fingerprint in seen_canonical:
        return "Duplicate candidate", "Identical SKILL.md bytes and same license indicator; supporting files still need review"
    seen_canonical.add(fingerprint)

    if repo in ("PinWright/pinwright-ue",) or name.startswith("ueagent-"):
        return "Reference only", "Tied to external competing MCP plugin maintenance workflow"
    if repo in ("majidmanzarpour/blender-game-skills",) or name == "blender-game-assets":
        return "Requires missing tools", "Requires external Blender 4.2+/5.1+ installation (not detected locally); adaptable workflow"
    if repo == "EpicGames/unreal-engine-skills-for-claude-code-plugin":
        return "Requires adaptation", "Claude Code plugin skill; adapt to Antigravity + Windows InspectionGateway"
    if repo in (
        "quodsoler/unreal-engine-skills",
        "ehartye/agent-unreal",
        "TayHD/game-agent-skills",
    ):
        return "Requires adaptation", "Normalize to Antigravity skill layout, Windows paths, and bridge capability mapping"
    return "Requires adaptation", "General game-dev/studio workflow; adapt to UE5.8 + Antigravity standards"


def classify_repo(r: dict) -> tuple[str, str]:
    if r["status"] != "downloaded":
        return "Unavailable", r.get("error", "Download failed")
    if r["license"] == "MISSING":
        return "License restricted", "No LICENSE file found in upstream snapshot"
    if r["category"] == "general-skill-references":
        return "Reference only", "General OpenAI skill reference corpus (non-game-dev)"
    if r["category"] == "mcp-and-editor-plugins":
        return "Reference only", "Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy"
    if r["category"] == "blender-skills":
        return "Requires missing tools", "MIT-licensed Blender workflow; Blender binary not detected locally"
    if r["paid_hits_count"] > 0:
        return "Requires adaptation", "Paid API references require component review"
    return "Requires adaptation", "MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation"


def main() -> None:
    seen_canonical: set[tuple[str, str]] = set()
    skill_rows = []
    class_counts = Counter()

    for s in RAW["skills"]:
        cls, reason = classify_skill(s, seen_canonical)
        class_counts[cls] += 1
        skill_rows.append({**s, "classification": cls, "reason": reason})

    repo_rows = []
    repo_cls_counts = Counter()
    for r in RAW["repo_summaries"]:
        cls, reason = classify_repo(r)
        repo_cls_counts[cls] += 1
        repo_rows.append({**r, "classification": cls, "reason": reason})

    # Save enriched audit JSON
    (REPORTS / "_audit_classified.json").write_text(
        json.dumps(
            {
                "repo_classification_counts": dict(repo_cls_counts),
                "skill_classification_counts": dict(class_counts),
                "repos": repo_rows,
                "skills": skill_rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 1. REPOSITORY_AUDIT.md
    lines = [
        "# Repository Audit — ARC 02",
        "",
        "Comprehensive audit of all 25 repositories listed in `unreal_game_dev_repository_collector.zip`.",
        "",
        "## Summary Statistics",
        "",
        f"- **Requested Repositories:** {len(repo_rows)}",
        f"- **Extracted snapshots:** {sum(1 for r in repo_rows if r['status'] == 'downloaded')}",
        f"- **Unavailable:** {sum(1 for r in repo_rows if r['status'] != 'downloaded')}",
        f"- **Discovered `SKILL.md` Files:** {len(skill_rows)}",
        f"- **Discovered Plugin / `.uplugin` Manifests:** {RAW['total_plugins']}",
        f"- **Discovered Scripts:** {RAW['total_scripts']}",
        "",
        "### Repository Classifications",
        "",
    ]
    for k, v in sorted(repo_cls_counts.items()):
        lines.append(f"- **{k}:** {v}")
    lines += [
        "",
        "## Per-Repository Breakdown",
        "",
        "| Repository | Category | Status | Commit SHA | License | Files | Skills | Plugins | Scripts | Classification | Notes |",
        "| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |",
    ]
    for r in repo_rows:
        if r["status"] != "downloaded":
            lines.append(
                f"| `{r['repo']}` | `{r['category']}` | Unavailable | `-` | `-` | 0 | 0 | 0 | 0 | **Unavailable** | {r['reason']} |"
            )
        else:
            pl = r["plugin_jsons_count"] + r["uplugins_count"]
            lines.append(
                f"| `{r['repo']}` | `{r['category']}` | Downloaded | `{r['commit_sha'][:12]}` | `{r['license']}` | "
                f"{r['files']} | {r['skills_count']} | {pl} | {r['scripts_count']} | **{r['classification']}** | {r['reason']} |"
            )
    (REPORTS / "REPOSITORY_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. SKILL_INVENTORY.md
    sk_lines = [
        "# Skill Inventory — ARC 02",
        "",
        f"Total `SKILL.md` files audited: **{len(skill_rows)}**",
        "",
        "## Classification Breakdown",
        "",
    ]
    for k, v in sorted(class_counts.items()):
        sk_lines.append(f"- **{k}:** {v}")
    sk_lines += [
        "",
        "## Discovered Skills by Repository",
        "",
        "| Repository | Skill Name | Upstream Path | License | Lines | Classification | Reason |",
        "| :--- | :--- | :--- | :--- | ---: | :--- | :--- |",
    ]
    for s in skill_rows:
        sk_lines.append(
            f"| `{s['repo']}` | `{s['name']}` | `{s['path']}` | `{s['license']}` | {s['lines']} | **{s['classification']}** | {s['reason']} |"
        )
    (REPORTS / "SKILL_INVENTORY.md").write_text("\n".join(sk_lines) + "\n", encoding="utf-8")

    # 3. PLUGIN_INVENTORY.md
    pl_lines = [
        "# Plugin Inventory — ARC 02",
        "",
        f"Total plugin manifests discovered across collected repositories: **{RAW['total_plugins']}**",
        "",
        "| Repository | Manifest Type | Path | License | SDK Status | Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for p in RAW["plugins"]:
        if p["license"] == "MISSING":
            st, note = "License restricted", "Missing LICENSE file in snapshot"
        elif p["type"] == "unreal_uplugin":
            st, note = "Reference only (Disabled)", "UE C++ plugin; preserved in upstream/ only per ARC 05 single-bridge policy"
        elif p["repo"] in ("EpicGames/unreal-engine-skills-for-claude-code-plugin", "ehartye/agent-unreal", "TayHD/game-agent-skills"):
            st, note = "Requires adaptation", "Claude/Codex plugin manifest; Antigravity compatibility review pending"
        else:
            st, note = "Reference only", "Source plugin manifest inventoried"
        pl_lines.append(
            f"| `{p['repo']}` | `{p['type']}` | `{p['path']}` | `{p['license']}` | **{st}** | {note} |"
        )
    (REPORTS / "PLUGIN_INVENTORY.md").write_text("\n".join(pl_lines) + "\n", encoding="utf-8")

    # 4. LICENSE_AUDIT.md
    lic_lines = [
        "# License Audit — ARC 02",
        "",
        "Audit of upstream licensing and attribution obligations across all 24 downloaded snapshots.",
        "",
        "## Policy",
        "",
        "- Only repositories with explicit permissive open-source licenses (`MIT`, `Apache-2.0`) may have adapted skills/content promoted into the active SDK.",
        "- Repositories with **MISSING** license files in the extracted snapshot are classified as **License restricted** and isolated strictly inside `upstream/`.",
        "- Any future adaptation must preserve upstream copyright and attribution notices in `licenses/THIRD_PARTY_NOTICES.md` and per-skill metadata.",
        "",
        "## Repository License Matrix",
        "",
        "| Repository | Detected License | License Files | Promotion review | Action |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in repo_rows:
        if r["status"] != "downloaded":
            lic_lines.append(f"| `{r['repo']}` | `N/A (404)` | `-` | No | Unavailable |")
            continue
        eligible = "Component license review required" if r["license"] in {"MIT", "Apache-2.0"} else "Hold"
        action = "Retain attribution & license text" if eligible != "Hold" else "Keep isolated pending review"
        lpaths = ", ".join(f"`{p}`" for p in r["license_paths"]) or "None"
        lic_lines.append(f"| `{r['repo']}` | `{r['license']}` | {lpaths} | {eligible} | {action} |")
    (REPORTS / "LICENSE_AUDIT.md").write_text("\n".join(lic_lines) + "\n", encoding="utf-8")

    # 5. SECURITY_AUDIT.md
    sec_lines = [
        "# Security Audit — ARC 02",
        "",
        "Static security scan across 24 downloaded upstream repositories (zero upstream scripts executed).",
        "",
        "## Key Findings & Controls",
        "",
        "1. **Downloader:** The collector archive passed CRC validation. Downloader execution was outside this scan.",
        "2. **Paid External API Quarantine:** `twglhk/gamedev-agent-skills` (`ELEVENLABS_API_KEY`, `TRIPO_API_KEY`), `jammyfu/open-game-skills` (`OPENAI_API_KEY`), and `openai/skills` (`OPENAI_API_KEY`) contain paid API integrations. Quarantined from active SDK.",
        "3. **Shell-Piped Installers (`curl | bash`):** Found in `gamedev-skills/awesome-gamedev-agent-skills`, `Donchitos/Claude-Code-Game-Studios`, and `openai/skills`. Keep flagged components isolated pending review.",
        "4. **Non-Loopback / Binding Checks (`0.0.0.0`):** Flagged in `ChiR24/Unreal_mcp` (optional WebSocket non-loopback docs/config) and `ehartye/agent-unreal` (UEFN reference note). Review listener settings before activation.",
        "5. **Unix-Only Hooks & Scripts:** Claude/Codex `.sh` hooks (`EpicGames`, `Donchitos`, `pa4uslf`) are incompatible with Windows-first execution and require individual review before adaptation.",
        "6. **Unreal C++ `Eval(` / `Exec(` False Positives:** Matches in `quodsoler`, `ehartye`, `CarlxsMG`, `PinWright` C++ sources correspond to UE API symbols (`Curve->Eval()`, `FExec`) rather than Python `eval()`.",
        "",
        "## Per-Repository Security Signals",
        "",
        "| Repository | Paid API Hits | Pattern Hits | Unix Shell Refs | Disposition |",
        "| :--- | ---: | ---: | ---: | :--- |",
    ]
    for r in repo_rows:
        if r["status"] != "downloaded":
            continue
        disp = "Quarantine paid/shell items" if (r["paid_hits_count"] or r["sec_hits_count"]) else "No matching patterns"
        if r["license"] == "MISSING":
            disp = "License restricted (isolated)"
        sec_lines.append(
            f"| `{r['repo']}` | {r['paid_hits_count']} | {r['sec_hits_count']} | {r['unix_hits_count']} | {disp} |"
        )
    (REPORTS / "SECURITY_AUDIT.md").write_text("\n".join(sec_lines) + "\n", encoding="utf-8")

    # 6. COMPATIBILITY_MATRIX.md
    comp_lines = [
        "# Compatibility Matrix — ARC 02",
        "",
        "Target Environment: **Windows 10/11**, **Unreal Engine 5.8.4** (`D:\\UE_5.8`), **Python 3.12.10**, **Google Antigravity**, **Zero Paid APIs**.",
        "",
        "| Repository | UE 5.8 Compatibility | Windows Compatibility | Antigravity Format | Overall Classification |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in repo_rows:
        if r["status"] != "downloaded":
            comp_lines.append(f"| `{r['repo']}` | Unavailable | Unavailable | Unavailable | **Unavailable** |")
            continue
        ue_compat = "Unverified UE 5.8 compatibility" if r["category"] in ("unreal-skills", "mcp-and-editor-plugins") else ("Engine-agnostic / Multi-engine" if r["category"] in ("general-game-skills", "studio-workflows") else ("Blender 4.2+/5.1+ -> UE5" if r["category"] == "blender-skills" else "Non-game reference"))
        win_compat = "Unverified" if r["unix_hits_count"] == 0 else "Requires Windows adaptation (Unix .sh refs present)"
        agy_fmt = "Requires normalization (Claude/Codex/raw format)"
        comp_lines.append(
            f"| `{r['repo']}` | {ue_compat} | {win_compat} | {agy_fmt} | **{r['classification']}** |"
        )
    (REPORTS / "COMPATIBILITY_MATRIX.md").write_text("\n".join(comp_lines) + "\n", encoding="utf-8")

    print("Generated 6 ARC 02 reports.")
    print("Repo classifications:", dict(repo_cls_counts))
    print("Skill classifications:", dict(class_counts))


if __name__ == "__main__":
    main()
