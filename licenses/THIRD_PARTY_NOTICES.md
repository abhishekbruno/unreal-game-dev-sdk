# Third-Party Notices

This repository preserves attribution and license texts for all permissive open-source upstream skill packages adapted into Antigravity SDK V2 / V2.2:

1. **quodsoler/unreal-engine-skills** — `MIT License` (`Copyright (c) 2025 quodsoler`)
   - Adapted into studio skills under `studios/` covering UE 5.8 core C++, gameplay, rendering, and profiling modules.
2. **EpicGames/unreal-engine-skills-for-claude-code-plugin** — `MIT License` (`Copyright (c) 2026 Epic Games, Inc.`)
   - Installed via `unreal-antigravity-bridge` (`create-toolset`, `unreal-mcp`, `unreal-skill`).
3. **UnrealXu / UnrealEngine5-Skills (`UnrealEngine5-Skills-main.zip`)** — `MIT License` (`Copyright (c) 2026 UnrealXu`), see [UnrealEngine5-Skills.MIT.txt](UnrealEngine5-Skills.MIT.txt).
   - Non-duplicate PCG building shape-grammar, world-interaction, log scanning (`scan_output_log.py`), asset verification (`quick_asset_check.py`), and pre-package performance checklist references adapted into existing `world-studio`, `gameplay-studio`, and `production-studio` skill directories.

Unlicensed archives (`Unreal-MCP-Skills-main.zip`, `unreal-engine-skills-master_(1).zip`, `unreal-engine-skills-master.zip`) are quarantined and **not** copied or redistributed. Atmospheric scattering, volumetric clouds, local fog volumes, dynamic weather, day/night solar cycles, color grading, environmental depth, cinematic lighting, and Niagara environmental FX capabilities are original SDK V2.2 implementations authored against official Unreal Engine 5.8.4 headers.

4. **ehartye/agent-unreal (`agent-unreal-main.zip`)** — `MIT License` (`Copyright (c) 2026 ehartye`), see [agent-unreal.MIT.txt](agent-unreal.MIT.txt).
   - Contributed `AgentVerify` UE 5.8 plugin (`unreal/Plugins/AgentVerify/`), guarded external asset importing, Fab, MetaHuman, and Mutable workflows adapted for Antigravity without duplicating the installed `unreal-antigravity-bridge`.
5. **RobLe3/cc-blender-skill (`cc-blender-skill-main.zip`)** — `MIT License` (`Copyright (c) 2026 RobLe3`), see [cc-blender-skill.MIT.txt](cc-blender-skill.MIT.txt).
   - Contributed 30 distinct Blender asset-production skills and Python scripts adapted under `studios/asset-production-studio/`.

## Scenario Agent Skills v0.64.0 (MIT)
- Source: `skills-main (2).zip` (`@scenario-labs/skills`, version `0.64.0`, `sha256:ccc4ab36938f884b543bbf0a93c9940f14fa323492499b57bdfdfc5f4fb370ee`)
- License: `licenses/scenario-skills.MIT.txt` (MIT License, Copyright (c) 2026 Scenario Inc.)
- Scope: 10 Unreal Engine expert skills + Python toolkit (`unreal/Python/scenario_unreal_expert/`, Windows-adapted), 15 Blender expert skills + `bx_*.py` toolkit, and 2 local ₹0 creative Blender skills (`pbr-patina-weathering`, `blender-orbit-review`). Commercial DCC and Scenario paid SaaS skills are excluded under zero-cost policy.
