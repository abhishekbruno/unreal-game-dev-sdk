# Routing verification

The release SDK validated 193 skills and 297 capabilities. All routes below were executed against the release binary. Negative tests for unrelated gameplay abilities, contact diagnostics and UV packing passed in the Rust suite.

| Prompt | Required specialists observed |
| --- | --- |
| Create a realistic forest during a thunderstorm. | ue-biome-ecosystem-engineering, ue-dynamic-weather |
| Make rainwater flow down a window naturally. | ue-precipitation-and-surface-response, ue-materials-rendering |
| Create wet roads with physically believable reflections. | ue-precipitation-and-surface-response, ue-material-physics-engineering |
| Generate puddles according to terrain slope and drainage. | ue-precipitation-and-surface-response, ue-terrain-erosion-simulation |
| Create wind-driven trees with branch and leaf motion. | ue-environmental-wind, ue-landscape-and-foliage |
| Generate a forest biome based on soil and elevation. | ue-biome-ecosystem-engineering, ue-procedural-generation |
| Create seasonal vegetation transitions. | ue-biome-ecosystem-engineering, ue-landscape-and-foliage |
| Simulate snow accumulation and melting. | ue-precipitation-and-surface-response, ue-materials-rendering |
| Create a river ecosystem with vegetation distribution. | ue-biome-ecosystem-engineering, ue-landscape-and-foliage |
| Make vehicle traction respond to wet terrain. | ue-precipitation-and-surface-response, ue-vehicle-physics-engineering |
| Preserve environmental changes after saving and loading. | ue-world-simulation-state, ue-serialization-savegames |
| Generate an urban environment with realistic rainfall and drainage. | ue-precipitation-and-surface-response, ue-fluid-interaction-engineering |
| Create a recovering forest ecosystem after disturbance. | ue-biome-ecosystem-engineering, ue-procedural-generation |
| Optimize a dense rainy forest for RTX 2050. | ue-biome-ecosystem-engineering, ue-profiling-and-optimization |
| Coordinate weather, lighting, materials, vegetation and water. | ue-dynamic-weather, ue-lighting-and-lumen |
