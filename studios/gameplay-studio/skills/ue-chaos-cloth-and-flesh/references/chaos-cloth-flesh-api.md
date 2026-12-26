# Chaos Cloth and Flesh API (UE 5.8.4, verified)

Verified against local engine headers/plugins; no engine source copied.

## ChaosClothConfig (non-exhaustive, verified field names/defaults)

`Plugins/ChaosCloth/Source/ChaosCloth/Public/ChaosCloth/ChaosClothConfig.h`:

| Field | Default | Notes |
| --- | --- | --- |
| `UniformMass` | 0.00015 | per-particle mass (kg) |
| `TotalMass` | 0.5 | total garment mass mode |
| `Density` | 0.35 | density mode |
| `MinPerParticleMass` | 0.0001 | guard for thin/high-res meshes |
| `bUseBendingElements` | false | bending elements (quality vs cost) |
| `BucklingRatio` | 0.0 | bending buckling behaviour |
| `VolumeStiffness` | 0.0 | volume preservation |
| `bUseGeodesicDistance` | true | geodesic bending distances |
| `ShapeTargetStiffness` family | — | shape-target constraints |

Mass model: uniform vs total-mass driven with a minimum particle mass — thin meshes need the
`MinPerParticleMass` guard or they behave like smoke.

## Chaos Flesh

- `UFleshComponent` (`Plugins/Experimental/ChaosFlesh/Source/ChaosFleshEngine/Public/ChaosFlesh/FleshComponent.h`)
  + `UFleshAsset` (`FleshAsset.h`): tetrahedralized volumetric flesh.
- Dataflow constraint nodes (`ChaosFleshNodes/Public/Dataflow/`): `ChaosFleshVertexConstraintNode`,
  `ChaosFleshSkeletalMeshConstraintNode` (pin flesh to skeleton), `ChaosFleshMakeFleshAssetNode`,
  `ChaosFleshGetFleshAssetNode`, `ChaosFleshFleshAssetTerminalNode`.
- `FleshComponentCacheAdapter` (`ChaosFleshEngine/Public/ChaosCache/`): ChaosCache baked playback.
- Tetrahedralization: `TetMeshing` toolset at import; clean tets (no inverted/sliver) before simulating.
- Budget: flesh ≈ 1.5x cloth cost per particle per iteration (kernel coefficients); keep non-hero
  flesh to a few thousand particles.

## Physics Control (skeletal secondary motion)

`Plugins/Animation/PhysicsControl`: `UPhysicsControlComponent`, operator graphs,
`AnimNode_RigidBodyWithControl` — cheap animated constraint-driven motion (horns, tails, straps).

## Stability rules (shared kernel)

- Explicit spring limit `dt·ω < 2` (ω = sqrt(k/μ)); XPBD compliance sizing α̃ = Δt²/compliance;
  damping ratio ζ targets; mass ratios ≤ 10:1. Run `physics_stability_check` before tuning in-engine
  (owned by `ue-soft-body-deformation-engineering`).

## Coordination

- Character cloth/flesh pipeline (MetaHuman, garments, leader poses): this skill.
- General deformables (non-character soft bodies, FEM concepts, tearing, runtime mesh deformation):
  `ue-soft-body-deformation-engineering`.
- Granular surface deformation (snow as ground, not garment): `ue-granular-simulation-engineering`.
- Performance budgets: `ue-physics-performance-validation` (`physics_budget_estimate` cloth/flesh terms).