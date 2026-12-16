# 07 — Quarantined Sources (Metadata Only — Zero Upstream Files Copied)

All unlicensed archives, Claude-specific hooks, UNIX-only scripts, and paid SaaS skills were quarantined and never redistributed in this repository (`₹0` zero-cost & license compliance):

- **Machine-Readable Record**: [quarantined-manifest.json](quarantined-manifest.json) (**88** quarantined rows recorded from [`registry/skill-provenance.json`](../../registry/skill-provenance.json))
- **Major Quarantined Archives**:
  - `unreal-engine-skills-master.zip` (`84` skills, no license, UE 5.9 target) -> `QUARANTINED_UNLICENSED_AND_UE59`
  - `unreal-game-assets-creation-skill-main.zip` (no license) -> `QUARANTINED_NO_REDISTRIBUTION_LICENSE` (replaced with original ₹0 `ai-asset-pipeline`)
  - `unreal-engine-skills-for-claude-code-plugin-main (2).zip` (`3` Claude/bash hooks) -> `QUARANTINED_CLAUDE_SPECIFIC_OR_UNIX_HOOK`
  - `Unreal-MCP-Skills-main.zip` (no license) -> `QUARANTINED_UNLICENSED`
  - `unreal-engine-skills-master (1).zip` (no license) -> `QUARANTINED_UNLICENSED`
- **Deduplicated Duplicate Archives**: `unreal-engine-skills-main_(1).zip` (SHA-256 identical to `unreal-engine-skills-main.zip`)
- **Excluded Commercial SaaS / Non-Target DCCs**: Scenario paid SaaS generation skills & Maya/3dsMax/ZBrush/Godot/Unity/Roblox skills from `skills-main (2).zip` (`0.64.0`)
