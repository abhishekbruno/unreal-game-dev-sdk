# Design a multiscale environmental simulation

1. **Map processes to scales**: table of environmental processes with spatial/temporal characteristic scales (see template `templates/scale-budget.json`). Identify owner system for each variable and coupling direction.
2. **Set hierarchy**: choose level count, cell sizes, refinement factor, origin/alignment and stable ID scheme; align to World Partition/PCG cells where possible.
3. **Define state schema**: per level and process, fields, units, aggregation type, persistence policy, snapshot/query interface.
4. **Budget**: assign update Hz, active cell caps, estimated operation counts and memory; run `python templates/grid_hierarchy.py --self-test` for operator validation. Adjust until projected tick ≤ target (e.g., 2-5 ms total) and memory within 16 GB.
5. **Implement operators & tests**: conservative aggregate/distribute, time interpolation, boundary flux, active-set transitions. Add property tests (mass round-trip, determinism, no NaN).
6. **Couple systems**: weather forcing -> coarse soil/snow/ecology -> fine local wetness/trails/fire fronts; snapshots to MPC/RVT/PCG/queries. Ensure single ownership and hysteresis where appropriate.
7. **Streaming/persistence**: integrate World Partition cell load/unload; persist sparse deltas/events; test fast travel and reload determinism.
8. **Instrument**: per-level/per-system timers, counters (active cells, updates, regen requests), log ledgers; compare against budget at 720p/1080p and tiers.
9. **Validate visuals/behaviour**: multi-camera, multi-state, streaming return; use `ue-environmental-visual-assessment` and profiling.
10. **Document**: hierarchy, CTAs (units), limitations, fallback/degradation policy, measured results.
