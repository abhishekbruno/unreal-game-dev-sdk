# Mandatory skill coverage (ARC 04.2)

All 15 mandatory specialist responsibilities map to installed skills with concrete native workflows and supporting files.

| # | Responsibility | Skills | Status | Key native Unreal anchors (verified in local 5.8.4 headers) |
| ---: | --- | --- | --- | --- |
| 1 | Surface water and capillary action | ue-surface-water-and-capillarity; ue-precipitation-and-surface-response | Implemented (knowledge-only) | MaterialParameterCollection, RuntimeVirtualTextureVolume, Water custom bodies, PhysicalMaterial |
| 2 | Ocean and coastal simulation | ue-ocean-and-coastal-simulation | Implemented (knowledge-only) | WaterBodyOceanActor/Component, WaterZoneActor, GerstnerWaterWaves, BuoyancyComponent |
| 3 | Computational botany | ue-computational-botany | Implemented (knowledge-only) | FoliageInstancedStaticMeshComponent (HISM), InstancedStaticMeshComponent, PCGComponent, LandscapeProxy |
| 4 | Volumetric atmosphere | ue-volumetric-rendering; ue-volumetric-clouds; ue-atmospheric-scattering; ue-dynamic-weather | Extended existing (no duplicate skill) | VolumetricCloudComponent, LocalFogVolumeComponent, ExponentialHeightFogComponent, SkyAtmosphereComponent |
| 5 | Environmental weathering and decay | ue-weathering-and-decay-simulation; pbr-patina-weathering | Implemented (knowledge-only) + cross-link | Materials/layers, MPC, RVT, Nanite static meshes |
| 6 | Snow, ice and cryosphere | ue-snow-ice-cryosphere | Implemented (knowledge-only) | MaterialParameterCollection, Landscape layers, PhysicalMaterial, Niagara |
| 7 | Environmental disturbance and recovery | ue-environmental-disturbance-recovery; ue-biome-ecosystem-engineering | Implemented (knowledge-only) + cross-link | PCGComponent, HISM/Foliage, Niagara, WorldPartitionSubsystem, RVT |
| 8 | Geospatial world | ue-geospatial-world-integration | Implemented (knowledge-only) | LandscapeProxy import, WorldPartitionSubsystem, RuntimeVirtualTextureVolume |
| 9 | Photogrammetry and terrain reconstruction | ue-photogrammetry-terrain-reconstruction | Implemented (knowledge-only) | LandscapeProxy import, StaticMesh/Geometry Script, RuntimeVirtualTextureVolume |
| 10 | Environmental fluid dynamics | ue-environmental-fluid-dynamics; ue-fluid-interaction-engineering | Implemented (knowledge-only) + cross-link | Water plugin, Niagara Fluids plugin, Chaos/PhysicalMaterial, BuoyancyComponent |
| 11 | Soil and ground interaction | ue-soil-and-ground-interaction | Implemented (knowledge-only) | Landscape, PhysicalMaterial, MPC, RVT, Chaos physics |
| 12 | Visual quality assessment | ue-environmental-visual-assessment | Implemented (knowledge-only) | Editor viewport/screenshot capture, Sequencer/Movie Render, SDK telemetry |
| 13 | Environmental simulation profiling | ue-environmental-simulation-profiling | Implemented (knowledge-only) | Unreal Insights, stat unit/gpu, Niagara GPU stats, r.Volumetric*, World Partition |
| 14 | Multiscale environmental simulation | ue-multiscale-environmental-simulation | Implemented (knowledge-only) | WorldPartitionSubsystem, PCG, MassEntitySubsystem, RuntimeVirtualTextureVolume |
| 15 | Environmental data assimilation | ue-environmental-data-assimilation | Implemented (knowledge-only) | DataAssets/JSON, MaterialParameterCollection, Niagara, Landscape layers |

Every new specialist includes references, workflows and templates/scripts/schemas as appropriate. All supporting Python self-tests passed on synthetic data. Native execution inside a live Unreal Editor remains tracked in ARC 04.3.
