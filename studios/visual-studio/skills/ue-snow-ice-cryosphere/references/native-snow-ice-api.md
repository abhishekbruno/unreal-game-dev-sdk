# Native Unreal 5.8.4 notes (snow/ice)

- `UMaterialParameterCollection` (`Source/Runtime/Engine/Classes/Materials/MaterialParameterCollection.h`): drive `SnowAge`, `SnowDepthScale`, `MeltRate`, `TemperatureC`, `WindDir` across landscape/foliage/prop materials.
- `ARuntimeVirtualTextureVolume` / `URuntimeVirtualTextureComponent` (`RuntimeVirtualTextureVolume.h`): macro snow depth and trail accumulation channels; watch memory at 512-2048 resolution.
- Foliage: `UFoliageInstancedStaticMeshComponent` / `UInstancedStaticMeshComponent` (`InstancedStaticMeshComponent.h`, `FoliageInstancedStaticMeshComponent.h`); per-instance snow via material using world normal Z and height above ground; avoid CPU vertex edits per instance.
- Landscape: `ALandscape`/`ALandscapeProxy` (`LandscapeProxy.h`) supports material layers driven by weight maps/RVT; `LandscapeMaterial` assignment. Snow depth can also be a landscape weightmap but trails are better in RVT/decal layer.
- Niagara: `UNiagaraComponent` (`NiagaraComponent.h`) - GPU particles with fixed bounds; set user parameters via `SetVariableFloat/SetVariableVec3`-style methods verified in header; keep particle counts and spawn rate scalable.
- Water plugin: `AWaterBodyLake`/`AWaterBodyOcean` for water surfaces; ice is commonly a material/state overlay plus gameplay friction change; no native full ice simulation.
- Weather coupling: consume temperature/precip/wind from `ue-dynamic-weather` and share state with precipitation material/MPC; do not create separate sun/exposure assumptions.

Check exact setter signatures in installed UE 5.8.4 headers when implementing C++.
