# Native Unreal implementation notes (ARC 04.2)

All native API claims in the new and extended skills were checked against local Unreal Engine 5.8.4 headers under the engine installation (Engine/Source/Runtime, Engine/Plugins), without modifying the engine or any production project.

## Header-verified area

- Water: WaterBodyOceanActor, WaterBodyOceanComponent, WaterBodyLakeActor, WaterBodyRiverActor, WaterZoneActor, WaterBodyComponent, GerstnerWaterWaves, BuoyancyComponent (Water plugin).
- Atmosphere and volumes: VolumetricCloudComponent, LocalFogVolumeComponent, ExponentialHeightFogComponent, SkyAtmosphereComponent.
- Materials and virtual textures: MaterialParameterCollection, RuntimeVirtualTextureVolume, material expression headers.
- Terrain and foliage: LandscapeProxy, PCGComponent, InstancedFoliageActor, FoliageInstancedStaticMeshComponent (deriving from hierarchical instanced static mesh), InstancedStaticMeshComponent.
- Simulation and streaming: NiagaraComponent and Niagara Fluids plugin directory, WorldPartitionSubsystem, MassEntitySubsystem, GeometryCollectionComponent, DynamicMeshComponent.

## Implementation boundary

Skills supply native C++/Blueprint/Python-editor-automation/Niagara/PCG/HLSL guidance and parameter contracts; they do not bundle .uasset, .umap, compiled plugins or engine source. Offline Python templates are original, deterministic and self-testable on synthetic data. Live editor writes are gated by operator approval and are exercised only in a disposable project in ARC 04.3.

## Honest status

Native header verification: VERIFIED for named types in UE 5.8.4 headers. Live runtime execution and visual/performance certification: NOT VERIFIED in ARC 04.2; tracked in ARC 04.3.
