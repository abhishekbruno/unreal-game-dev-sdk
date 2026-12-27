---
name: ue-environmental-fluid-dynamics
description: "Select and integrate free-surface environmental fluid solvers for Unreal Engine 5.8: SPH/PBF/DFSPH, FLIP/APIC, heightfield shallow water and MPM trade-offs, local-vs-global coupling, native water interoperability and laptop-class budgets."
---

# Environmental Fluid Dynamics

## Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Free-surface fluid specialist: choose/appraise particle, grid, heightfield or hybrid solvers for rivers, floods, dam breaks, waterfalls, splashes and debris; scope gameplay coupling and GPU budgets honestly.
- **Capability IDs:** `environmental-fluid-dynamics-authoring` (knowledge-only); overlaps `fluid-solid-interaction-native`, `precipitation-surface-native-authoring`, `ocean-coastal-simulation-authoring`.
- **Execution Route:** `UNREAL_CPP` + Niagara Fluids/GPU compute/custom HLSL or existing Chaos/Niagara water systems; offline Python reference and validation only (no full CFD solver bundled).
- **Offline Maturity:** L2 knowledge + L3 deterministic shallow-water reference template; L5 native certification only from recorded fixtures.
- **Coordinates with:** `ue-fluid-interaction-engineering` (buoyancy, drag, gameplay forces), `ue-ocean-and-coastal-simulation` (open-water presentation), `ue-terrain-erosion-simulation` (flood erosion/deposition), `ue-surface-water-and-capillarity` (thin films, puddles), `ue-environmental-simulation-profiling` (cost), `ue-niagara-environmental-fx` / `ue-vfx-rendering` (splashes/spray), `ue-destruction...` or Chaos for dam breach solids.

## Activation Conditions

Activate for: river/lake/waterfall simulation, flood waves, dam break, water interacting with terrain/objects, splashes/spray/foam, deciding between SPH/FLIP/heightfield/Niagara Fluids, water simulation performance on RTX 2050, coupling fluid to gameplay/erosion. Do not activate for ocean horizon/wave look alone (`ue-ocean-and-coastal-simulation`), thin rain films (`ue-surface-water-and-capillarity`), or general gameplay buoyancy only (`ue-fluid-interaction-engineering`).

## Required Inputs

1. Scenario: quiescent lake, river flow, dam break, waterfall, boat wake, object splash, flood over terrain; spatial scale (metres–hundreds of metres), desired detail, duration.
2. Domain constraints: terrain/bathymetry, obstacles, inlets/outlets, prescribed flow rates or initial conditions, whether water must affect gameplay/erosion or only look right.
3. Fidelity target: physically plausible surface and motion vs cinematic detail vs interactive gameplay; acceptable approximations and failure modes.
4. Hardware budget: RTX 2050 4 GB VRAM, 16 GB RAM, CPU i5-11400H; target frame time; whether simulation runs in real time or precomputes/caches.

## Principles

- **Match the solver class to the phenomenon.** Heightfield shallow-water (2.5D) is superb for wide flood waves and rivers over terrain at low cost, but cannot represent overhangs, breaking waves, splashes or full 3D vortices. Particle SPH/PBF/DFSPH gives 3D splashes and free surfaces but costs heavily at scale. FLIP/APIC/PIC is the workhorse for large-volume liquid with detail. MPM handles multi-material (water/snow/sand/soil) and large deformation but is costly and complex. Choose before tuning.
- **Resolution sets cost and behaviour.** Particles need ~4–8 neighbours per dimension for stable kernels; halving particle radius roughly multiplies particle count 8× (3D) or 4× (2D). Grids cost scales with cell count. Budget particle/cell counts from the start and scale domain or fidelity, not just "optimise later".
- **Stability is numerical, not optional.** Explicit SPH/FLIP needs CFL-limited time steps (`Δt ≤ C × h / v_max`, and gravity/viscosity constraints), density solvers need iteration counts and clamping, grid advection needs semi-Lagrangian/FLIP/PIC/APIC blending for stability vs dissipation. Unstable parameters explode or freeze.
- **Boundaries and inlets dominate quality.** Solid boundary handling (density correction, boundary particles, ghost cells) and terrain collision prevent leak-through and wall artefacts. Inflows/outflows need mass balance; open boundaries must absorb waves/particles to avoid reflections. Closed domains conserve mass/volume.
- **Couple through forces and queries, not duplicated truth.** Solids read fluid pressure/buoyancy/drag, fluid reads solid transforms/velocities; gameplay/erosion/visual systems read a bounded snapshot (surface height, velocity, foam, wetness mask), not raw particles. Two-way coupling should be explicit (kinematic push vs dynamic buoyancy) with timestep ordering.
- **Hybrids win on laptop hardware.** Use coarse heightfield/flow-map for the river/flood body, local particle/Niagara splashes or hero waterfall at the focal area, and material flow/foam for distant water. Precompute/caches for static water features where interaction is not needed.
- **Rendering is separate from simulation.** Extract surface (particles → screen-space fluid/ellipsoid splats/mesh/level set), foam from velocity difference/curvature, refraction/absorption from depth, spray as particles. Visual overkill can cost more than the simulation itself.
- **Validate against invariants.** Closed-box volume conservation, hydrostatic rest, dam-break front speed/shape, no particle leaks through terrain, stable timings. Report approximations honestly.

## Algorithm Selection

| Scenario | Recommended approach | Cost / caveats |
| --- | --- | --- |
| Flood/dam-break over wide terrain, gameplay height queries | Heightfield shallow-water on simulation grid (Saint-Venant style) + rendering displacement/foam | Cheap, stable with CFL; cannot do 3D overturning/splashes; needs wet/dry handling and boundary care |
| River flow and waterfalls in fixed channel | Flow maps / spline-driven advection + local Niagara fluid/particles at falls | Very cheap, art-directable; not predictive; best for most game levels |
| Hero 3D splash, object/character interaction, small pool | Particle SPH/PBF/DFSPH or Niagara Fluids 3D in local bounded volume | Real but expensive; limit active particles (e.g., 5k–50k on RTX 2050) |
| Large volume with detailed surface (tank, dam break hero) | FLIP/APIC grid + particles, surface extraction | Good detail; GPU/CPU heavy; implement or use plugin/local tool; production risk |
| Multi-material (water + snow + sand/mud) | MPM (e.g., taichi_elements as reference architecture) | Very costly, complex; usually offline/precompute or research only |
| Ocean-scale waves | Spectral/Gerstner surface + buoyancy queries (`ue-ocean-and-coastal-simulation`) | Not a 3D solver; best quality/cost for sea |
| Thin films/puddles/droplets | Analytic masks + shaders (`ue-surface-water-and-capillarity`) | No solver needed |

## Native Unreal 5.8.4 Workflow

1. Write a simulation brief: scenario, domain size, resolution/target particle or cell count, fidelity, real-time vs cached, gameplay interactions (buoyancy, drag, wetting, erosion), target frame budget. Use `templates/fluid_budget.py` to estimate particle/cell counts and memory before choosing.
2. Check installed engine capabilities first: `NiagaraFluids` plugin content/emitters (3D liquids/gases exist in UE 5.8 plugin), Water plugin (`AWaterBodyRiver`, `AWaterBodyLake`, spline-based flow, `UWaterBodyComponent`), Chaos physics for rigid bodies, and any project fluid plugins. Do not assume a custom solver exists; custom HLSL compute/Niagara is developer work.
3. For floods/wide water: implement or reuse heightfield shallow-water solver on a bounded grid (C++ or GPU compute), with terrain/bathymetry, wet/dry masking, CFL sub-steps, open/closed boundaries; render via dynamic mesh/water material using height/velocity/foam textures, and expose `SampleWaterSurface`.
4. For focal splashes: use Niagara Fluids/Niagara sprite or mesh particles in a bounded volume, or custom particle solver if needed; couple with collision/impulse events; cull to camera; fade/cache when not visible.
5. For hero volume: evaluate FLIP/APIC/SPH implementation or local tool export; keep grid/particle budgets explicit; extract surface to texture/mesh; avoid full-grid CPU readback per frame.
6. Coupling: publish each step a snapshot (surface height, flow velocity, foam, wet mask, pressure at rigid bodies) to materials (MPC/RVT), gameplay queries, erosion/wetness systems; apply forces to `UPrimitiveComponent`/Chaos bodies via impulses/drag at fixed step. For dynamic solids, transfer motion back into the fluid.
7. Persistence/replay: store initial conditions/seeds and sparse events; for cached sims store sampled frames; for real-time interactive sims persist only gameplay-relevant state (water level, breach points) rather than all particles.
8. Render: foam where velocity/curvature indicates breaking or object impact; refraction/absorption with depth; spray/spindrift from particles; no over-bright water.
9. Test and profile: fixed scenarios, mass ledger, penetration checks, contact/buoyancy metrics; record actual timings/VRAM at 720p/1080p across tiers; reduce resolution/domain/particle counts until budget holds.
10. Record what is real-time vs precomputed and what is presentation-only.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Shallow-water grid cell | 0.5–4 m local; 4–20 m regional | CFL dt ≈ 0.3–0.7 × dx / √(g h_max) |
| Water depth (flood) | 0.02–10 m | Wet/dry threshold ~1–5 mm |
| SPH particle radius / spacing | 2–10 cm local | Smoothing h ≈ 1.2–1.5× spacing; 4–8 neighbours/axis |
| SPH/PBF particle count (RTX 2050 real-time) | ~5k–50k local, far fewer if CPU | Validate by profiling; not a guarantee |
| FLIP grid (hero local) | 32³–128³ cells | 128³ ≈ 2M cells; memory/GPU cost high |
| CFL factor | 0.2–0.5 (SPH), 0.3–0.7 (shallow water) | Lower for turbulence/high speed |
| PBF solver iterations | 2–4 | More = stiffer, costlier |
| Density rest error (SPH) | < 1–3% typical target | Clamp negative pressure |
| Viscosity | 0.001–0.01 m²/s (water-like); game-tuned | XSPH/vorticity for cohesion |
| Foam threshold (velocity/curvature) | 0.3–0.8 normalized | Tune per scene, decay over 1–3 s |

## Realism Standards

- Water surface is continuous and volume-conserving in closed domains; no visible particle clumps, grids or holes; no leaks through terrain/floors.
- Flow follows terrain/channel: rivers run downhill, flood fronts spread over low ground and slow in rough/vegetated areas (if roughness modelled), dam-break waves surge and reflect plausibly.
- Waves/splashes respond to wind, objects and drops with plausible scales; splashes form crowns/spray and settle; foam appears where energy is high and dissipates naturally.
- Objects float/displace water with buoyancy/drag and create wake; heavy objects sink; water does not visibly pass through static geometry.
- Rendering matches underlying data: water depth/opacity/colour, foam, refraction and spray agree with simulation state; no simulation/visual desync.
- Performance claims are backed by measured frame times; visuals do not hide unverified simulations.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Particles explode / NaN | Timestep too large, negative pressure, bad density, degenerate collision | CFL-limited dt, clamp pressure/density, reduce stiffness, check normals/initial spacing |
| Water leaks through terrain | Collision sampling misses triangles / timestep too big | Use terrain distance field/heightfield or CCD; substeps; inflate collision by particle radius |
| Simulation runs at 2 FPS | Too many particles/cells or CPU solver on main thread | Cut domain/particle count, GPU compute/Niagara, lower grid, cache static scenes, hybrid |
| Flood waves reflect off map borders | Walls instead of open boundary | Absorbing/open boundary or larger domain; damp velocities near edge |
| Particles clump or jitter at rest | Insufficient PBF iterations / wrong smoothing/rest density | Tune h/rest density, iterations, XSPH, gravity settling; clamp initial positions |
| Water looks like plastic blobs | Surface extraction/rendering poor, not simulation | Improve screen-space fluid/ellipsoid/surface normals, foam, refraction; add sub-particle look |
| Gameplay desync / physics jitter | Different tick rates or one-way coupling | Fixed-step coupling, synchronise transforms/forces, interpolation for render |
| 4 GB VRAM exhausted | Huge 3D textures/render targets or particle buffers | Reduce sim/grid resolution, reuse targets, compress, limit screen-space effects |

## Performance and Hardware Notes

- **RTX 2050 4 GB / i5-11400H / 16 GB:** assume real-time 3D SPH/FLIP at full-scene scale is not viable in this zero-cost mission. Prefer heightfield/flow-map + local Niagara/particles; precompute hero sequences if needed.
- Profile particle count, grid cells, substeps, neighbour search, surface extraction, and render-target memory separately. 3D textures/render targets dominate VRAM.
- Avoid CPU readbacks and per-particle Blueprint calls; batch data in compute shaders/Niagara.
- Use fixed simulation rate (e.g., 30–60 Hz) decoupled from render; limit simulated volume to what the camera/interaction can perceive.
- Measure at 1280×720 and 1920×1080 across quality tiers; record actual numbers and fallback path.

## Verification

1. Offline: run `templates/shallow_water_1d.py --self-test` (dam-break/equilibrium benchmark, volume/mass ledger, CFL stability, deterministic output) and `templates/fluid_budget.py` (budget estimates/flags).
2. Native simulation: in disposable fixture, run bounded flood/particle scene; verify no NaN, leak checks, mass ledger, gameplay query values, no engine log errors.
3. Rendered/coupled: fixed camera captures at start/peak/settle with an interacting object; inspect surface/foam/refraction, penetration and wake; compare against intended behaviour.
4. Performance: actual timings at 720p/1080p across tiers; report failures honestly.

## Provenance and Licensing

Research references: SPlisHSPlasH README/architecture (MIT; WCSPH, PCISPH, PBF, IISPH, DFSPH, PF, CFL/neighbour search background), doyubkim/fluid-engine-dev README (MIT; SPH/PCISPH, stable fluids smoke, level-set liquid, PIC/FLIP/APIC, solvers), thunil/mantaflow README (Apache-2.0 per LICENSE; grid/particle/adaptive concepts), taichi_elements README (MIT; MPM multi-material), NVIDIA/gvdb-voxels README (Apache-2.0; sparse grids), DualSPHysics README (LGPL-2.1; consult only), OpenFOAM-dev README/COPYING (GPL-3.0; consult only). No upstream code or prose copied; templates original. Native context: UE 5.8.4 Niagara Fluids plugin and Water plugin headers; see references. See [references/solver-selection.md](references/solver-selection.md), [workflows/fluid-solver-workflow.md](workflows/fluid-solver-workflow.md).
