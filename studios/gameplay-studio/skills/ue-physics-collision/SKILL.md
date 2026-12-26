---
name: ue-physics-collision
description: "Use when setting up collision channels and profiles, running line/sweep/overlap queries, wiring hit and overlap events, or simulating rigid bodies in Unreal Engine C++. Also use when the user mentions 'collision channel', 'collision profile', 'LineTraceSingleByChannel', 'SweepSingleByChannel', 'OverlapMultiByObjectType', 'FHitResult', 'FCollisionQueryParams', 'FCollisionShape', 'OnComponentHit', 'OnComponentBeginOverlap', 'SetCollisionProfileName', 'SetSimulatePhysics', 'AddRadialImpulse', 'ragdoll', 'Chaos solver', 'ECC_GameTraceChannel1', or 'my overlap never fires'. For component attachment, see ue-actor-component-architecture; for capsule floor checks, see ue-character-movement."
---

## Antigravity & SDK V2 Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Adapted from `quodsoler/unreal-engine-skills` (`MIT License`, Copyright (c) 2025 quodsoler)
- **Associated Capability IDs:** `physics-collision-and-handles`
- **Discovery & Invocation:** Discover capabilities before execution via `uesdk capabilities list` or the `sdk-mcp` gateway (`list_capabilities`, `inspect_capability`). Do not assume live Unreal write execution for `KNOWLEDGE_ONLY` capabilities.
- **Safety & Approval:** Never issue unguarded Unreal mutations. Route scene, asset, and Blueprint writes through the Rust `sdk-mcp` execution gateway and `unreal-antigravity-bridge` with project identity verification, dirty-package checks, and explicit operator approval.
- **Verification & Failure Handling:** After any mutation or C++/Python build step, verify saved packages on disk, editor readback, or bounded PIE telemetry. On identity mismatch, dirty-world block, or timeout, abort cleanly without replaying uncertain writes.

# UE Physics & Collision

Target engine: **UE 5.8**. APIs below are verified against the 5.8 headers; older forms are listed under "Deprecated — do not use".

Collision and physics live in the `Engine` module (`UPrimitiveComponent`, `UWorld` queries, `FHitResult`, `UCollisionProfile`) and the `PhysicsCore` module (`FCollisionShape`, `UPhysicalMaterial`, `FBodyInstanceCore`, `ECollisionTraceFlag`, `EPhysicalSurface`). The simulator itself is Chaos (`Chaos` / `ChaosSolverEngine` modules); destruction adds `GeometryCollectionEngine` and `FieldSystemEngine`. Most gameplay code only needs `"Engine"` and `"PhysicsCore"` in `Build.cs`.

## Context

Read `.agents/ue-project-context.md` if it exists (module names, conventions, enabled plugins, GAS/networking setup). Do not stop if it is missing.

Identify the area from the request and the codebase. Ask only when two plausible readings would produce different code.

| Request is about… | Go to |
|---|---|
| Channels, profiles, `DefaultEngine.ini`, responses | [Collision Channels and Profiles](references/collision-engineering-guide.md#collision-channels-and-profiles) |
| Line traces, sweeps, overlap queries, async traces | [Trace Sweep and Overlap Queries](references/collision-engineering-guide.md#trace-sweep-and-overlap-queries) |
| Reading what a query hit | [FHitResult](references/collision-engineering-guide.md#fhitresult) |
| `OnComponentHit`, `OnComponentBeginOverlap`, wake/sleep | [Collision Events](references/collision-engineering-guide.md#collision-events) |
| Rigid bodies, impulses, forces, mass, damping, sleeping | [Physics Bodies and Forces](references/collision-engineering-guide.md#physics-bodies-and-forces) |
| Joints, radial force fields, ragdolls | [Constraints Radial Force and Ragdolls](references/collision-engineering-guide.md#constraints-radial-force-and-ragdolls) |
| Friction, restitution, surface types | [Physical Materials](references/collision-engineering-guide.md#physical-materials) |
| Solver settings, substepping, CVars, physics-thread ticks | [Chaos Solver and Async Physics](references/collision-engineering-guide.md#chaos-solver-and-async-physics) |
| Replicated physics, resimulation, predictive interpolation | [Network Physics](references/collision-engineering-guide.md#network-physics) |

- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
