# Unreal SDK V2 Safety & Execution Rules

1. **Preserve Loopback & Identity Boundaries**: Never connect to non-loopback Unreal MCP URLs (`0.0.0.0`, `::`, LAN IPs). Always verify the active `.uproject` and `UnrealEditor.exe` PID before read or write operations.
2. **Preserve Existing Bridge**: Keep `unreal-antigravity-bridge` enabled; never duplicate its `unreal-mcp`, `unreal-game`, `unreal-playtest`, `create-toolset`, or `unreal-skill` definitions.
3. **Progressive Skill Discovery**: Consult `uesdk capabilities list` or `sdk-mcp` (`list_studios`, `list_capabilities`) first; load only the relevant studio specialist skills for the active task.
4. **Serialized Editor Mutations**: Never run concurrent mutating Unreal Editor operations; require explicit operator approval and clean dirty-package checks before mutating `.uasset` or `.umap` files.
5. **Zero-Cost Policy**: Use local Rust binaries, Python stdlib, and UE 5.8.4 local tooling only. Never introduce paid external APIs or unreviewed upstream scripts.
6. **Evidence Before Certification**: Run `ue-sdk-quality-certification` gates and record observed build, disk persistence, and PIE telemetry before declaring `SUCCESS`.
