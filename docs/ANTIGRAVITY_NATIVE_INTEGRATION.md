# Antigravity Native Integration (SDK V2)

## Discovery Architecture

SDK V2 integrates natively with Google Antigravity (`agy` CLI 1.5.31) without replacing or duplicating the existing `unreal-antigravity-bridge` (`0.1.0`) plugin:

- **Top-Level Orchestrator (`antigravity/skills/unreal-game-development-sdk/SKILL.md`):** Routes user requests progressively through the seven studios and `uesdk` / `sdk-mcp` capability discovery rather than loading all 47 skills into every prompt.
- **Global Scope (`%USERPROFILE%\.gemini\config\skills\unreal-game-development-sdk`):** Installed via `uesdk.exe install --global` with SHA-256 marker verification (`.unreal-sdk-v2-sha256`), preserving existing `%USERPROFILE%\.gemini\config\skills\unreal-engine-cpp-pro` and `unreal-antigravity-bridge`.
- **Workspace Scope (`<workspace>\.agents\skills\`):** Managed via `uesdk.exe install --workspace <path>`, `status`, `rollback`, and `uninstall`, preserving unrelated workspace skills and refusing to remove locally modified skills.
- **Plugin & MCP Registration:**
  - `antigravity/plugins/unreal-game-development-sdk/plugin.json` (validated with `agy plugin validate --strict`).
  - `antigravity/mcp_config.json` registers `unreal-sdk-v2` (`target/release/uesdk.exe mcp-serve`).
  - `antigravity/agents/sdk-director.md` and `antigravity/agents/quality-certifier.md`.
  - `antigravity/rules/sdk-v2-safety.md`.
