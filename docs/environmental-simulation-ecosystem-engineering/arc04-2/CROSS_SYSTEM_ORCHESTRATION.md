# Cross-system orchestration (ARC 04.2)

## Shared environment snapshot

Environmental specialists coordinate through one serializable state snapshot carried by ue-dynamic-weather:

- time of day, weather preset and transition progress;
- precipitation phase/intensity, wind direction/speed/gusts;
- air temperature, humidity, cloud coverage, fog density;
- surface wetness film and puddle state;
- snow depth, melt and ice fraction;
- soil moisture and mud/traction class;
- vegetation phenology, disturbance and recovery stages;
- ocean/coast sea state and shoreline wetness.

Specialists consume and publish fields with hysteresis and explicit ownership; they must not maintain competing per-system timers for the same physical quantity.

## Coupling rules

1. Weather drives wind, precipitation, snow and surface wetness; surface wetness and snow feed materials, soil and traction.
2. Disturbance events modify biome and erosion inputs; recovery advances through the world simulation tick and is checkpointed through ue-world-simulation-state.
3. Geospatial and reconstruction skills produce canonical terrain/land-cover inputs consumed by botany, soil, erosion and multiscale simulation.
4. Data assimilation normalizes external datasets into runtime-sampleable fields without adding cloud or service dependencies.
5. Visual assessment and simulation profiling validate every other specialist's output; they never author environment state.

## Routing contract

The native Rust router in crates/sdk-capabilities/src/lib.rs maps 19 environmental departments (4 prior + 15 new) plus biome and persistence to installed specialists. The 25 mandatory prompts and negative cases are verified in Rust tests and against the release binary; see ROUTING_VERIFICATION.md.
