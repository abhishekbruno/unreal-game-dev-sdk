---
name: ue-physics-performance-validation
description: "Optimize, debug and validate physics in Unreal Engine 5.8: physics LOD and sleeping, adaptive solver resolution, CCD and substepping strategy, CPU/GPU allocation, memory budgets, deterministic replay, Chaos Insights/VD debugging, automated physics validation gates and hardware-tier quality settings for i5-class laptop hardware."
---

# UE Physics Performance and Validation

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Physics quality specialist: keep every physics system inside its frame/memory budget on the target hardware, diagnose solver/jitter/tunnelling/determinism failures, and gate changes with automated validation — the cross-cutting skill every other physics skill defers performance and correctness questions to.
- **Associated Capability IDs:** `physics-budget-estimate` (executable Rust kernel: workload/tier estimation), `physics-consistency-verify` (executable Rust kernel: pre-flight document verification)
- **Execution Route:** `RUST_NATIVE` for offline estimation/verification; `UNREAL_CPP`/Editor/profiling tools for native measurement.
- **Primary MCP Tools:** `physics_budget_estimate`, `physics_consistency_verify`
- **Offline Maturity:** L2 knowledge + L3 executable kernels + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** every physics skill in the SDK; `ue-profiling-and-optimization` (measured telemetry workflow), `ue-mass-entity` (culling/pooling at scale), `ue-world-level-streaming` (activity levels), `ue-chaos-engineering` (solver settings), `ue-world-simulation-state` (determinism/replay), `ue-testing-debugging` (automation framework).

## When To Activate

Activate for physics optimization, physics performance, physics LOD, solver stability at scale, CCD, substepping, physics budget, low-memory/GPU physics, destruction optimization, physics debugging (jitter/tunnelling/explosions), deterministic physics/replay, Chaos Insights, automated physics validation, or hardware-tier physics quality settings.

## The two-kernel workflow

1. **Plan offline:** `physics_budget_estimate` — workload (bodies/constraints/particles/fragments/fluid + iterations/substeps/fps) → per-subsystem ms estimates + memory + fits/over + reduction recommendations per tier (low/medium/high/cinematic/offline). All outputs are **estimates** (coefficients documented in the kernel), never measurements.
2. **Pre-flight verify:** `physics_consistency_verify` — body documents (mass/density plausibility, friction/restitution ranges, duplicate names, kinematic rules, mass budgets) → errors/warnings before any native authoring.
3. **Measure natively:** Unreal Insights + `stat physics`/`stat physicsVerbose`, Chaos Insights, `ChaosVD` — the only source of *measured* numbers. Compare measured vs estimated; recalibrate expectations (not the kernel coefficients) per project.

## Physics optimization levers (ordered by payoff)

1. **Don't simulate what nobody sees:** World Partition/activity levels disable far cells; Mass Entity/culling for debris; PoD for props. The cheapest body is the one never spawned.
2. **Sleeping:** Chaos sleeping puts settled bodies to ~zero cost; tune sleep thresholds (velocity/energy) so rubble sleeps fast; wake on contact/impulse only.
3. **Physics LOD:** reduce collision complexity with distance (simple proxies, fewer fragments, lower-particle cloth); per-level collision profiles (`SetPerLevelCollisionProfileNames`) stop shard-vs-shard solving.
4. **Iteration/substep budget:** `FChaosSolverConfiguration::PositionIterations`/`VelocityIterations` — convergence is sublinear; 8/4 is a sane start, 4/2 for crowds; substeps only where stability demands (kernel `physics_stability_check` says where).
5. **CCD selectively:** continuous collision detection for fast small bodies (bullets, crashed debris) only; global CCD is a massive cost. UE 5.8: `ChaosRigidPhysicsAsync` + per-body CCD settings.
6. **Break pacing:** `PerAdvanceBreaksAllowed`/reschedule limit spreads destruction spikes across frames; async breaking (`ChaosRigidPhysicsAsync`) moves work off the game thread.
7. **Bake/caching:** Chaos Cache / GeometryCollectionCache / NiagaraSimCaching for hero sequences — deterministic and zero runtime solve.
8. **Memory:** fragment meshes dominate (kernel: ~4 KB/fragment estimate); pool debris, shrink oldest/least-visible rubble first, cap active counts per cell.

## CPU/GPU allocation (5.8 reality)

- Chaos rigid/cloth/flesh solving: **CPU** (multi-threaded where enabled; `ChaosRigidPhysicsAsync`, solver worker threads).
- Niagara Fluids / particle-heavy effects: **GPU** (compute) — the 4 GB VRAM laptop GPU is the binding constraint for fluid particle counts.
- Geometry/fragment processing: Dataflow/Geometry Flow can offload graph work; Nanite handles fragment *rendering* cost, not physics.
- Rule: budget CPU ms and GPU ms separately (`physics_budget_estimate` gives CPU-side estimates; fluid term is GPU-flavoured — validate both natively).

## Hardware tiers (reference: i5-11400H-class 6C/12T, RTX 2050 4 GB, 16 GB RAM, UE 5.8.4, Windows)

| Tier | Active rigid bodies | Fragments | Cloth/Flesh particles | Fluid particles | Iterations (pos/vel) | Substeps | Strategy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Low | ≤ 300 | ≤ 300 | ≤ 5k | 0 (baked/none) | 4/2 | 1 | bake hero, cull hard, sleep fast |
| Medium | ≤ 2,000 | ≤ 1,500 | ≤ 20k | ≤ 100k | 8/4 | 1 | default shipping tier |
| High | ≤ 6,000 | ≤ 4,000 | ≤ 50k | ≤ 250k | 8/4 | 1–2 | richer scenes, async breaking on |
| Cinematic | hero-only | hero-only | hero-only | ≤ 500k | 12/6 | 2 | cutscene quality, baked where possible |
| Offline | unlimited | unlimited | unlimited | unlimited | 16/8 | 2–4 | pre-bake/cache for deterministic renders |

Counts are planning envelopes (kernel coefficients), not guarantees — validate per level with native profiling. Additional spend: ₹0 (no new hardware required).

## Deterministic replay and simulation

- Sources of nondeterminism: engine-global RNG, float non-associativity across CPUs, async scheduling, frame-rate-dependent logic.
- Controls: world simulation RNG (Philox/CounterRandom, `ue-world-simulation-state`), fixed physics timestep policy, seeded break/debris randomness, avoid frame-delta-dependent forces.
- Chaos is deterministic *per machine/configuration* in practice; cross-machine replay divergence is expected for cascades — design replays around seeds + recorded inputs, not bit-exact cross-hardware state.
- Kernel contribution: `physics_budget_estimate`/`physics_consistency_verify` fingerprints (SHA-256) make offline planning runs reproducible and comparable across revisions.

## Debugging playbook

| Symptom | First checks | Tools |
| --- | --- | --- |
| Jitter/vibration | stability margins (`physics_stability_check`), depenetration velocity, sleep thresholds, iteration count | Chaos Insights |
| Tunnelling | velocity vs thickness, CCD on fast bodies, substeps, collision profiles | trace debug draw |
| Explosions | mass ratios, stiff constraints, restitution > 0.9 on heavy bodies, spawn overlaps | `physics_consistency_verify` + stability kernel |
| Frame spikes on break | break events/frame (`PerAdvanceBreaksAllowed`), async breaking, debris spawn cost | `stat physics`, Insights timers |
| Memory growth | rubble accumulation, RT/deformation buffers, fragment counts | memory profiler, budget kernel memory term |
| Cascade divergence | RNG seeding, timestep policy, async vs sync solver | replay logs + fingerprints |
| Wrong material feel | combine rules, wet/temperature state swaps | `ue-material-physics-engineering` pair tests |

## Automated validation gates (CI/automation framework)

1. **Document gate:** every physics document passes `physics_consistency_verify` (errors block) in CI.
2. **Budget gate:** level physics workloads pass `physics_budget_estimate` at the shipping tier (fits + ≥ 15% headroom) — run as a data validation job, no editor needed.
3. **Stability gate:** constraint inventories (vehicles, ropes, buoyancy) pass `physics_stability_check` (no errors).
4. **In-engine gate (operator-approved session):** smoke test per hero destruction/vehicle/fluid scene — no assert/crash, solver ms within measured budget, save/load round-trip clean.
5. **Regression fingerprints:** offline kernel reports fingerprinted; a changed fingerprint means changed physics parameters — review the diff deliberately.

Gate definitions live in `schemas/validation-gates.schema.json`; wiring into `ue-testing-debugging` automation patterns.

## Failure Diagnosis (kernel-level)

- `physics_budget_estimate` says over-budget: apply its recommendations in order (iterations → substeps → fragment/cloth/fluid LOD → baking); re-run.
- `physics_consistency_verify` mass/density mismatch warnings: bounding-box volume overestimates for non-convex shapes — adjust density expectation or mass, don't ignore systematically.
- Stability kernel recommends substeps but frame budget can't pay: reduce stiffness (feel change) or switch formulation (XPBD compliance) — never ship an unstable constraint.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
