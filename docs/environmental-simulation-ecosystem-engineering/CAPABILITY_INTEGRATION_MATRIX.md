# Capability integration

| Added capability | Scope | Maturity |
| --- | --- | --- |
| environmental-wind-native-authoring | Native wind and consumer handoffs | L2 guidance |
| precipitation-surface-native-authoring | Wetness, glass, runoff and traction handoffs | L2 guidance |
| biome-ecosystem-native-authoring | PCG and environmental succession | L2 guidance |

Reuse terrain_hydrology_analyze for flow topology, terrain_erosion_simulate for offline erosion, physics_material_validate for profile checks, spatial_query_batch for queries, and the world checkpoint/replay tools for state validation. The new capabilities have no Rust execution handlers. The existing SDK router and offline tools are L3.
