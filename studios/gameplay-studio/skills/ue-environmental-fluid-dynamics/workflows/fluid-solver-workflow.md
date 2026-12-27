# Choose, implement and verify an environmental fluid workflow

1. **Scenario & fidelity brief**: phenomenon (flood/dam break/river/waterfall/splash/pool), domain size/depth, required interactions (buoyancy, drag, wetting, erosion), real-time vs cached, desired visual fidelity, camera views.
2. **Budget check**: run `python templates/fluid_budget.py --self-test`; enter estimated volume/domain, spacing/grid resolution, target tier; get particle/cell counts and memory estimate. On RTX 2050 4 GB, default to heightfield/flows/local Niagara unless the budget proves a hero solver fits.
3. **Pick solver** (see references/solver-selection.md): wide flood -> heightfield shallow water; river -> flow map/spline + local particles; focal splash -> Niagara Fluids/particles; hero volume -> FLIP/APIC/SPH with explicit budgets and precompute if needed.
4. **Prototype offline**: for heightfield, adapt `templates/shallow_water_1d.py` (dam break, lake-at-rest, CFL) to 2D; verify mass conservation and stability before integrating. For particles, validate hydrostatic rest/box conservation in a small offline or compute prototype.
5. **Native integration**: implement/attach solver in C++ subsystem or GPU compute/Niagara; use terrain heightfield/SDF for collision; consume/drive rigid bodies via physics forces; keep fixed sim dt decoupled from render.
6. **Publish snapshot**: surface height/velocity/foam/wet masks to materials (MPC/RVT/render texture); pressure/velocity queries for gameplay; wetting to surface water/soil systems; impact/erosion events to terrain/disturbance systems.
7. **Render & VFX**: foam from velocity/curvature/impact, refraction/absorption, spray/splash particles, mist; budget overdraw and translucent layers; avoid full-screen expensive effects on Low tier.
8. **Verify offline/native**: unit tests (mass ledger, CFL, equilibrium/dam break, no NaN, bounds); in-engine leak/penetration checks, gameplay forces, capture sequences at start/peak/settle with an interacting object.
9. **Profile & tune**: measure solver tick/GPU pass/VRAM at 720p/1080p across tiers; reduce domain/resolution/iterations/particle counts; record actual numbers and fallbacks.
10. **Document**: chosen method, approximations, what is simulated vs presentation, evidence paths, limitations (e.g., 2D depth-averaged, no 3D break).
