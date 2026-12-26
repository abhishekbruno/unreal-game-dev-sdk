# Fluid Simulation Principles (concept level, for parameter intuition)

## The three families games actually care about

- **SPH (smoothed particle hydrodynamics):** meshless Lagrangian method; particles carry density/pressure/viscosity; neighbour search via spatial hashing. High fidelity, expensive, small dt (CFL). Reference implementations: SPlisHSPlasH (MIT, the de facto open survey), DualSPHysics (GPL, research). Use for intuition: viscosity knobs, splash behaviour, density deficiency artefacts near free surfaces.
- **PBF (position-based fluids):** PBD-style density constraint projection on particles; stable at larger dt than SPH; the basis of most real-time game fluids (including the solver lineage behind Niagara Fluids-style systems). Knobs: neighbour count (kernel radius), density epsilon, boundary handling.
- **FLIP/PIC (grid-based hybrid):** particles advect velocity (FLIP) or carry both (PIC) on a semi-Lagrangian grid; pressure projection enforces incompressibility. Stable, fast on GPU, but needs grid boundaries and can be noisy without particle weighting (APIC/PICGL). Mantaflow-style tools use variants; large splash volumes suit grid methods.

## What games actually ship

1. **Shallow water equations (SWE)** on a height grid for rivers/floods — cheap, stable, baked or low-rate simulated; UE's `BakedShallowWaterSimulationComponent` is this family. Good for flow direction/flooding, bad for 3D splash.
2. **Wave models** — Gerstner/spectral for oceans (UE Water plugin), no full 3D fluid needed until interaction.
3. **Particle fluids (PBF/SPH-like)** for pours, splashes, floods-as-events — Niagara Fluids territory; GPU-resident, budgeted by particle count.
4. **Analytic/faked interaction** — wakes, foam, spray via materials/Niagara emitters driven by velocity fields; cheapest and often indistinguishable at gameplay camera distance.

Decision rule: **world water = bodies + waves; event water = particles; flow over time = shallow water; interaction detail = data channels.** Full 3D simulation of a game world's water is almost never the right answer.

## Fluid-solid coupling essentials

- **Buoyancy:** force = ρ_fluid · g · V_submerged, applied at the centre of buoyancy; add drag (linear + quadratic) and angular drag. Waterline springs (position-based) are stiffer than gravity springs — check `dt·ω < 2` via `physics_stability_check`; soft-body floats need substeps.
- **Drag/lift:** from sampled fluid velocity (Niagara data interface or analytic wave orbital velocity); quadratic in relative velocity for realistic hull behaviour.
- **Obstacles:** particles collide with/around rigid bodies; bounded obstacle counts; two-way coupling (fluid pushes object) via impulse accumulation — clamp impulses to avoid solver explosions.
- **Impact:** splash emission ∝ impact velocity × object area; strain injection into destructibles for water-breakable-glass-like moments (route to `ue-chaos-destruction-engineering`).

## Wet-surface and material response

- Moisture state channel per surface (fed by rain/water contact) → friction drop (wet friction tables in `physics_material_validate`), darkening (absorption), puddle accumulation (low points from hydrology).
- Granular response: dry sand → wet sand class switch; mud extrusion (`ue-granular-simulation-engineering`).
- Absorption/drying rates per material class; porous materials (wood, soil, snow) wet faster and dry slower.

## Viscosity and temperature (when they matter)

- Viscosity knobs change splash coherence (water vs honey); map to particle viscosity/damping in Niagara Fluids effect types.
- Temperature: freezing → ice class switch (brittle, low friction — `ue-material-physics-engineering`), melting → moisture rise. Model as state machine, not thermodynamics.

## Budget mental model

- Particle cost ≈ live particles × (neighbour search + integration + render) — GPU-bound on modern hardware; 4 GB VRAM laptop GPU envelope ≈ 50k–150k for hero effects, more for ambient with culling.
- Grid methods (SWE/shallow water): cost ≈ grid cells × steps — bake or run at low rate; memory = grid × channels.
- Always cap spawn rates, cull by distance, and prefer caching for deterministic moments (NiagaraSimCaching).