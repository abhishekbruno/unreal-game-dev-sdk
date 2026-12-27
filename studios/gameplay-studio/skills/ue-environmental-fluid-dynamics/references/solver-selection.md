# Fluid solver selection and theory notes

## Comparison

| Method | Strengths | Weaknesses / costs | Typical use |
| --- | --- | --- | --- |
| Heightfield shallow water (2.5D Saint-Venant) | Cheap, conservative, large terrain domains, wet/dry flooding, easy queries | No overturning/splash/overhang; needs CFL; 2D depth-averaged | Floods, dam break over terrain, rivers/lakes at landscape scale |
| Flow maps / spline advection (presentation) | Very cheap, art-directable | Not predictive/physical; limited interaction | Rivers/channels, distant waterfalls, stylised water |
| SPH (WCSPH/PCISPH/PBF/DFSPH/PF) | True 3D free surface/splashes, Lagrangian particles, complex boundaries | Neighbour search/particle count costs; density/pressure stability; time step; not easy at huge scale | Hero splashes, small pools, object interaction, waterfalls close-up |
| FLIP / PIC / APIC grid+particles | Detailed liquid volume, stable advection (PIC), low dissipation (FLIP), APIC vorticity preservation | Grid memory (3D), particle management, surface extraction, tuning; CPU/GPU heavy | Tanks, hero dam break, large liquid volumes offline/hero |
| MPM (MLS-MPM/PIC-FLIP hybrid) | Multi-material (water/snow/sand/soil), large deformation, unified | Very heavy, complex, numerical damping/noise | Multi-material research/offline; not real-time on RTX 2050 at scale |
| Lattice Boltzmann / Eulerian smoke | Volumetric gases/smoke/fire | Not ideal for thin free-surface liquid | Smoke/steam via Niagara Fluids |
| Level-set liquid | Smooth surface from implicit field | Mass/volume loss, topology merging, costly grids | Offline/hero liquid with surface meshing |

## Key numerical principles

- CFL condition: explicit advection/particle movement requires `dt <= C * dx / v_max` (C ~0.2-0.5); gravity waves in shallow water add `sqrt(g h)` to characteristic speed: `dt <= C * dx / (|u| + sqrt(g h))`.
- SPH: particles carry mass, density estimate `rho_i = sum m_j W(r_ij, h)` (poly6/Spiky kernels), pressure from equation of state (WCSPH: `p = k (rho - rho0)` or Tait) or incompressibility solve (PBF density constraint, DFSPH constant density + divergence-free). Negative pressure clamped. XSPH/viscosity smooths velocity; vorticity confinement restores swirl.
- PBF: constraint `C_i = rho_i/rho0 - 1`; iterate position corrections with neighbour search; 2-4 iterations usually enough; scaled correction for stability; artificial pressure/surface tension optional.
- FLIP/APIC: transfer particle velocities to grid (P2G), solve grid pressure/projection (with gravity/boundaries), transfer back (G2P). PIC blends damp velocity; FLIP adds delta (1998 original can add energy/noise); APIC stores affine velocity matrix for better rotation/vorticity. Blend factor 0.9-0.99 typical.
- Shallow water (1D/2D): conservative variables `h` (depth), `hu`, `hv`; flux `F = [hu, hu^2 + 0.5 g h^2, huv]`; source from bed slope; wet/dry handling; finite-volume Rusanov/HLL/Lax-Friedrichs with CFL; limit slopes/velocities; small depth threshold avoids division by zero. Hydrostatic reconstruction improves well-balancedness at rest.
- Boundary handling: ghost/impermeable walls reflect/flip normal velocity; open boundaries absorb (zero-gradient characteristic/outflow); solid obstacles via voxel/SDF collision or heightfield bed. Leak checks are essential.
- Coupling: map fluid -> rigid forces `F = -integral p n dA + drag`, buoyancy from displaced volume; rigid -> fluid via moving boundary velocities/forces. Use equal dt or substepping; interpolate for render.

## Cost intuition

- Particle count scales with volume / spacing^3. 10 cm spacing = 1000 particles/m³; a 2 m³ pool ≈ 2000 particles (coarse, stylised); 5 cm spacing = 8000/m³ -> 16k particles for 2 m³ (hero only).
- Grid: 64³ = 262k cells, 128³ = 2.1M cells, 256³ = 16.8M cells; each with velocity/pressure buffers -> memory and bandwidth explode. 4 GB VRAM must include render targets/textures.
- Heightfield 256×256 = 65k cells is cheap on CPU/GPU; 512×512 = 262k cells, update at 30 Hz with few substeps feasible in C++/compute.

## Unreal notes

- `NiagaraFluids` plugin exists in UE 5.8.4 (3D gas/liquid emitter templates/assets in plugin content); use it for local hero splashes/smoke where templates fit; custom shallow-water or SPH/FLIP requires C++/compute/Niagara scripting, not available out-of-the-box as a general solver.
- Water plugin provides spline-based rivers/lakes/ocean with flow/water info but not arbitrary 3D fluid simulation or dam-break. Buoyancy component handles simple floating; custom forces for full coupling.
