# Antigravity Installation Guide

## Verified Supported Scopes

Installed Antigravity CLI version: `1.5.32`.

1. **Global Orchestrator Scope (`%USERPROFILE%\.gemini\config\skills\`)**:
   ```powershell
   .\target\release\uesdk.exe install --global
   ```
   Installs `unreal-game-development-sdk` globally while preserving existing unrelated skills (e.g., `unreal-engine-cpp-pro`).

2. **Project Workspace Scope (`<workspace>\.agents\skills\`)**:
   ```powershell
   .\target\release\uesdk.exe install --workspace C:\path\to\UnrealProject
   ```
   Verifies collision safety, records SHA-256 markers (`.unreal-sdk-v2-sha256`), and refuses destructive overwrites/uninstalls on locally edited skills. Supports `uesdk status`, `uesdk rollback`, and `uesdk uninstall`.

3. **Validation & Health**:
   ```powershell
   .\target\release\uesdk.exe doctor
   .\target\release\uesdk.exe skills validate
   ```
