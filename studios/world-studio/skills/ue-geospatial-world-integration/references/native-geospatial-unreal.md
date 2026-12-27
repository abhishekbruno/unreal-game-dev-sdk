# Native Unreal 5.8.4 notes (geospatial)

- `ALandscape` / `ALandscapeProxy` (`Source/Runtime/Landscape/Classes/LandscapeProxy.h`): `LandscapeMaterial` property (setter `SetLandscapeMaterial`), heightmap/import functions (signatures vary by version; verify installed header), `LandscapeActor`/component data. Landscape uses component quads; heightmap resolution must follow (component size * quads + 1).
- `UWorldPartitionSubsystem` (`WorldPartitionSubsystem.h`): runtime streaming cell state; use `UWorldPartitionStreamingSourceComponent`/streaming sources for large georeferenced worlds. World Partition settings are project/map level.
- `UInstancedStaticMeshComponent` (`InstancedStaticMeshComponent.h`) and `UFoliageInstancedStaticMeshComponent`: place buildings/trees/rocks from vectors efficiently. `UStaticMeshComponent` for unique/hero structures.
- `ARuntimeVirtualTextureVolume`/`URuntimeVirtualTextureComponent`: macro imagery/terrain layering to limit landscape material complexity; watch 4 GB VRAM.
- `AWaterBodyOcean`/zone/landscape integration (Water plugin): use georeferenced sea level/datum consistently; water zone includes landscape for depth info.
- `UProceduralMeshComponent`/Geometry Script: optional for custom tiles; Geometry Script APIs require plugin and approved editor session.
- Optional Cesium for Unreal plugin (Apache-2.0): if installed, exposes georeferenced globe/3D Tiles actors; not bundled with UE and not required. Do not claim its API as built-in without checking installed plugin source.
- Axis conversion: UE is left-handed (X forward, Y right, Z up by convention), 1 uu = 1 cm. Explicitly map East/North to X/Y and validate against a known map/landmark; glTF/3D Tiles loaders may convert handedness, so test mesh winding/orientation.

No C++ signatures are invented here beyond observed headers; verify exact import/creation functions in installed UE 5.8.4 before coding.
