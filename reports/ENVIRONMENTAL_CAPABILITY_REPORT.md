# Environmental Capability Report (SDK V2.2)

**Target Benchmark:** `benchmarks/industrial-realism/IndustrialRealism.uproject` (`/Game/IndustrialRealism/Maps/L_IndustrialRealism`)  
**Engine & Runtime:** Unreal Engine `5.8.4` (`BuildId: 55116800`) + `SDKVisualCore` + `uesdk.exe` Rust V2.2  

## 1. Registry & Studio Capability Expansion

From `uesdk.exe skills validate` ([Evidence/Runtime/skills_validate.json](../Evidence/Runtime/skills_validate.json)) and [registry/capabilities-v2.json](../registry/capabilities-v2.json):

- **Total Validated Skills:** `89` across `7` studios (`valid: true`; `+9` Visual Studio skills added with `0` duplicates, plus `4` MIT-attributed reference/diagnostic additions from `UnrealEngine5-Skills-main`).
- **Total Registered Capabilities:** `173`:
  - `NATIVE_RUST`: `22`
  - `READ_ONLY_VERIFIED`: `2`
  - `PARTIALLY_VERIFIED`: `27`
  - `KNOWLEDGE_ONLY`: `122`
- **Studio Breakdown:** `visual-studio` (`49`), `character-studio` (`27`), `gameplay-studio` (`27`), `production-studio` (`25`), `game-architect` (`22`), `world-studio` (`20`), `unreal-core` (`3`).

## 2. Procedural Geometry & Structural Detailing (`ASDKProceduralMeshActor`)

Implemented permanently inside [SDKProceduralMeshActor.h](../unreal/Plugins/SDKVisualCore/Source/SDKVisualCore/Public/SDKProceduralMeshActor.h) and [SDKProceduralMeshActor.cpp](../unreal/Plugins/SDKVisualCore/Source/SDKVisualCore/Private/SDKProceduralMeshActor.cpp):

- `BeveledPanel`: chamfered structural concrete slabs, exterior walls, turbine plinths, and reinforced ribs (`BevelSize = 2.0`–`5.0 cm`).
- `IBeam`: structural columns (`Hall_Column_N/S_*`, `Yard_PortalColumn_*`, `Catwalk_Post_*`) and ceiling trusses (`Hall_RoofTruss_*`) with flange/web geometry and stiffener ribs.
- `FlangedPipe`: overhead and yard manifold piping (`Pipe_YardManifold`, `Pipe_HallHeader`, `Pipe_PowerRiser`), turbine rotors (`Turbine_Rotor_*`), and safety bollards (`Yard_Bollard_*`) with bolted/collared flanges.
- `GratedDeck`: elevated Machinery Hall north catwalk and Control Room steel deck (`ControlRoom_FloorDeck`) layered over a sealed `ControlRoom_SubFloor` plate.
- `LouveredVent`: intake and turbine housing ventilation frames (`Yard_IntakeVent`, `Turbine_Vent_*`).
- `StaircaseRun`: multi-tread chamfered industrial stair assembly with side stringers and hazard rails connecting the Maintenance Corridor to the Control Room (`ControlRoom_Staircase`).

### Collision Fix Discovered & Verified in PIE

During live PIE verification (`pie_hud_victory.png`), the initial PIE run showed `BP_ThirdPersonCharacter` falling through `Yard_ConcreteApron` because `UProceduralMeshComponent::bUseComplexAsSimpleCollision` defaulted to `false` without convex collision primitives and `BeginPlay()` skipped recooking serialized sections. Updated `ASDKProceduralMeshActor` in both the SDK plugin source (`unreal/Plugins/SDKVisualCore`) and `benchmarks/industrial-realism/Plugins/SDKVisualCore` to enable `bUseComplexAsSimpleCollision = true`, `BlockAll`, and unconditional `RebuildGeometry()` on `BeginPlay()`. Re-testing in live PIE verified `AUTOTEST_PAWN possessed=true grounded=true Z=95.2`.

## 3. Multi-Zone Facility Construction (`L_IndustrialRealism`)

Verified on disk ([Evidence/Runtime/map_asset_validate.json](../Evidence/Runtime/map_asset_validate.json)) and after Unreal Editor close & reopen ([Evidence/Runtime/reopen_persistence.json](../Evidence/Runtime/reopen_persistence.json)):

- **Map Package Size:** `19,830,208` bytes (`sha256: 5fadf78e34b534170d5ca051891d62cfb0af69c878f588f9c0ce40a6b5f55134`).
- **Zones:** Exterior Loading Yard, Airlock Entrance, Machinery Hall (twin turbine assemblies + elevated catwalk), Maintenance Corridor, Power-Generation Room, and Elevated Control Room with glazed observation aperture; augmented with `VolumetricCloud_IndustrialDeck`, `LocalFog_TurbineSump`, `LocalFog_YardMist`, `EnvController_NativeDayWeather`, and `CineCam_MachineryShowcase`.
- **Reopen Persistence:** `136` actors (`15` atmosphere/lighting/camera actors), `0` dirty packages, clean `BridgeWorldStateToolset.GetWorldState` verification after closing and reopening Unreal Editor.
