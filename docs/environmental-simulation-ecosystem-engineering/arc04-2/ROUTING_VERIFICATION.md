# Routing verification (ARC 04.2)

The release SDK validates 207 skills and 311 capabilities. The 25 mandatory prompts below are routed through the native router (uesdk native route) with the release binary and through the Rust unit suite. Negative prompts verify that unrelated gameplay, geometry, input, trust/policy, fog-of-war and sequencer tasks do not trigger environmental departments.

| # | Prompt | Expected specialist (verified) |
| ---: | --- | --- |
| 1 | Make rain on glass look realistic with rivulets | `ue-surface-water-and-capillarity` |
| 2 | Create a stormy ocean with rolling waves | `ue-ocean-and-coastal-simulation` |
| 3 | Add shoreline foam where waves meet the beach | `ue-ocean-and-coastal-simulation` |
| 4 | Generate procedural trees with realistic branching | `ue-computational-botany` |
| 5 | Create a wind forest with swaying trees | `ue-environmental-wind` |
| 6 | Build a volumetric thunderstorm over the valley | `ue-volumetric-clouds` |
| 7 | Add localized fog around the ruins | `ue-dynamic-weather` |
| 8 | Simulate snow accumulation and melting on terrain | `ue-snow-ice-cryosphere` |
| 9 | Show snow footprints after walking through fresh snow | `ue-snow-ice-cryosphere` |
| 10 | Apply geological weathering to a cliff face | `ue-weathering-and-decay-simulation` |
| 11 | Build an abandoned weathered building | `ue-weathering-and-decay-simulation` |
| 12 | Grow moss by moisture on stone walls | `ue-weathering-and-decay-simulation` |
| 13 | Create forest recovery after a wildfire | `ue-environmental-disturbance-recovery` |
| 14 | Import geographic terrain from coordinates | `ue-geospatial-world-integration` |
| 15 | Plan photogrammetry reconstruction from a drone survey | `ue-photogrammetry-terrain-reconstruction` |
| 16 | Simulate soil and mud response to rainfall | `ue-soil-and-ground-interaction` |
| 17 | Coordinate rain, wind, materials and water state updates | `ue-material-physics-engineering` |
| 18 | Preserve biome after save/load | `ue-world-simulation-state` |
| 19 | Diagnose blurry environmental assets in screenshots | `ue-environmental-visual-assessment` |
| 20 | Diagnose incorrect water movement in the river | `ue-environmental-fluid-dynamics` |
| 21 | Optimize a dense forest for RTX 2050 | `ue-profiling-and-optimization` |
| 22 | Optimize volumetric clouds and volumetric fog at 1080p | `ue-volumetric-clouds` |
| 23 | Diagnose GPU bottlenecks in the environment pass | `ue-environmental-simulation-profiling` |
| 24 | Implement large-world environmental streaming with a cell hierarchy | `ue-multiscale-environmental-simulation` |
| 25 | Validate simulation consistency across weather and terrain | `ue-environmental-simulation-profiling` |

## Negative tests

Verified not to match any environmental_* or biome_ecosystem department:

- Configure gameplay ability cooldowns
- Pack UV islands
- Diagnose collision tunneling
- Generate a gameplay demo recording
- Register a new input action
- Review trust and safety policy
- Fog of war minimap
- Adjust post process exposure
- Create a sequencer cinematic camera move

Verification command: `target/release/uesdk.exe --sdk-root . native route --prompt "<prompt>"` and `cargo test -p sdk-capabilities`. The router uses lowercase substring matching; terms that collide with unrelated words (bare rain, dem, gis, rust, icy, generic fog) are avoided in favour of unambiguous phrases.
