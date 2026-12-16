---
name: ue-sdk-quality-certification
description: "Permanent Production Studio quality certification gate for Unreal Engine 5.8+ projects, verifying build hygiene, package persistence, security invariants, performance budgets, and live PIE acceptance."
---

# UE SDK Quality Certification

Permanent Production Studio quality-gate skill for **Unreal Game Development SDK V2**.

> **Note on Archive Provenance:** `antigravity-sdk-quality-skill.zip` was not present on the host at V2 migration time. This skill is an original SDK V2 certification specification grounded in [FINAL_CERTIFICATION.md](../../../reports/FINAL_CERTIFICATION.md), [VERTICAL_SLICE.md](../../../docs/VERTICAL_SLICE.md), and the Rust `sdk-certification` crate.

## Antigravity & SDK V2 Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Associated Capability IDs:** `quality-certification-gate`, `pie-runtime-verification`, `functional-testing`
- **Execution Runtime:** Rust `uesdk benchmark run` / `uesdk benchmark report` and `sdk-mcp` certification tools, paired with `unreal-antigravity-bridge` for live editor readback and bounded PIE checks.

## Mandatory Certification Gates

Never mark an Unreal milestone, level, Blueprint, or vertical slice as `CERTIFIED` or `SUCCESS` unless every applicable gate has direct tool-verified evidence:

1. **Identity & Boundary Gate**
   - Confirm active `.uproject` path, canonical Windows path (no junction escape), and `UE 5.8.4` (`UnrealEditor.exe`) PID match via `sdk-security` / `unreal-antigravity-bridge`.
   - Refuse execution against unintended projects or non-loopback endpoints (`0.0.0.0`, `::`, LAN IPs).

2. **Build & Package Persistence Gate**
   - C++ plugins/modules compile cleanly against UE 5.8.4 (`RunUAT BuildPlugin` or UnrealBuildTool) with zero errors.
   - All modified `.uasset` and `.umap` packages pass clean save checks (`is_dirty == false`), editor readback, and independent on-disk byte/file verification.
   - Reopen saved maps or verify package state after save before claiming persistence.

3. **Security & Zero-Cost Policy Gate**
   - No unreviewed upstream scripts, `.claude-plugin` hooks, or unlicensed content in active skill bundles.
   - No paid external APIs or credentialed remote endpoints (`₹0` budget).
   - Guarded mutations enforce operator approval and leave reversible rollback checkpoints.

4. **Bounded Play-In-Editor (PIE) Gameplay Gate**
   - Launch bounded PIE with explicit timeout (`<= 60s` per scenario) and zero uncaught runtime errors.
   - Verify concrete gameplay signals (movement, collision/overlap, scoring, health/damage, state transitions, AI/NPC patrol, physics interaction) via structured readback or deterministic telemetry markers—never accept an empty PIE start/stop smoke test as gameplay proof.

5. **Performance & Regression Gate**
   - Measure startup time, memory footprint, MCP request latency, and error recovery via `sdk-telemetry` and `sdk-certification`.
   - Compare Rust V2 vs Python V1 parity without fabricating timings.

## Failure & Reporting Protocol

- Report `SUCCESS` only when every gate passes with observed evidence.
- Report `PARTIAL`, `BLOCKED`, or `FAILED` with exact step, tool error, root cause, persisted state, and smallest concrete remediation.
- Never substitute Sentinel Arena results for an independent project benchmark (such as Project Blacksite).
