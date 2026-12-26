# Workflow: Floating Objects and Fluid-Solid Interaction

From "objects interact with water" to a stable, budgeted native fluid setup.

## Phase 1 — Place the water

1. Run hydrology offline (`terrain_hydrology_analyze` on the terrain heightfield) → river cells, depressions, outlets.
2. Place Water plugin bodies where flow says: ocean (coast), lake (basins), river (spline along flow accumulation). Carve channels first if needed (`ue-terrain-erosion-simulation`).
3. Configure waves (Gerstner params, wind) and collision components; set exclusion volumes to trim sim regions; enable HLOD/streaming.

## Phase 2 — Choose interaction mechanisms

4. Floating/swimming objects → Buoyancy plugin or `UBuoyancyComponent` (buoyancy volume per object, drag, angular drag).
5. Dynamic fluid moments (pour, splash, flood, dam break) → Niagara Fluids effect type; budget particles via `physics_budget_estimate` fluid term at target tier.
6. Deterministic hero moments → NiagaraSimCaching or baked shallow water (`BakedShallowWaterSimulationComponent`).
7. Wet-surface response → moisture channels (`ue-granular-simulation-engineering`), wet friction tables (`ue-material-physics-engineering`).

## Phase 3 — Stability check (offline)

8. Model waterline buoyancy as spring constraints (stiffness from waterline spring setting, masses from object/fluid displaced mass).
9. `physics_stability_check` at the target timestep/substeps → fix unstable waterline springs (substeps or softening), check mass ratios (heavy object on light float → compound).
10. Record recommended substeps for the native buoyancy/solver settings.

## Phase 4 — Native setup (operator-approved editor session)

11. Buoyancy: add component/volume to floating actors; tune drag (linear + quadratic), angular drag; couple wave orbital velocity for drift.
12. Niagara Fluids: author effect type (effect type assets in the plugin content), spawn rates, obstacle coupling; sample water velocity via `NiagaraDataInterfaceWater` for wake/spray.
13. Fluid → destructible coupling: impact velocity/area → strain injection (`ue-chaos-destruction-engineering`) for water-breakable moments.
14. Fluid → vehicle coupling: hull drag/lift params (`ue-vehicle-physics-engineering` boat handling).

## Phase 5 — Verify

15. Floating stability: objects settle at correct submerge fraction (density ratio), no jitter at waterline, stable rotation.
16. Splash/foam: particles collide with ground/objects (no pass-through), budgets within GPU profile (`stat GPU`, Unreal Insights).
17. Flow: baked shallow water recedes/drains as intended; rivers follow hydrology placement.
18. Persistence: fluid-affecting state (wetness, flood level, object positions) saved via `ue-world-simulation-state`; deterministic moments replay from cache.
19. Multiplayer: document which fluid-affecting state replicates (`ue-networking-replication`).