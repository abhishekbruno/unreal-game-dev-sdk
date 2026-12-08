# Security Audit — ARC 02

Static security scan across 24 downloaded upstream repositories (zero upstream scripts executed).

## Key Findings & Controls

1. **Downloader:** The collector archive passed CRC validation. Downloader execution was outside this scan.
2. **Paid External API Quarantine:** `twglhk/gamedev-agent-skills` (`ELEVENLABS_API_KEY`, `TRIPO_API_KEY`), `jammyfu/open-game-skills` (`OPENAI_API_KEY`), and `openai/skills` (`OPENAI_API_KEY`) contain paid API integrations. Quarantined from active SDK.
3. **Shell-Piped Installers (`curl | bash`):** Found in `gamedev-skills/awesome-gamedev-agent-skills`, `Donchitos/Claude-Code-Game-Studios`, and `openai/skills`. Keep flagged components isolated pending review.
4. **Non-Loopback / Binding Checks (`0.0.0.0`):** Flagged in `ChiR24/Unreal_mcp` (optional WebSocket non-loopback docs/config) and `ehartye/agent-unreal` (UEFN reference note). Review listener settings before activation.
5. **Unix-Only Hooks & Scripts:** Claude/Codex `.sh` hooks (`EpicGames`, `Donchitos`, `pa4uslf`) are incompatible with Windows-first execution and require individual review before adaptation.
6. **Unreal C++ `Eval(` / `Exec(` False Positives:** Matches in `quodsoler`, `ehartye`, `CarlxsMG`, `PinWright` C++ sources correspond to UE API symbols (`Curve->Eval()`, `FExec`) rather than Python `eval()`.

## Per-Repository Security Signals

| Repository | Paid API Hits | Pattern Hits | Unix Shell Refs | Disposition |
| :--- | ---: | ---: | ---: | :--- |
| `EpicGames/unreal-engine-skills-for-claude-code-plugin` | 0 | 0 | 1 | No matching patterns |
| `quodsoler/unreal-engine-skills` | 0 | 2 | 0 | Quarantine paid/shell items |
| `kevinpbuckley/unreal-engine-skills` | 0 | 9 | 0 | License restricted (isolated) |
| `ehartye/agent-unreal` | 0 | 3 | 0 | Quarantine paid/shell items |
| `edemaistre/unreal-expert-skills` | 0 | 37 | 4 | License restricted (isolated) |
| `TayHD/game-agent-skills` | 0 | 0 | 3 | No matching patterns |
| `gamedev-skills/awesome-gamedev-agent-skills` | 0 | 6 | 21 | Quarantine paid/shell items |
| `ThiagoFdaSLopes/game-dev-skills` | 0 | 0 | 0 | No matching patterns |
| `setcodes/gamedev-skills` | 0 | 2 | 7 | Quarantine paid/shell items |
| `sbenson2/game-development` | 0 | 1 | 17 | Quarantine paid/shell items |
| `twglhk/gamedev-agent-skills` | 6 | 3 | 8 | Quarantine paid/shell items |
| `Xyloforge/claude-game-skills` | 0 | 0 | 3 | No matching patterns |
| `jammyfu/open-game-skills` | 16 | 16 | 6 | Quarantine paid/shell items |
| `abagames/agentic-gamedev-skills` | 0 | 1 | 28 | Quarantine paid/shell items |
| `Donchitos/Claude-Code-Game-Studios` | 0 | 9 | 75 | Quarantine paid/shell items |
| `pa4uslf/Codex-Game-Studios` | 0 | 1 | 19 | Quarantine paid/shell items |
| `majidmanzarpour/blender-game-skills` | 0 | 1 | 0 | Quarantine paid/shell items |
| `CarlxsMG/UEAgent` | 0 | 9 | 0 | Quarantine paid/shell items |
| `ChiR24/Unreal_mcp` | 0 | 98 | 0 | Quarantine paid/shell items |
| `ZigZagBoi1/unreal-mcp` | 0 | 36 | 0 | Quarantine paid/shell items |
| `PinWright/pinwright-ue` | 0 | 102 | 11 | Quarantine paid/shell items |
| `SunGrow/ue-blueprint-extractor` | 2 | 5 | 5 | License restricted (isolated) |
| `GenOrca/unreal-mcp` | 0 | 0 | 2 | No matching patterns |
| `openai/skills` | 38 | 138 | 37 | Quarantine paid/shell items |
