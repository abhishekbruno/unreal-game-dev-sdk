# Unreal Game Development SDK V2

Antigravity-native, Rust-powered development framework and specialist skill library for Unreal Engine `5.8+`, combining **207 specialist Antigravity skills** across **8 studios**, **311 tracked capabilities**, a deterministic **Rust CLI & `rmcp` stdio MCP server** (`uesdk`), guarded **Blender `4.5.9 LTS`** and **DirectX Shader Compiler (`dxc.exe`)** adapters, local SQLite FTS5 Unreal API indexing, and the guarded loopback **`unreal-antigravity-bridge`**.

Works cleanly out of the box without Epic Games' private engine source archive: restricted local source indexing is strictly an optional local enhancement with documented fallback to public APIs and installed Unreal Engine headers.

## Architecture Overview

- **Knowledge & Routing Layer (`studios/`, `antigravity/skills/`, `skills/`):**
  - Orchestrator: [unreal-game-development-sdk](antigravity/skills/unreal-game-development-sdk/SKILL.md)
  - Studios (`8`): `unreal-core`, `game-architect`, `character-studio`, `world-studio`, `gameplay-studio`, `visual-studio`, `asset-production-studio`, `production-studio`
  - Progressive disclosure via dynamic Rust routing (`uesdk native route`, `uesdk character route`) across only installed skills in [registry/skills-v2.json](registry/skills-v2.json).
- **Rust Execution & Security Layer (`crates/`):**
  - `sdk-core`, `sdk-security`, `sdk-capabilities`, `sdk-assets`, `sdk-telemetry`, `sdk-unreal-adapter`, `sdk-orchestrator`, `sdk-certification`, `sdk-rendering`, `sdk-visual`, `sdk-mcp`, `sdk-cli`
  - Loopback-only bridge enforcement (`127.0.0.1` / `localhost`), canonical `.uproject` identity validation, dirty-world protection, operator approval gates, non-overwrite transfer guards, and zero-cost (`â‚¹0`) enforcement.
- **Native Tooling & Adapters:**
  - `uesdk native discover-engine` & [unreal/Python/native_source_index.py](unreal/Python/native_source_index.py) (local SQLite FTS5 indexer kept inside gitignored `.local/resource-vault/indexes/`).
  - `uesdk native shader-validate` (isolated `dxc.exe` SM6 `vs_6_0`/`ps_6_0`/`cs_6_0` HLSL compilation & structured diagnostics).
  - `uesdk native metahuman-stack` & `uesdk character ...` (OpenRigLogic-compatible DNA header inspection, OpenFaceFX MIT speech lip-sync, hardware-aware `eco`/`balanced`/`high`/`cinematic` RTX 2050 4 GB VRAM profiles, `CharacterMotionClip v1.0.0`).
  - [blender_character_rig.py](unreal/Python/character_sdk/blender_character_rig.py) & [blender_tools_adapter.py](unreal/Python/character_sdk/blender_tools_adapter.py) for headless Blender FBX `7400`/GLB export and non-overwrite transfer validation.

The [advanced engineering evidence](docs/advanced-engineering/ARCHITECTURE_DECISION_RECORDS.md) covers parallel simulation, guarded runtime exchange, compute, asset review, and maintenance.

The [simulation execution kernel](docs/spatial-simulation-engineering/SIMULATION_KERNEL_ARCHITECTURE.md) adds adaptive queries, deterministic random streams, offline replay verification, serial scheduling, event routing, budget profiles, and navigation capture validation.

The [spatial simulation report](docs/spatial-simulation-engineering/IMPLEMENTATION_REPORT.md) covers the offline point grid, deterministic clock, replay preparation, and Recast navigation references.

The [world simulation guide](docs/world-simulation-engineering/ARCHITECTURE.md) covers native Mass, persistent world state and the offline checkpoint, delta and restore MCP tools.

The [terrain and geometry engineering guide](docs/terrain-geometry-engineering/FINAL_RELEASE_REPORT.md) covers seven ARC 02 specialist skills, seven Rust geometry/terrain MCP tools, procedural architecture/furniture workflows, UV/topology planning, and native Unreal Geometry Script and Landscape handoffs.

## Installation & Quickstart

```powershell
# 1. Build release CLI (Windows 10/11, Rust stable)
cargo build --release

# 2. Check environment, Unreal Engine 5.8+, Python, and Antigravity prerequisites
.\target\release\uesdk.exe doctor

# 3. Validate all 207 skills and 311 capabilities
.\target\release\uesdk.exe skills validate

# 4. Install top-level Antigravity orchestrator globally and/or studio skills into a workspace
.\target\release\uesdk.exe install --global
.\target\release\uesdk.exe install --workspace C:\path\to\YourUnrealProject
```

Notice no user-specific local paths are hardcoded in tracked SDK configuration files or skills.

## Target Compatibility & Hardware Support

- **Operating System:** Windows 10 / Windows 11 (x64)
- **Verified Engine:** Unreal Engine `5.8.4` (`D:\UE_5.8` verified; version skew check warns cleanly against `5.9.0` reference sources)
- **Verified Hardware Baseline:** Intel Core i5-11400H (`6` cores / `12` threads), NVIDIA GeForce RTX 2050 (`4096 MB` VRAM), `16 GB` RAM
- **Blender:** `4.5.9 LTS` (headless Python automation verified)
- **Shader Compiler:** Windows SDK 10 `dxc.exe` `1.8.2502.11` (DXIL `vs_6_0`/`ps_6_0`/`cs_6_0` verified live)
- **Cost Budget:** `â‚¹0` (zero external paid APIs, zero cloud dependencies)

## Verification Summary & Security Boundaries

- **Verified Capabilities:** `70` Native Rust handlers (`63` prior + `7` ARC 02 geometry/terrain tools), `170` Knowledge/Reference capabilities, `38` Partially Verified, `5` Read-Only Verified, `2` Blocked (explicitly reported: host Python lacks `opencv-python`/`mediapipe` for `CE-R02` monocular video capture; `EPIC-R09` legacy MetaHuman DNA Calibration quarantined).
- **Live Shader & Unreal Tests:** All 7 DXC shader cases (`vs_6_0`, `ps_6_0`, `cs_6_0`, invalid syntax, unsupported profile, invalid entry, missing include) verified live (`-spirv` reported unsupported in Windows SDK `dxc.exe`); headless UE `5.8.4` FBX import and independent reopen persistence verified in isolated `.local/EpicNativeEngineeringLab` and `.local/CharacterRealismLab`.
- **Restricted Material Policy:** Unreal Engine source archives (`EPIC-R01`, EULA), proprietary MetaHuman calibration data (`EPIC-R09`), unlicensed repos, and private URLs never leave gitignored `.local/resource-vault/`.

## Documentation

- [ARC 04.2 environmental specialists release](docs/environmental-simulation-ecosystem-engineering/arc04-2/FINAL_RELEASE_REPORT.md)

- [terrain and geometry release report](docs/terrain-geometry-engineering/FINAL_RELEASE_REPORT.md)
- [Epic Native Engineering Architecture](docs/epic-native-engineering/ARCHITECTURE.md)
- [Certification Report](docs/epic-native-engineering/CERTIFICATION_REPORT.md)
- [License Compliance](docs/epic-native-engineering/LICENSE_COMPLIANCE.md)
- [Security Model](docs/epic-native-engineering/SECURITY_MODEL.md)
- [Antigravity Installation](docs/epic-native-engineering/ANTIGRAVITY_INSTALLATION.md)
- [Remaining Gaps](docs/epic-native-engineering/REMAINING_GAPS.md)
- [Character Engineering Architecture](docs/character-engineering/CHARACTER_ENGINEERING_ARCHITECTURE.md)
- [Live bridge evidence](reports/BRIDGE_INTEGRATION_MATRIX.md)

## Synchronize the actual Antigravity installation

From the verified release checkout, build the CLI with `cargo build --release`, then run `python scripts/sync_antigravity_sdk.py preview` and `python scripts/sync_antigravity_sdk.py sync`. The supported SDK installer stages the specialist collection, and Antigravity installs it as the user-scoped `unreal-sdk-specialists` plugin. The existing SDK master skill remains separately managed. Check Antigravity registration using `python scripts/sync_antigravity_sdk.py status`. Local release receipts contain the revision, installed path and file digests.
