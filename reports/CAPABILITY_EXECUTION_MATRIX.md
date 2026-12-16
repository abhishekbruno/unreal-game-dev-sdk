# Capability Execution Matrix (SDK V2)

Machine-readable definitions live in [capabilities-v2.json](../registry/capabilities-v2.json) (131 total capabilities across 7 studios).

## Execution Status Breakdown

| Status | Count | Route | Notes |
| --- | ---: | --- | --- |
| `NATIVE_RUST` | 4 | `RUST_NATIVE` | `asset-validation` (`sdk_assets::verify_disk_package`), `project-context-discovery` (`sdk_unreal_adapter::inspect_uproject`), `quality-certification-gate` (`sdk_certification::run_benchmark_suite`), `pie-runtime-verification` (`sdk_certification::verify_pie_markers`) |
| `READ_ONLY_VERIFIED` | 2 | `BRIDGE_MCP_READ_ONLY` | `project-active-level`, `project-tool-discovery` via `sdk_mcp::unreal_read_tool` / `unreal-antigravity-bridge` |
| `PARTIALLY_VERIFIED` | 4 | `BRIDGE_MCP_GUARDED_MUTATION` | `blueprint-generation`, `third-person-movement`, `material-instances`, `functional-testing` (operator-approved bridge routes) |
| `KNOWLEDGE_ONLY` | 121 | `NONE` | Bound to studio + specialist UE 5.8 skills with explicit schemas, permissions, and verification procedures; no fabricated runtime handlers |

## Priority Tiering of Previously Knowledge-Only Capabilities

- **CRITICAL:** `blueprint-inspection`, `unreal-c`, `component-architecture`, `enhanced-input`, `physics-systems`, `umg`, `hud-design`, `level-design`, `automated-gameplay-testing`, `regression-testing`, `asset-validation` (promoted to `NATIVE_RUST`), `project-context-discovery` (`NATIVE_RUST`), `quality-certification-gate` (`NATIVE_RUST`), `pie-runtime-verification` (`NATIVE_RUST`)
- **HIGH:** `game-director`, `game-architecture`, `unreal-python`, `gameplay-framework`, `gameplay-ability-system`, `editor-automation`, `native-plugin-development`, `camera-systems`, `behavior-trees`, `navigation-mesh`, `niagara-vfx`, `world-partition`, `procedural-content-generation`, `performance-profiling`, `save-and-load`
- **MEDIUM / LOW:** Remaining domain capabilities (e.g., `statetree`, `crowd-simulation`, `cinematic-sequencer`, `metasounds`, `multiplayer-networking`, `replication`) bound to their respective converted MIT studio skills.
