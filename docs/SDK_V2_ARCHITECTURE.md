# Unreal Game Development SDK V2 Architecture

## Overview

Unreal Game Development SDK V2 re-engineers the SDK into a dual-layer framework for Google Antigravity and Unreal Engine 5.8.4 on Windows 10/11:

- **Knowledge Layer (Markdown / YAML):** Progressive-discovery Antigravity skills, studio manifests, rules, and custom agents under `antigravity/`, `studios/`, and preserved V1 `skills/` / `plugins/`.
- **Execution Layer (Rust Cargo Workspace):** Ten modular crates under `crates/` delivering deterministic capability resolution, security enforcement, SHA-256 asset verification, async workflow scheduling, telemetry, certification, official `rmcp` stdio MCP hosting (`sdk-mcp`), and the `uesdk` CLI (`sdk-cli`).
- **Unreal Compatibility Layer:** Preserves native UE 5.8.4 C++ plugins (`ModelContextProtocol`, `AllToolsets`, `AntigravityWorldState`, `BlacksiteCore`) and `unreal-antigravity-bridge` for guarded editor mutations and bounded PIE execution.

```text
                  GOOGLE ANTIGRAVITY
                          │
                 Native Agent Skills
                          │
             UNREAL GAME DEVELOPMENT SDK V2
                          │
       ┌──────────────────┴──────────────────┐
       │                                     │
  KNOWLEDGE LAYER                      EXECUTION LAYER
  Markdown / YAML                           Rust
       │                                     │
  Specialist skills                   Capability manager (sdk-capabilities)
  Game architecture                   Workflow engine (sdk-orchestrator)
  Unreal knowledge                    Security gateway (sdk-security)
  Development rules                   Asset validation (sdk-assets)
  Quality standards                   Telemetry & Cert (sdk-telemetry, sdk-certification)
                                      Official rmcp server (sdk-mcp)
       └──────────────────┬──────────────────┘
                          │
                 sdk-unreal-adapter + unreal-antigravity-bridge
                          │
              Unreal C++ / Python APIs (UE 5.8.4)
                          │
                   UNREAL ENGINE
```

## Cargo Workspace Crates

| Crate | Responsibility |
| --- | --- |
| `sdk-core` | Shared domain structs (`StudioId`, `CapabilityV2`, `SkillRecord`, `ExecutionRequest/Response`), canonical `safe_child` path checks, `SdkError` |
| `sdk-security` | Loopback-only HTTP MCP URL validation, Windows two-factor `UnrealEditor.exe` + `.uproject` identity checks, operator-approval and dirty-world policy enforcement, SHA-256 hashing |
| `sdk-capabilities` | Loads and validates `registry/capabilities-v2.json` and `registry/skills-v2.json` with studio, priority, and status filtering |
| `sdk-assets` | Atomic temp-file persistence, on-disk `.uasset`/`.umap` byte & SHA-256 verification, GLB binary header validation |
| `sdk-telemetry` | NDJSON audit logging, monotonic `ScopedTimer`, `sysinfo`-backed process memory/CPU sampling |
| `sdk-unreal-adapter` | Loopback-only `reqwest` client (`Policy::none()` redirects, `no_proxy()`), SSE/JSON-RPC parsing, PowerShell CIM TCP listener checks, `.uproject` + `Build.version` inspection |
| `sdk-orchestrator` | Tokio DAG topological scheduler, `CancellationToken` (`biased;` select), per-step timeout, serialized editor mutation `Mutex`, atomic checkpoints |
| `sdk-certification` | Rust vs Python benchmark harness (`uesdk benchmark run`), ordered PIE log marker validator (`verify_pie_markers`) |
| `sdk-mcp` | Official `rmcp` v3.15.0 stdio MCP server exposing studio/capability/skill discovery, project/package checks, and allowlisted read-only Unreal forwarding |
| `sdk-cli` | Unified Windows executable (`uesdk.exe`) implementing `doctor`, `install`, `uninstall`, `status`, `rollback`, `skills`, `capabilities`, `bridge`, `project`, `benchmark`, and `mcp-serve` |
