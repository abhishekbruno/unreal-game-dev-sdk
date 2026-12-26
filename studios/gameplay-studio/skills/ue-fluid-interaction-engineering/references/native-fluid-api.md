# Native Fluid API Matrix (UE 5.8.4)

Verified against the local engine install (plugin inventory + public headers, read-only). No engine source copied.

## Water plugin (Experimental)

| Item | Header (relative to `Plugins/Experimental/Water/Source/.../Public/`) | Role |
| --- | --- | --- |
| `AWaterBodyActor` family | `WaterBodyActor.h`, `WaterBodyOceanActor.h`, `WaterBodyLakeActor.h`, `WaterBodyRiverActor.h`, `WaterBodyCustomActor.h` | World water bodies (ocean/lake/river spline/custom mesh) |
| `UWaterBodyComponent` | `WaterBodyComponent.h` | Shared body component (bounds, height, interaction) |
| `BakedShallowWaterSimulationComponent.h` | same dir | Baked shallow-water flow (flooding/rivers), deterministic playback |
| `BuoyancyComponent.h`, `BuoyancyManager.h`, `BuoyancyTypes.h`, `BuoyancyComponentSimulation.h` | same dir | Floating objects: buoyancy volumes, drag, wave coupling |
| `GerstnerWaterWaveSubsystem.h`, `GerstnerWaterWaves.h`, `GerstnerWaveEvaluation.h` | same dir | Ocean wave model + evaluation |
| `LakeCollisionComponent.h`, `OceanCollisionComponent.h` | same dir | Physics collision for water bodies |
| `NiagaraDataInterfaceWater.h`, `NiagaraWaterFunctionLibrary.h` | same dir | Niagara ↔ water velocity/depth sampling |
| `WaterBodyExclusionVolume.h` | same dir | Trim simulation/render regions |
| `WaterBodyHLODBuilder.h`, `WaterBodyIslandActor.h` | same dir | Streaming/HLOD, islands |
| Plugins | `Water`, `WaterAdvanced`, `WaterExtras` | Enable explicitly (Experimental) |

## Buoyancy plugin (Experimental)

`Plugins/Experimental/Buoyancy` — standalone buoyancy system (volumes, fluids, objects) usable without full Water bodies.

## Niagara Fluids (FX plugin)

`Plugins/FX/NiagaraFluids` — content-driven plugin: `Content/DataChannels`, `Content/EffectTypes`, `Content/Modules`, `Content/Blueprints`, `Shaders/`, `Config/DefaultNiagaraFluids.ini`. Source module exposes only `INiagaraFluids.h` — the system is authored through Niagara content (effect types, data channels), not C++ API. Pair with `NiagaraSimCaching` for deterministic caching.

## Shallow water / hydrology coordination

- `terrain_hydrology_analyze` (ARC 02 kernel, `crates/sdk-geometry`): depression filling, D8 flow accumulation, river cells → place Water bodies/rivers where flow says.
- `ue-terrain-erosion-simulation`: carve river channels before placing water.
- Baked shallow water: bake flow after terrain/hydrology is final.

## Buoyancy stability touchpoints

- Waterline buoyancy springs are stiff: run `physics_stability_check` (BuoyancyComponent spring equivalents) at the target timestep; add substeps or soften.
- Angular drag stabilises floating rotation; excessive linear drag makes objects feel glued.
- Multi-object floating: clamp inter-object impulses (solver explosion source).

## Rendering coordination

- Water shading (refraction/foam/caustics) is `ue-materials-rendering`/`ue-shader-engineering` territory; this skill owns physics/interaction, not the look dev.
- Niagara-water data interface lets particles spawn from water velocity (bow spray, wake particles).

## Plugin enablement (5.8)

`Water`, `WaterAdvanced`, `WaterExtras`, `Buoyancy`, `NiagaraFluids`, `NiagaraSimCaching`. Experimental ones explicit per project; pin to 5.8.4 signatures; re-verify on engine upgrade (`ue-engine-version-compatibility`).