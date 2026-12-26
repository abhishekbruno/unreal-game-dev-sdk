---
name: ue-soft-body-deformation-engineering
description: "Engineer deformable and soft-body simulation in Unreal Engine 5.8: PBD/XPBD principles, Chaos Flesh and Chaos Cloth configuration, FEM and shape-matching concepts, tearing, runtime mesh deformation (morph/vertex animation/Geometry Script), stability checks and material-driven elasticity, with offline constraint stability analysis."
---

# UE Soft-Body and Deformation Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Deformable-body specialist: choose and tune the right deformation mechanism per asset (Chaos Flesh, Chaos Cloth, Physics Control, morph/vertex animation, Geometry Script dynamic mesh), keep solvers stable (dt·ω < 2, XPBD compliance vs substeps), and express material elasticity/plasticity/tearing convincingly within budget.
- **Associated Capability IDs:** `physics-stability-check` (executable Rust kernel), plus coordination with `ue-chaos-cloth-and-flesh` (character-specific cloth/flesh), `ue-material-physics-engineering` (elasticity inputs)
- **Execution Route:** `RUST_NATIVE` for stability analysis; `UNREAL_CPP`/Editor for all native simulation.
- **Primary MCP Tools:** `physics_stability_check`
- **Offline Maturity:** L2 knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-chaos-cloth-and-flesh` (MetaHuman/character cloth & flesh pipeline), `ue-physics-constraints-engineering` (joints, ropes, Physics Control operators), `ue-material-physics-engineering` (E, plasticity, tearing thresholds), `ue-runtime-mesh-deformation` patterns via `ue-procedural-mesh-engineering` (DynamicMesh), `ue-networking-replication` (deformed state sync), `ue-physics-performance-validation` (particle budgets).

## When To Activate

Activate for soft body, deformable objects, jelly/rubber/cushion behaviour, XPBD, position based dynamics, shape matching, FEM/finite element deformation, tetrahedral meshes, cloth simulation (non-character), tearing/cutting deformables, runtime mesh deformation, vertex animation, morph-target-driven physics, or "make this object squish/bounce/deform".

## Mechanism Selection Matrix

| Need | Native mechanism (UE 5.8.4) | Notes |
| --- | --- | --- |
| Organic body volume (creature bellies, snow piles, cushion foam) | **Chaos Flesh** (`ChaosFlesh` Experimental plugin): `UFleshComponent` + `UFleshAsset`, tetrahedralized | Particle-based volumetric; vertex/skeletal constraint nodes in Dataflow |
| Garments, flags, banners (non-character) | **Chaos Cloth** (`ChaosCloth`/`ChaosClothAsset` plugins): `UChaosClothConfig`, cloth asset + simulation | Character garments go through `ue-chaos-cloth-and-flesh` (AnimMuscle/Leader poses, KawaiiPhysics-style alternatives) |
| Limited animated deformables (horns, tails, secondary motion on skeletal meshes) | **Physics Control** plugin (`Animation/PhysicsControl`): `UPhysicsControlComponent`, operator graph, `AnimNode_RigidBodyWithControl` | Constraint-driven, cheap, art-directable |
| Pre-authored deformation (squash/stretch, impact dents) | **Morph targets** + animation/blueprint driven | Zero solver cost; best for repeatable hero moments |
| Streaming vertex deformation (footprint craters, bullet dents, tire tracks) | **Vertex Animation / custom vertex factory / Geometry Script DynamicMesh** | See `ue-granular-simulation-engineering` for surface displacement |
| Destructive tearing/cutting of deformables | Chaos Flesh + damage/tear via constraints removal; or swap to fractured rigid debris | True continuous tearing is limited natively; plan swaps |
| Offline/high-fidelity FEM | Not native at runtime — precompute (DCC/offline) or approximate with Flesh/Cloth | PolyFEM/VegaFEM-class FEM is research-grade; out of runtime scope |

**Decision rule:** skeletal-attached + small → Physics Control or morph; volumetric + interactive → Chaos Flesh; sheet-like + interactive → Chaos Cloth; one-shot authored → morph targets; surface-only → vertex displacement. Do not reach for a particle solver when a morph target or bone constraint does the job at 1/100th the cost.

## XPBD/PBD Foundations (what the native solvers are doing)

- **PBD/XPBD** integrates by projecting positions onto constraints each substep; XPBD adds compliance `α = Δt²/compliance` making stiffness substep-independent — this is why Chaos Cloth/Flesh expose stiffness/compliance-style parameters and iteration counts.
- **Stability rule (explicit springs):** `dt · ω < 2` where `ω = sqrt(k/μ)` (μ = reduced mass). Violate it and the constraint explodes. The kernel checks this per constraint and recommends substeps.
- **Shape matching** recovers rest shape by aligning particles to a best-fit rigid transform — the standard cheap "volume-ish" behaviour for games; FEM (corotational linear elements) is the high-fidelity upgrade (PositionBasedDynamics reference implementations cover both).
- **Bending:** cloth bending elements/stiffness (Chaos `bUseBendingElements`, `BucklingRatio`); flesh uses edge/area constraints. Volume preservation: `VolumeStiffness` (Chaos Cloth config) or tetrahedral energy in FEM.
- **Damping:** underdamped springs visibly oscillate (ζ < 0.02); gameplay sweet spot ζ ≈ 0.2–0.5 unless you want jelly.

## Verified ChaosClothConfig parameters (UE 5.8.4 header)

`ChaosCloth/Public/ChaosCloth/ChaosClothConfig.h` exposes (non-exhaustive): `UniformMass` (default 0.00015), `TotalMass` (0.5), `Density` (0.35), `MinPerParticleMass` (0.0001), `bUseBendingElements` (false), `BucklingRatio` (0), `VolumeStiffness` (0), `bUseGeodesicDistance` (true), `ShapeTargetStiffness` family. Mass model: either uniform per-particle or total-mass-driven with a minimum particle mass — thin meshes need `MinPerParticleMass` guards.

## Chaos Flesh (UE 5.8.4)

`ChaosFleshEngine/Public/ChaosFlesh/FleshComponent.h` (`UFleshComponent`) + `FleshAsset.h` (`UFleshAsset`); tetrahedralization at import (TetMeshing toolset); Dataflow constraint nodes: `ChaosFleshVertexConstraintNode`, `ChaosFleshSkeletalMeshConstraintNode` (pin flesh to skeleton); `FleshComponentCacheAdapter` integrates with ChaosCache for baked playback. Budget: flesh particles cost ~1.5x cloth per particle per iteration (kernel coefficients) — keep non-hero flesh under a few thousand particles.

## Stability Workflow (offline, before tuning in-engine)

1. List every spring/rope/joint-like constraint with stiffness (N/m), damping, connected masses, rest length, XPBD compliance.
2. `physics_stability_check` → per-constraint natural frequency, stability margin, damping ratio, mass-ratio warnings, recommended substeps.
3. Fix errors first (unstable constraints), then warnings (mass ratios > 10:1 → rebalance or compound bodies; overdamped → reduce damping).
4. Carry the recommended substep count into the native solver settings; re-check after any stiffness/mass change.

## Material-Driven Elasticity

Map `ue-material-physics-engineering` output to solver inputs: young's modulus → constraint stiffness/compliance; plasticity → permanent deformation via morph blend or constraint rest-length drift (native solvers are elastic-first; plasticity needs authored systems); tearing → constraint removal thresholds; damping → ζ from material loss factor. Rubber: high restitution + low stiffness (kernel class `bounce`); silicone/cushion: high damping + moderate stiffness; ice/flesh-solid: brittle → swap to fracture, don't deform.

## Failure Diagnosis

- Exploding/jittering soft body: stability margin ≥ 2 (see kernel); reduce stiffness, add substeps, or switch to XPBD compliance mode.
- Body sinks through floor: particle collision thickness/iteration count; increase collision iterations or add capsule backup.
- Cloth stretches like rubber band: bending/stiffness too low or mass too high per particle; raise stiffness or lower `TotalMass`.
- Flesh looks like jelly when it should be meaty: volume stiffness/damping up; check tetrahedral quality (inverted tets from bad import).
- Deformation not networked: replicated deformables need custom serialization (see `ue-networking-replication`); prefer Physics Control/morphs for multiplayer.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
