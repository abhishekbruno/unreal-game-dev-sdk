---
name: ue-source-governance
description: "Enforce 57-archive provenance, SHA-256 deduplication, license classification, EULA/PII scanning, and GitHub publication gates."
---

# ue-source-governance

- **Studio:** `production-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK security & resource-vault framework)
- **Associated Capability ID:** `governance-provenance-publication-gate`

## Purpose & Scope
Enforce 57-archive provenance, SHA-256 deduplication, license classification, EULA/PII scanning, and GitHub publication gates.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** 57-archive audit classified 17 restricted/quarantined items and 2 duplicate pairs.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Human legal review remains required before changing any upstream license classification.
