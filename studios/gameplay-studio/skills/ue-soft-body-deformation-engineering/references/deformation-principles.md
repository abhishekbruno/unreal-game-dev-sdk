# Deformation Simulation Principles

## Position-Based Dynamics family

PBD and XPBD (Müller et al.; the PositionBasedDynamics reference implementations are the canonical open survey) integrate by:

1. predicting positions `p* = p + v·dt` (external + constraint forces as velocity);
2. iterating: project `p*` onto each constraint (distance, bending, volume, attachment, collision);
3. updating velocity `v = (p* - p)/dt`, applying damping.

XPBD replaces raw stiffness with **compliance** `α̃ = Δt²/compliance`, so behaviour is (nearly) substep-independent — stiffer constraints converge with more iterations rather than exploding. This is the formulation behind most modern game deformables, and why "stiffness" sliders in game engines behave differently from spring constants.

**When to use which:**
- distance constraints + bending → cloth, ropes, soft shells;
- shape matching (align particles to best-fit rest transform) → cheap volumetric feel, foam, blobby characters;
- corotational linear FEM (tetrahedral elements) → high-fidelity elasticity, anisotropic materials, plasticity (research-grade, offline or hero-only);
- mass-spring → legacy/educational; cheap but stiffness-tuned and unstable at large dt — avoid for shipping quality.

## Stability and convergence rules

- **Explicit spring limit:** `dt · ω < 2`, `ω = sqrt(k/μ)`. At 60 Hz (dt = 16.7 ms) a 1 kg pair of bodies supports k up to ~μ·(2/dt)² ≈ 7100·μ N/m before explosion. Above that: substeps, implicit treatment, or XPBD.
- **Substep recommendation:** keep `dt_sub · ω_max ≤ 0.8` for headroom (the kernel's rule).
- **Damping ratio:** `ζ = c / (2·sqrt(k·μ))`. ζ < 0.02 → visible ringing; ζ ≈ 0.3 → game-feel default; ζ > 1 → overdamped (slow, dead).
- **Mass ratios:** iterative solvers converge poorly above ~10:1 between connected bodies. Rebalance masses, use compounds, or raise iterations.
- **Collision stiffness:** soft bodies need collision projection *inside* the constraint loop; too few iterations → tunnelling; too-thick collision margins → visible inflation.

## Cloth specifics

- Stretch vs bending vs shear stiffness are separate knobs; real fabric is stretch-stiff, bend-compliant. `bUseBendingElements` + `BucklingRatio` model bending without over-stretching.
- Geodesic distances (`bUseGeodesicDistance`) improve bending quality on curved rest shapes at moderate cost.
- Self-collision is the expensive part; disable for non-hero garments, enable with reduced iterations for hero capes.
- Mass model: `TotalMass`/`UniformMass`/`MinPerParticleMass` — thin high-res meshes need the minimum particle mass guard or they behave like smoke.

## Flesh/volumetric specifics

- Tetrahedralize at import; bad tets (inverted/slivers) → unstable energy → jitter. Clean the mesh first (`ue-mesh-topology-and-uv-engineering`).
- Volume preservation: `VolumeStiffness` or tetrahedral energy; without it, flesh flattens like a pancake under load.
- Skeletal attachment: vertex/skeletal constraint nodes pin flesh to bones; blend weights control how much the skeleton drives the volume.
- Cache what you can: ChaosCache/FleshComponentCacheAdapter for deterministic hero sequences.

## Tearing and plasticity (native reality check)

Chaos Cloth/Flesh are elastic-first. Native tearing options:
- constraint removal on strain thresholds (custom component logic reading constraint strain);
- swap-to-debris: when strain exceeds a threshold, despawn the deformable and spawn fractured rigid pieces (`ue-fracture-engineering`);
- morph-based plasticity: authored dent meshes blended by impact location (cheap, controllable, no solver plasticity).

True continuous cutting/tearing of volumetric meshes is not a native 5.8 feature — plan swaps or authored systems.

## Performance envelope (reference hardware planning estimates)

- Cloth: ~10k particles at 4–8 iterations ≈ low single-digit ms on a laptop CPU; self-collision can double it.
- Flesh: ~1.5x cloth per particle; tetrahedral constraints scale with volume, not surface.
- Physics Control: bone-level, negligible; prefer it for secondary motion on skeletal meshes.
- Morph targets: memory-bound (per-target vertex cost), zero solver cost.
Always budget with `physics_budget_estimate` and validate with native profiling (`stat physics`, Chaos Insights, Unreal Insights).