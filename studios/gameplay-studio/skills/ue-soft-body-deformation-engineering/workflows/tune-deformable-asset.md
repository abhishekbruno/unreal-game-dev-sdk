# Workflow: Tune a Deformable Asset

From "this object should squish" to a stable, budgeted native deformation setup.

## Phase 1 — Choose the mechanism

1. Answer in order:
   - Skeletal-attached secondary motion? → Physics Control (or morph targets).
   - One-shot authored deformation? → morph targets + animation.
   - Surface-only displacement (dents, craters)? → vertex animation / Geometry Script (see `ue-granular-simulation-engineering` for terrain surfaces).
   - Volumetric interactive? → Chaos Flesh.
   - Sheet-like interactive? → Chaos Cloth (character garments → `ue-chaos-cloth-and-flesh`).
   - Destructive tearing? → plan a swap-to-debris (`ue-fracture-engineering`), not continuous tearing.
2. Record the choice and the reason in the asset document.

## Phase 2 — Gather parameters

3. Material class from `physics_material_validate` (or `ue-material-physics-engineering`): young's modulus, damping/loss, plasticity, tearing threshold.
4. Map: E → stiffness/compliance; loss factor → damping (target ζ ≈ 0.2–0.5); tearing threshold → constraint removal or swap trigger.
5. Estimate particle budget: surface area × resolution for cloth; volume × tet density for flesh. Check `physics_budget_estimate` (cloth/flesh particle counts) at the target tier.

## Phase 3 — Offline stability check

6. Enumerate the dominant constraints (stretch, bend, volume, attachment) as spring-equivalents: stiffness (N/m), damping, masses, rest lengths, XPBD compliance where the native solver exposes compliance.
7. `physics_stability_check` with the intended timestep (typically 1/30 or 1/60 s) and substeps.
8. Resolve errors (unstable constraints) and warnings (mass ratio, damping) before touching the engine.
9. Note `recommended_substeps` for the native solver settings.

## Phase 4 — Native setup (operator-approved editor session)

10. Chaos Flesh: import → tetrahedralize (TetMeshing) → clean tets → FleshAsset → FleshComponent; add vertex/skeletal constraint Dataflow nodes; set volume stiffness, damping.
    Chaos Cloth: cloth asset (cards, stitching, thickness) → config (`TotalMass`/`UniformMass`/`MinPerParticleMass`, bending elements, `BucklingRatio`, `VolumeStiffness`, geodesic distances) → collision iterations.
    Physics Control: operator graph (rigid bodies, constraints, forces) → `UPhysicsControlComponent` → anim node integration.
11. Apply recommended substeps/iterations; enable Chaos Insights debug draw for first-pass tuning.

## Phase 5 — In-engine tuning

12. Playtest deformation feel: squish amount, recovery speed, ringing.
13. Adjust: stiffness/compliance (shape), damping (ringing), iteration count (accuracy vs cost), collision margin (inflation/tunnelling).
14. Re-run `physics_stability_check` after any stiffness/mass change that moves dt·ω near 2.

## Phase 6 — Verify and ship

15. `stat physics` / Chaos Insights: solver ms within budget; particle count within Phase 2 estimate.
16. Edge cases: extreme poses (flesh self-intersection), multiplayer (deformed state replication strategy), save/load (deformables usually reset — document it).
17. Cache hero sequences (ChaosCache/FleshComponentCacheAdapter) if deterministic playback matters.
18. Record final parameter set + measured ms (distinguish from kernel estimates) in the asset document.