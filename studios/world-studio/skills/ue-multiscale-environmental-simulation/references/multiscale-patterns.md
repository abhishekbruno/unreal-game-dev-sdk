# Multiscale patterns for environmental simulation

## Cell hierarchy

- Choose a base refinement factor (commonly 4): cell at level L has edge `s_L`; parent at L+1 covers factor^2 children. Alignment: child `(ix, iy)` maps to parent `(ix // r, iy // r)` with world origin at min corner and power-of-two cell sizes if possible.
- Stable cell IDs: tuple `(level, ix, iy)` or packed 64-bit (level byte + 24-bit ix + 24-bit iy) supports ~16M cells per axis at coarse scale; document origin/offset for negative coordinates if world extends beyond start.
- Mass/state ownership: for each variable decide the finest simulation level and aggregation type (extensive: volume/mass/energy/population sum; intensive: temperature/moisture/concentration area-weighted average; categorical: majority/nearest or area fractions).

## Conservative operators

- Aggregate children -> parent:
  - Extensive: `V_parent = sum(V_child)` plus careful boundary flux accumulation when fluxes cross levels.
  - Intensive: area-weighted average (or mass-weighted for concentration). If sub-cell weights `w_i` sum to parent area, `x_parent = sum(x_i w_i) / sum(w_i)`.
  - Categorical: area fractions per class.
- Distribute parent -> children:
  - Extensive: distribute proportionally to child weights (terrain capacity/area) then adjust residual so sum equals parent total.
  - Intensive: copy/bilinear; if child already has fine state (from prior local run), blend with parent-informed boundary condition rather than overwrite.
- Flux handoff (water/energy): exchange across boundaries at shared time steps; coarse model supplies boundary condition at fine patch edges; fine patches return net boundary flux to coarse cell (two-way). Test closure: total storage change equals external inputs minus outputs.
- Round-trip test: aggregate then distribute uniform should be exact; aggregate then distribute with known weights should preserve total; check error tolerance and log.

## Temporal multirate

- Coarse slow processes advance with large dt (minutes to days game time); fine processes use small fixed dt; driving fields interpolated in time.
- Accumulate coarse dt until fine calls occur (or substep coarse) so that interaction is consistent. Use event triggers for rapid changes (rain burst, ignition) that promote cell to finer active state.
- Stagger subsystem ticks to avoid frame spikes; keep deterministic fixed dt independent of render frame rate.

## Active-set management

- Focus region (player/camera/gameplay) selects fine cells; event fronts (fire/flood) select medium cells; background uses coarse statistical mode.
- On fine activation: reconstruct from parent + persisted sparse deltas/stamps; on deactivation: aggregate conservation-safe summary up and persist sparse deltas if needed.
- Budget caps per level and per tick; if exceeded, lower resolution or defer updates without breaking determinism (document policy).

## Sparse hierarchical storage

- Dense arrays only for active/coarse grids; sparse maps for inactive cells; byte/short types; flat contiguous arrays for cache friendliness.
- Persist only non-baseline cells with version/step/timestamp and deterministic RNG state/seed; allow re-simulation from baseline+events on load if cheaper than storing all fields.

## Coupling patterns in Unreal

- Forcing flow: weather/climate -> coarse fields -> local simulation -> snapshots (MPC/RVT/PCG attrs/query API) -> rendering/gameplay.
- Rendering must not feed back into simulation except explicit events (e.g., camera focus sets active set, which is a budget choice not a physical input).
- Avoid synchronous PCG regeneration from simulation tick; queue regeneration requests and time-slice.

## References

Concepts informed by sparse hierarchical grids (OpenVDB, MPL-2.0; gvdb-voxels Apache-2.0), parallel/multiscale data structures (taichi Apache-2.0), MPM multi-material grids (taichi_elements MIT) and Unreal World Partition/PCG architecture. No code or text copied.
