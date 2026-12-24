# Simulation execution kernel

The kernel extends the existing spatial grid and replay contract in `sdk-core`. `sdk-orchestrator` owns bounded serial task admission and event routing. The MCP server exposes offline execution and validation. Unreal remains responsible for engine-owned scheduling, navigation, physics and world lifetimes.

Use density and estimated candidate work to select a spatial strategy. Keep exact geometry checks and stable hit order shared. Use published Philox counter rounds with the existing world/producer/entity address derivation. Verify replay by binding an ordered transcript and explicit per-tick input count to existing checkpoint deltas. A bounded serial DAG uses stable priority and task identity to admit work. Publish typed events through a bounded queue at tick boundaries. Shape workload limits with existing profile names and record denied work.

The spatial selector charges bounded cell probes plus weighted candidate estimates. It uses mean occupancy for the sparse estimate and sums per-cell counts for dense AUTO queries. These coefficients approximate measured relative work. They are neither times nor guarantees. Large cell boxes select a dense-vector scan, while forced GRID rejects boxes beyond its cell ceiling. Geometry uses signed centimetres, exact filtered hits and stable UUID ordering in every strategy.

Keep the model offline until native game-thread ownership, transfer data and generation checks pass an authorized disposable-project fixture.
