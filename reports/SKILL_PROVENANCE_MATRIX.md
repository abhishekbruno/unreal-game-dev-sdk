# Skill Provenance Matrix (SDK V2)

Full machine-readable provenance is stored in [skill-provenance.json](../registry/skill-provenance.json) and [v2-upstream-archive-audit.json](local/v2-upstream-archive-audit.json).

## Supplied Archives Audited

| Archive | SHA-256 (prefix) | Files | Skills | License | UE Target | Disposition |
| --- | --- | ---: | ---: | --- | --- | --- |
| `unreal-engine-skills-main.zip` (`quodsoler`) | `ba27b946d9ab` | 94 | 31 | MIT (`Copyright (c) 2025 quodsoler`) | UE 5.8 | **CONVERTED** — All 31 skills + 59 references rewritten for Antigravity under `studios/<studio>/skills/` with MIT `LICENSE` preserved |
| `unreal-engine-skills-master.zip` | `51161e658c43` | 289 | 84 | None found (`0` LICENSE files) | UE 5.9.0 | **QUARANTINED** — Missing redistribution license, targets UE 5.9.0 (host has UE 5.8.4), and includes unreviewed `.mjs` scripts |
| `unreal-engine-skills-for-claude-code-plugin-main (2).zip` (`EpicGames`) | `d32e4642fe1e` | 12 | 3 | MIT (`Copyright (c) 2026 Epic Games, Inc.`) | UE 5.8+ | **DEDUPLICATED / PARTIAL QUARANTINE** — `create-toolset`, `unreal-mcp`, and `unreal-skill` are already provided by installed `unreal-antigravity-bridge`; `.claude-plugin/plugin.json`, `hooks/hooks.json`, and `hooks/unreal-context.sh` are quarantined |
| `antigravity-sdk-quality-skill.zip` | — | — | — | — | — | **NOT FOUND ON HOST** — Absent from `Downloads` and workspace drives; replaced by original SDK V2 `ue-sdk-quality-certification` skill in `studios/production-studio/skills/ue-sdk-quality-certification/` |

## Studio Skill Totals (47 Active V2 Skills + 1 Global Orchestrator)

- `unreal-core`: 8 skills (`sdk-project-inspection` + 7 converted MIT skills)
- `game-architect`: 7 skills (`sdk-game-director`, `router`, `ue-blueprint-cpp-integration` + 4 converted MIT skills)
- `character-studio`: 6 skills (`sdk-character-workflow` + 5 converted MIT skills)
- `world-studio`: 4 skills (`sdk-world-workflow`, `ue-landscape-and-foliage`, `ue-procedural-generation` [expanded with references], `ue-world-level-streaming`)
- `gameplay-studio`: 8 skills (`sdk-gameplay-workflow`, `ue-gameplay-abilities` [expanded with references] + 6 converted MIT skills)
- `visual-studio`: 10 skills (`sdk-asset-workflow`, `ue-nanite-and-rendering`, `ue-lighting-and-lumen`, `ue-master-material-authoring`, `ue-niagara-custom-modules` + 5 converted MIT skills)
- `production-studio`: 4 skills (`sdk-production-workflow`, `ue-profiling-and-optimization`, `ue-testing-debugging`, `ue-sdk-quality-certification`)
- Global orchestrator: `antigravity/skills/unreal-game-development-sdk/SKILL.md`
