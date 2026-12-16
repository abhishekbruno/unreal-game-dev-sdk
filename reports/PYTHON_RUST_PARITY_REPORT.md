# Python V1 vs Rust V2 Parity Report

## Scope & Migration Status

SDK V2 implements the external control plane, registry validation, lifecycle management, security enforcement, telemetry, and official MCP server in Rust while preserving Python V1 (`sdk.py`, `install.py`, `doctor.py`, `scripts/`) and Unreal C++/Python editor interfaces until full live parity is accepted.

## Parity Matrix

| Capability / Workflow | Python V1 (`sdk.py`, `install.py`, `doctor.py`) | Rust V2 (`uesdk.exe`, `crates/*`) | Parity Status |
| --- | --- | --- | --- |
| Registry & skill validation | `python sdk.py validate` (17 skills, 7 plugins, 128 caps) | `uesdk skills validate` (47 V2 skills, 7 studios, 131 caps) | **Parity + Extended** |
| Prerequisite diagnostics | `python doctor.py` | `uesdk doctor --engine <path>` (adds Rust toolchain + bridge dir + UE `Build.version`) | **Parity + Extended** |
| Workspace skill install / uninstall | `python install.py install/uninstall --workspace <dir>` | `uesdk install/uninstall --workspace <dir>` with SHA-256 markers + unrelated skill preservation | **Parity Verified** (Rust integration tests + Python unit tests) |
| Workspace rollback & edit refusal | `python install.py update/rollback` | `uesdk rollback --workspace <dir>` + local edit refusal before overwrite/remove | **Parity Verified** (Rust integration tests) |
| Global Antigravity installation | `scripts/install_global_cpp_skill.py` | `uesdk install --global` / `uninstall --global` / `status --global` | **Parity + Extended** (`unreal-game-development-sdk` installed globally) |
| Native MCP server | Python `inspection_gateway.py` | Rust `sdk-mcp` (`rmcp` v3.15.0 stdio `uesdk mcp-serve`) | **Verified** (`initialize`, `tools/list`, `tools/call`) |
| Loopback & Windows PID identity checks | `client.py`, `session.py` | `sdk-security` + `sdk-unreal-adapter` (`validate_loopback_endpoint`, `verify_process_identity`) | **Parity Verified** (Rust unit tests + live Blacksite probe) |
| Guarded scene/Blueprint operator review | `operator_review.py` (Tkinter human review UI) | Preserved in `unreal-antigravity-bridge`; Rust `sdk-orchestrator` adds serialized mutation lock & checkpoints | **Bridge Retained** (Zero-risk incremental migration) |
| In-editor Unreal Python & C++ | `BlacksiteCore` / `SDKPickupHUD` / `unreal` module | Preserved natively inside UE 5.8.4 | **Preserved** |
