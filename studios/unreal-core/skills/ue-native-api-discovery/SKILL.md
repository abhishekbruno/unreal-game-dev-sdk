---
name: ue-native-api-discovery
description: "Search local SQLite FTS5 symbol index for Unreal 5.8.4 UCLASS, USTRUCT, UENUM, and header paths incrementally on 16 GB RAM."
---

# ue-native-api-discovery

- **Studio:** `unreal-core`
- **Intelligence Level:** `SCRIPT_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R002 SQLite FTS5 pattern)
- **Associated Capability ID:** `native-symbol-fts-lookup`

## Purpose & Scope
Search local SQLite FTS5 symbol index for Unreal 5.8.4 UCLASS, USTRUCT, UENUM, and header paths incrementally on 16 GB RAM.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `native_discover_engine`
- **Execution Route:** `EXTERNAL_TOOL`
- **Verification Criteria:** native_source_index.py queried CharacterMovementComponent -> 6415 symbols indexed.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Requires local Unreal installation headers; falls back to public Epic docs when unavailable.
