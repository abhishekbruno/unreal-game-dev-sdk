# Physics Optimization Principles

## The cost model (what actually costs)

Per-frame physics cost ≈ Σ over active systems:

- **Broadphase:** ~O(n log n) in body count; cheap until tens of thousands.
- **Narrowphase:** contact generation scales with *collision complexity* (triangle counts, proxy quality) × overlap count — the dominant hidden cost. Simple proxies (boxes/capsules/convexes) are 10–100x cheaper than trimesh.
- **Solve:** iterations × (bodies + constraints + contacts); convergence sublinear in iterations — diminishing returns past ~8 position iterations.
- **Particles (cloth/flesh/fluid):** per-particle × iterations (CPU) or per-particle GPU work; fluid is VRAM + compute bound.
- **Destruction events:** breaking is bursty — clustering, mesh swaps, event dispatch spike frames; pacing spreads them.
- **Memory:** fragment meshes + physics state + deformation RTs; on 16 GB systems this binds before CPU does in dense scenes.

## Lever order (payoff vs effort)

1. **Culling/disablement** (World Partition, activity levels, Mass Entity): zero simulation cost for unseen content. Biggest lever, least fidelity loss.
2. **Sleeping:** settled bodies cost ~nothing; tune thresholds so rubble sleeps in <1 s; wake selectively.
3. **Collision proxy simplification:** convex/box proxies instead of trimesh; per-level profiles (shards stop colliding); this is usually the single biggest solver win in destruction scenes.
4. **Iteration discipline:** 8/4 default, 4/2 for crowds; measure before raising.
5. **Substep discipline:** only where stability demands (kernel-computed); substeps multiply *all* solver costs.
6. **CCD targeting:** fast small bodies only.
7. **Baking/caching:** hero sequences, deterministic moments, low-tier fallbacks.
8. **Async/offload:** ChaosRigidPhysicsAsync, Dataflow graph work, GPU particles.

## Stability vs performance tension

Every stability fix (substeps, iterations, softer constraints) costs performance; every performance cut (fewer iterations, stiffer constraints, CCD off) risks stability. The resolution protocol:

1. Kernel stability check defines the *minimum* stable configuration.
2. Kernel budget check defines what the hardware can afford.
3. If minimum-stable > affordable: change the *formulation* (XPBD compliance instead of stiff springs, softer content, fewer bodies), not the numbers. Shipping an unstable constraint to hit budget is always the wrong trade.

## Determinism engineering

- Fixed timestep policy for physics-affecting logic (fixed-step simulation patterns from `ue-world-simulation-state`).
- Seeded randomness everywhere (world simulation RNG, never engine globals).
- Avoid frame-delta-dependent forces/impulses.
- Record inputs + seeds for replay; accept cross-hardware cascade divergence as inherent (design around it: replay from seed + inputs, verify qualitative match).
- Kernel fingerprints (SHA-256) track offline parameter changes deterministically.

## Measurement discipline

- Estimates (kernel) guide design; measurements (Insights, `stat physics`, Chaos Insights, memory profilers) certify.
- Always record: hardware tier, solver settings, content counts, measured ms/MB — per scene, per build.
- Recalibrate expectations when measured diverges from estimated by >2x systematically (content-specific, not a kernel bug).

## Memory budgets (16 GB system planning)

- Editor + engine baseline eats 6–10 GB; game at runtime targets ≤ 8 GB total.
- Physics-relevant allocations: fragment meshes (~4 KB/fragment estimate), body state (~1.5 KB/body), cloth/flesh particles (~0.2–0.4 KB/particle), fluid particles (~0.1 KB/particle), deformation RTs (tiled, 16-bit).
- Rules: cap active fragments per cell; pool + shrink rubble; tile RTs by cell; cache (don't duplicate) baked data.

## Validation gate design

- Gates must run without the editor where possible (kernel tools are offline/CI-friendly).
- In-engine gates are operator-approved sessions (never automated against production projects).
- Fingerprint diffs are review triggers: a physics parameter change that alters a fingerprint must be an intentional, documented change.