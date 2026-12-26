# Native Physics Profiling and Debugging (UE 5.8.4)

Tools and touchpoints verified against the local engine install (read-only) and standard UE 5.8 practice. No engine source copied.

## Profiling

| Tool | What it measures | Notes |
| --- | --- | --- |
| `stat physics` / `stat physicsVerbose` | solver time, body/contact counts, sleep stats | In-engine console; quick iteration |
| Unreal Insights | CPU/GPU timers, frame breakdown, memory | The certification tool for measured budgets |
| Chaos Insights (`Plugins/Experimental/ChaosInsights`) | Chaos solver internals: bodies, constraints, contacts, break events | Physics-specific trace view |
| `ChaosVD` (`Plugins/Experimental/ChaosVDEngine`/VD plugins) | Visual solver debug: shapes, contacts, velocities, constraints | Jitter/tunnelling diagnosis |
| Memory profiler | Allocation growth (rubble, RTs, caches) | 16 GB system discipline |
| `uesdk benchmark run` (this SDK) | Offline kernel benchmark suite | Regression tracking for kernel tools |

## Solver settings touchpoints

- `AChaosSolverActor::Properties` → `FChaosSolverConfiguration`: `PositionIterations`, `VelocityIterations`, `ProjectionIterations`, collision push-out velocities, clustering, `FChaosSolverDestructionSettings` (break pacing), generated-data toggles + filter settings.
- `UPhysicsSettings` (project settings): global defaults, sleeping, substepping policy, solver thread counts.
- `ChaosRigidPhysicsAsync` (Experimental plugin): async breaking/solver work — enable for destruction-heavy levels.
- Per-body: `FBodyInstance` (mass, damping, auto-expand, CCD flags), `UPrimitiveComponent` physics state.

## Debug draw

- Geometry Collection debug draw actor (levels, anchors, connections).
- Chaos debug draw component/subsystem (`ChaosDebugDrawComponent.h`, `ChaosDebugDrawSubsystem.h` in ChaosSolverEngine).
- Collision/trace visualization (`ue-physics-collision` patterns).
- Constraint/joint visualization via Physics Control operator viewer (`OperatorViewer.h`).

## Automated validation hooks

- `ue-testing-debugging` automation patterns: smoke tests, screenshot/regression captures, log asserts.
- Kernel gates (offline, CI-friendly): `physics_consistency_verify` (documents), `physics_budget_estimate` (level workloads), `physics_stability_check` (constraint inventories).
- CLI integration: `crates/sdk-cli/tests/integration_tests.rs` exercises MCP stdio tool calls end-to-end; extend with physics fixtures when kernel inputs change.
- Release-binary routing: `target/release/uesdk.exe native route --prompt ...` verifies router behaviour (pytest suite).

## Common failure → tool mapping

| Failure | Tool sequence |
| --- | --- |
| Jitter | Chaos Insights (contacts/velocities) → stability kernel → depenetration/sleep settings |
| Tunnelling | trace debug draw + velocity check → CCD/substep policy → collision profiles |
| Break spikes | Insights timers (break events) → `PerAdvanceBreaksAllowed` → async breaking |
| Memory growth | memory profiler + budget kernel memory term → rubble shrink policy → RT tiling |
| Determinism drift | replay logs + fingerprints → RNG audit → timestep policy |

## Hardware reference notes (this SDK's target)

- Reference dev hardware: 6C/12T laptop CPU (i5-11400H class), RTX 2050 4 GB VRAM laptop GPU, 16 GB RAM, Windows, UE 5.8.4.
- All kernel budget coefficients are calibrated to this class as *estimates*; other hardware needs its own measurement pass.
- No additional spend (₹0): tiers exist so the same content ships across hardware classes without new hardware.