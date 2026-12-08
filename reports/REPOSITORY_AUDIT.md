# Repository Audit — ARC 02

Comprehensive audit of all 25 repositories listed in `unreal_game_dev_repository_collector.zip`.

## Summary Statistics

- **Requested Repositories:** 25
- **Extracted snapshots:** 24
- **Unavailable:** 1
- **Discovered `SKILL.md` Files:** 828
- **Discovered Plugin / `.uplugin` Manifests:** 54
- **Discovered Scripts:** 1348

### Repository Classifications

- **License restricted:** 3
- **Reference only:** 6
- **Requires adaptation:** 14
- **Requires missing tools:** 1
- **Unavailable:** 1

## Per-Repository Breakdown

| Repository | Category | Status | Commit SHA | License | Files | Skills | Plugins | Scripts | Classification | Notes |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| `EpicGames/unreal-engine-skills-for-claude-code-plugin` | `unreal-skills` | Downloaded | `0e27bde2b55c` | `MIT` | 12 | 3 | 1 | 1 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `quodsoler/unreal-engine-skills` | `unreal-skills` | Downloaded | `f3742d7b6886` | `MIT` | 94 | 31 | 0 | 0 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `kevinpbuckley/unreal-engine-skills` | `unreal-skills` | Downloaded | `4cc51e6fa4a2` | `MISSING` | 285 | 83 | 0 | 0 | **License restricted** | No LICENSE file found in upstream snapshot |
| `ehartye/agent-unreal` | `unreal-skills` | Downloaded | `616db3994ae5` | `MIT` | 691 | 15 | 3 | 107 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `edemaistre/unreal-expert-skills` | `unreal-skills` | Downloaded | `4ef81d118962` | `MISSING` | 99 | 10 | 0 | 22 | **License restricted** | No LICENSE file found in upstream snapshot |
| `TayHD/game-agent-skills` | `unreal-skills` | Downloaded | `646bdca02bb5` | `MIT` | 41 | 19 | 2 | 4 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `gamedev-skills/awesome-gamedev-agent-skills` | `general-game-skills` | Downloaded | `523eb36dee00` | `Apache-2.0` | 320 | 80 | 1 | 40 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `ThiagoFdaSLopes/game-dev-skills` | `general-game-skills` | Downloaded | `0b57f930cee5` | `MIT` | 77 | 7 | 2 | 0 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `setcodes/gamedev-skills` | `general-game-skills` | Downloaded | `096c224aa498` | `MIT` | 37 | 3 | 2 | 11 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `poorvith-mp/skills-gamedev` | `general-game-skills` | Unavailable | `-` | `-` | 0 | 0 | 0 | 0 | **Unavailable** | HTTP Error 404: Not Found |
| `sbenson2/game-development` | `general-game-skills` | Downloaded | `de100b6f8c16` | `MIT` | 137 | 1 | 2 | 20 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `twglhk/gamedev-agent-skills` | `general-game-skills` | Downloaded | `1a6de03b29c2` | `MIT` | 114 | 22 | 0 | 6 | **Requires adaptation** | Paid API references require component review |
| `Xyloforge/claude-game-skills` | `general-game-skills` | Downloaded | `31aa45e5a176` | `MIT` | 36 | 2 | 2 | 7 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `jammyfu/open-game-skills` | `general-game-skills` | Downloaded | `cdd133e8fd71` | `MIT` | 693 | 195 | 1 | 106 | **Requires adaptation** | Paid API references require component review |
| `abagames/agentic-gamedev-skills` | `general-game-skills` | Downloaded | `2941e7bd92e5` | `MIT` | 396 | 76 | 16 | 22 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `Donchitos/Claude-Code-Game-Studios` | `studio-workflows` | Downloaded | `abc0de79d6ce` | `MIT` | 794 | 78 | 0 | 81 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `pa4uslf/Codex-Game-Studios` | `studio-workflows` | Downloaded | `6035b28fd6f8` | `MIT` | 497 | 145 | 0 | 14 | **Requires adaptation** | MIT/Apache-2.0 source; requires Antigravity normalization and Windows/UE5.8 adaptation |
| `majidmanzarpour/blender-game-skills` | `blender-skills` | Downloaded | `f5a1a73aad4a` | `MIT` | 18 | 1 | 0 | 9 | **Requires missing tools** | MIT-licensed Blender workflow; Blender binary not detected locally |
| `CarlxsMG/UEAgent` | `mcp-and-editor-plugins` | Downloaded | `7a438cd4c8d0` | `MIT` | 413 | 7 | 1 | 24 | **Reference only** | Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy |
| `ChiR24/Unreal_mcp` | `mcp-and-editor-plugins` | Downloaded | `a19401ad8905` | `MIT, Apache-2.0, CC` | 4554 | 0 | 17 | 473 | **Reference only** | Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy |
| `ZigZagBoi1/unreal-mcp` | `mcp-and-editor-plugins` | Downloaded | `ce8dbd76cc65` | `MIT` | 326 | 0 | 1 | 84 | **Reference only** | Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy |
| `PinWright/pinwright-ue` | `mcp-and-editor-plugins` | Downloaded | `798a44e90a9c` | `MIT` | 2800 | 6 | 1 | 35 | **Reference only** | Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy |
| `SunGrow/ue-blueprint-extractor` | `mcp-and-editor-plugins` | Downloaded | `0e8ba185a4e7` | `MISSING` | 411 | 0 | 1 | 162 | **License restricted** | No LICENSE file found in upstream snapshot |
| `GenOrca/unreal-mcp` | `mcp-and-editor-plugins` | Downloaded | `f7986db23951` | `Apache-2.0` | 93 | 0 | 1 | 61 | **Reference only** | Competing MCP server/plugin; kept disabled per ARC 05 single-bridge policy |
| `openai/skills` | `general-skill-references` | Downloaded | `49f948faa925` | `Apache-2.0, Custom(LICENSE.txt), Custom(LICENSE.TXT), MIT` | 783 | 44 | 0 | 59 | **Reference only** | General OpenAI skill reference corpus (non-game-dev) |
