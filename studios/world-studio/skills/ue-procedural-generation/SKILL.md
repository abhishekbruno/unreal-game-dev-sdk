---
name: ue-procedural-generation
description: "Use when generating world content or geometry procedurally in Unreal Engine: PCG graphs, custom PCG nodes in C++, runtime mesh building, instancing and seeded noise. Also use when the user mentions 'PCG', 'UPCGComponent', 'UPCGSettings', 'IPCGElement', 'UPCGBasePointData', 'surface sampler', 'static mesh spawner', 'runtime generation', 'CreateMeshSection', 'UProceduralMeshComponent', 'UDynamicMeshComponent', 'Geometry Script', 'AddInstance', 'HISM', 'spline mesh', 'PerlinNoise', 'FRandomStream', 'scatter foliage' or 'marching cubes'. For collision on generated geometry, see ue-physics-collision; for instance materials, see ue-materials-rendering; for background work, see ue-async-threading."
---
## Antigravity & SDK V2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Adapted from `quodsoler/unreal-engine-skills` (`MIT License`, Copyright (c) 2025 quodsoler)
- **Associated Capability IDs:** `pcg-graph-design`
- **Discovery & Invocation:** Discover capabilities before execution via `uesdk capabilities list` or the `sdk-mcp` gateway (`list_capabilities`, `inspect_capability`). Do not assume live Unreal write execution for `KNOWLEDGE_ONLY` capabilities.
- **Safety & Approval:** Never issue unguarded Unreal mutations. Route scene, asset, and Blueprint writes through the Rust `sdk-mcp` execution gateway and `unreal-antigravity-bridge` with project identity verification, dirty-package checks, and explicit operator approval.
- **Verification & Failure Handling:** After any mutation or C++/Python build step, verify saved packages on disk, editor readback, or bounded PIE telemetry. On identity mismatch, dirty-world block, or timeout, abort cleanly without replaying uncertain writes.

# UE Procedural Generation

Target engine: **UE 5.8**. APIs below are verified against the 5.8 headers; older forms are listed under "Deprecated — do not use".

Covers the PCG framework (plugin `PCG` at `Engine/Plugins/PCG`, enabled by default, Build.cs module `PCG`), runtime mesh building with `UProceduralMeshComponent` (plugin `ProceduralMeshComponent`, module `ProceduralMeshComponent`) and `UDynamicMeshComponent` + Geometry Script (modules `GeometryFramework` and `GeometryScriptingCore`), instancing with `UInstancedStaticMeshComponent`/`UHierarchicalInstancedStaticMeshComponent`, spline-driven placement, and deterministic noise/random from `Core`.
## Context

Read `.agents/ue-project-context.md` if it exists (module names, conventions, enabled plugins, GAS/networking setup). Do not stop if it is missing.

Identify the area from the request and the codebase. Ask only when two plausible readings would produce different code.

| Request is about… | Go to |
|---|---|
| Enabling PCG, module/plugin wiring | [PCG setup](#pcg-setup) |
| Driving generation from an actor, runtime generation, partitioning | [PCG component and runtime generation](#pcg-component-and-runtime-generation) |
| Reading/writing points inside a graph | [Point data](#point-data) |
| Writing a new PCG node in C++ | [Custom PCG node in C++](#custom-pcg-node-in-c) |
| Which node does X, pin labels, node settings fields | [PCG node reference](references/pcg-node-reference.md) |
| Building triangles at runtime | [ProceduralMeshComponent](#proceduralmeshcomponent) |
| Boolean ops, primitives, baking to a static mesh | [Dynamic Mesh and Geometry Script](#dynamic-mesh-and-geometry-script) |
| Thousands of repeated meshes | [Instanced static meshes](#instanced-static-meshes) |
| Roads, rivers, fences, cables | [Splines](#splines) |
| Heightfields, scatter, reproducible results | [Noise and deterministic random](#noise-and-deterministic-random) |
| Marching cubes, BSP dungeons, WFC, Poisson disc | [Procedural mesh patterns](references/procedural-mesh-patterns.md) |
## PCG setup

```csharp
// MyGame.Build.cs
PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "PCG" });
```

```json
{ "Name": "PCG", "Enabled": true }
```

| Class | Header | Role |
|---|---|---|
| `UPCGComponent` | `PCGComponent.h` | Actor component that owns a graph and drives generation |
| `UPCGGraph` | `PCGGraph.h` | Graph asset: nodes, edges, `UserParameters` |
| `UPCGGraphInstance` | `PCGGraph.h` | Graph instance with per-instance parameter overrides |
| `UPCGGraphInterface` | `PCGGraph.h` | Common base of graph and graph instance |
| `UPCGSettings` | `PCGSettings.h` | Node settings base class |
| `IPCGElement` | `PCGElement.h` | The executable half of a node |
| `FPCGContext` | `PCGContext.h` | Per-execution state: `InputData`, `OutputData`, `Node`, `ExecutionSource` |
| `UPCGBasePointData` | `Data/PCGBasePointData.h` | Abstract point collection |
| `UPCGPointArrayData` | `Data/PCGPointArrayData.h` | Structure-of-arrays point data |
| `UPCGSubsystem` | `Subsystems/PCGSubsystem.h` | Scheduling, partitioning, runtime generation |
| `APCGVolume` | `PCGVolume.h` | Volume actor carrying a `UPCGComponent` |
## PCG component and runtime generation

```cpp
#include "PCGComponent.h"
#include "PCGGraph.h"

void AMyGenerator::StartGeneration(UPCGGraphInterface* Graph, int32 InSeed)
{
    UPCGComponent* PCG = FindComponentByClass<UPCGComponent>();
    if (!PCG)
    {
        return;
    }

    PCG->Seed = InSeed;
    PCG->bActivated = true;
    PCG->SetGraph(Graph);      // NetMulticast, Reliable
    PCG->Generate(/*bForce=*/true);  // NetMulticast, Reliable
}
```

| Call | Replication | Use for |
|---|---|---|
| `Generate(bool bForce)` / `Cleanup(bool bRemoveComponents)` | `NetMulticast, Reliable` | Server-driven generation that must appear on clients |
| `GenerateLocal(bool bForce)` / `CleanupLocal(bool bRemoveComponents)` | none | Client-side or single-player generation |
| `NotifyPropertiesChangedFromBlueprint()` | none | Mark dirty and conditionally regenerate after editing exposed properties |
| `CancelGeneration()` | none | Abort an in-flight generation |
| `GetGeneratedGraphOutput()` | none | Read back the `FPCGDataCollection` the graph produced |

`EPCGComponentGenerationTrigger` (`PCGComponent.h:77`): `GenerateOnLoad`, `GenerateOnDemand`, `GenerateAtRuntime`.

Partitioning and runtime generation:

- `SetIsPartitioned(bool)` / `IsPartitioned()` back the `bIsComponentPartitioned` property; partitioned components dispatch work to local components on a grid.
- `GenerateAtRuntime` hands the component to the runtime-gen scheduler. Tune it with `SchedulingPolicyClass` / `SchedulingPolicy` (`UPCGSchedulingPolicyBase`) and `bOverrideGenerationRadii` + `GenerationRadii` (`FPCGRuntimeGenerationRadii`).
- Scheduler CVars: `pcg.RuntimeGeneration.Enable`, `pcg.RuntimeGeneration.NumGeneratingComponents`, `pcg.RuntimeGeneration.GlobalRadiusMultiplier`, `pcg.RuntimeGeneration.EnablePooling`, `pcg.RuntimeGeneration.BasePoolSize`, `pcg.RuntimeGeneration.FramesBeforeFirstGenerate`, `pcg.RuntimeGeneration.EnableChangeDetection`, `pcg.RuntimeGeneration.EnableDebugging`.
- `UPCGSubsystem::GetSubsystemForCurrentWorld()` returns the subsystem; `RefreshAllComponentsFiltered(Filter, ChangeType)` forces a refresh of a subset (`WITH_EDITOR` only, `Subsystems/PCGSubsystem.h:227-230`).

Hierarchical generation lives on `UPCGGraph`: `bUseHierarchicalGeneration`, `HiGenGridSize` (`EPCGHiGenGrid::Grid4` … `Grid2048`, plus `Unbounded`), `HiGenGridSizeMultiplier`, `bUse2DGrid`.

Graph parameters are an `FInstancedPropertyBag UserParameters` on `UPCGGraph`, read and written through `UPCGGraphInterface`:

```cpp
TValueOrError<double, EPropertyBagResult> Result = Graph->GetGraphParameter<double>(TEXT("SpawnRadius"));
if (Result.HasValue())
{
    const double Radius = Result.GetValue();
    Graph->SetGraphParameter<double>(TEXT("SpawnRadius"), Radius * 2.0);
}
```
## Point data

Point collections are `UPCGBasePointData`. `UPCGPointArrayData` is the structure-of-arrays implementation; `UPCGPointData` is the array-of-`FPCGPoint` implementation kept for compatibility. Allocate through the context so the project-configured class is used:

```cpp
UPCGBasePointData* Points = FPCGContext::NewPointData_AnyThread(Context);
```

Never iterate `GetPoints()`/`GetMutablePoints()` in new code — that only exists on `UPCGPointData` and forces a conversion. Read and write through value ranges instead:

```cpp
#include "Data/PCGBasePointData.h"

const FConstPCGPointValueRanges ReadRanges(InputPoints);
FPCGPointValueRanges WriteRanges(OutputPoints, /*bAllocate=*/false);

WriteRanges.TransformRange[Index] = ReadRanges.TransformRange[Index];
WriteRanges.DensityRange[Index]   = ReadRanges.DensityRange[Index];
```

Per-point native properties (`EPCGPointNativeProperties` in `PCGPointPropertiesTraits.h`): `Transform`, `Density`, `BoundsMin`, `BoundsMax`, `Color`, `Steepness`, `Seed`, `MetadataEntry`, plus `All` and `AllProperties`. Sizing and allocation:

```cpp
Output->SetNumPoints(Input->GetNumPoints(), /*bInitializeValues=*/false);
Output->AllocateProperties(Input->GetAllocatedProperties() | EPCGPointNativeProperties::Density);
Output->CopyUnallocatedPropertiesFrom(Input);
```

Other data types: `UPCGSpatialData` (base), `UPCGSplineData`, `UPCGLandscapeData`, `UPCGVolumeData`, `UPCGTextureData`, `UPCGPrimitiveData`, `UPCGDynamicMeshData`, and `UPCGParamData` for attribute sets. `UPCGSpatialData::ToBasePointData(FPCGContext*, const FBox&)` discretizes any spatial data into points.
## Custom PCG node in C++

A node is a `UPCGSettings` subclass plus an `IPCGElement`. Settings hold data; the element is const and stateless and reads everything from `FPCGContext`.

```cpp
// MyPCGJitter.h
#pragma once

#include "PCGElement.h"
#include "PCGSettings.h"
#include "MyPCGJitter.generated.h"

UCLASS(BlueprintType, ClassGroup = (Procedural))
class MYGAME_API UMyPCGJitterSettings : public UPCGSettings
{
    GENERATED_BODY()

public:
#if WITH_EDITOR
    virtual FName GetDefaultNodeName() const override { return FName(TEXT("MyJitter")); }
    virtual FText GetDefaultNodeTitle() const override { return NSLOCTEXT("MyPCGJitter", "NodeTitle", "My Jitter"); }
    virtual EPCGSettingsType GetType() const override { return EPCGSettingsType::PointOps; }
#endif

    UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (PCG_Overridable))
    double JitterRadius = 100.0;

protected:
    virtual TArray<FPCGPinProperties> InputPinProperties() const override { return Super::DefaultPointInputPinProperties(); }
    virtual TArray<FPCGPinProperties> OutputPinProperties() const override { return Super::DefaultPointOutputPinProperties(); }
    virtual FPCGElementPtr CreateElement() const override;
};

class FMyPCGJitterElement : public IPCGElement
{
protected:
    virtual bool ExecuteInternal(FPCGContext* Context) const override;
    virtual bool IsCacheable(const UPCGSettings* InSettings) const override { return true; }
    virtual bool CanExecuteOnlyOnMainThread(FPCGContext* Context) const override { return false; }
    virtual bool SupportsBasePointDataInputs(FPCGContext* InContext) const override { return true; }
    virtual EPCGElementExecutionLoopMode ExecutionLoopMode(const UPCGSettings* Settings) const override { return EPCGElementExecutionLoopMode::SinglePrimaryPin; }
};
```

```cpp
// MyPCGJitter.cpp
#include "MyPCGJitter.h"

#include "PCGContext.h"
#include "Data/PCGBasePointData.h"
#include "Data/PCGSpatialData.h"
#include "Math/RandomStream.h"

FPCGElementPtr UMyPCGJitterSettings::CreateElement() const
{
    return MakeShared<FMyPCGJitterElement>();
}

bool FMyPCGJitterElement::ExecuteInternal(FPCGContext* Context) const
{
    const UMyPCGJitterSettings* Settings = Context->GetInputSettings<UMyPCGJitterSettings>();
    check(Settings);

    const double JitterRadius = Settings->JitterRadius;
    const TArray<FPCGTaggedData> Inputs = Context->InputData.GetInputsByPin(PCGPinConstants::DefaultInputLabel);
    TArray<FPCGTaggedData>& Outputs = Context->OutputData.TaggedData;

    for (const FPCGTaggedData& Input : Inputs)
    {
        const UPCGSpatialData* SpatialData = Cast<UPCGSpatialData>(Input.Data);
        if (!SpatialData)
        {
            continue;
        }

        const UPCGBasePointData* InputPoints = SpatialData->ToBasePointData(Context);
        if (!InputPoints)
        {
            continue;
        }

        UPCGBasePointData* OutputPoints = FPCGContext::NewPointData_AnyThread(Context);
        OutputPoints->InitializeFromDataWithParams(FPCGInitializeFromDataParams(InputPoints));
        OutputPoints->SetNumPoints(InputPoints->GetNumPoints(), /*bInitializeValues=*/false);
        OutputPoints->AllocateProperties(InputPoints->GetAllocatedProperties() | EPCGPointNativeProperties::Transform);
        OutputPoints->CopyUnallocatedPropertiesFrom(InputPoints);

        const FConstPCGPointValueRanges ReadRanges(InputPoints);
        FPCGPointValueRanges WriteRanges(OutputPoints, /*bAllocate=*/false);

        for (int32 Index = 0; Index < InputPoints->GetNumPoints(); ++Index)
        {
            WriteRanges.SetFromValueRanges(Index, ReadRanges, Index);

            const FRandomStream Stream(ReadRanges.SeedRange[Index]);
            FTransform Jittered = ReadRanges.TransformRange[Index];
            Jittered.AddToTranslation(Stream.VRand() * (Stream.FRand() * JitterRadius));
            WriteRanges.TransformRange[Index] = Jittered;
        }

        FPCGTaggedData& Output = Outputs.Add_GetRef(Input);
        Output.Data = OutputPoints;
    }

    return true;
}
```

Rules that fall out of the headers:

- `SupportsBasePointDataInputs` returning `false` (the default) makes PCG convert every input to `UPCGPointData` before your element runs. Return `true` and use value ranges.
- `IsCacheable` must return `false` if the node spawns actors or components, or reads untracked data.
- `CanExecuteOnlyOnMainThread` returning `true` serializes the node onto the game thread; keep it `false` unless you touch `UWorld` or components.
- Long loops belong in `FPCGAsync::AsyncProcessingRangeEx(&Context->AsyncState, NumIterations, Initialize, ProcessRange, MoveDataRange, Finished, bEnableTimeSlicing)` (`Helpers/PCGAsync.h`), which time-slices and multithreads.
- Pin labels come from `PCGPinConstants::DefaultInputLabel` (`"In"`), `DefaultOutputLabel` (`"Out"`), `DefaultParamsLabel` (`"Overrides"`), `DefaultExecutionDependencyLabel`.
- Blueprint nodes derive from `UPCGBlueprintBaseElement` and override the `Execute(const FPCGDataCollection&, FPCGDataCollection&)` BlueprintNativeEvent; seed helpers are `GetSeedWithContext(GetContextHandle())` and `GetRandomStreamWithContext(GetContextHandle())`.

See [PCG node reference](references/pcg-node-reference.md) for node settings classes, pin behaviour, metadata attributes and GPU nodes.
## ProceduralMeshComponent

Triangle-level control at runtime. No Nanite support, no automatic LODs.

```csharp
PublicDependencyModuleNames.Add("ProceduralMeshComponent");
```

```cpp
// Full form (ProceduralMeshComponent.h:190) also takes UV1, UV2 and UV3 between UV0 and VertexColors
// UV0-only convenience overload (ProceduralMeshComponent.h:193)
void CreateMeshSection_LinearColor(int32 SectionIndex, const TArray<FVector>& Vertices, const TArray<int32>& Triangles,
    const TArray<FVector>& Normals, const TArray<FVector2D>& UV0, const TArray<FLinearColor>& VertexColors,
    const TArray<FProcMeshTangent>& Tangents, bool bCreateCollision, bool bSRGBConversion = false);

void UpdateMeshSection_LinearColor(int32 SectionIndex, const TArray<FVector>& Vertices, const TArray<FVector>& Normals,
    const TArray<FVector2D>& UV0, const TArray<FLinearColor>& VertexColors,
    const TArray<FProcMeshTangent>& Tangents, bool bSRGBConversion = true);   // true here, false on Create (ProceduralMeshComponent.h:230)

void ClearMeshSection(int32 SectionIndex);
void ClearAllMeshSections();
void SetMeshSectionVisible(int32 SectionIndex, bool bNewVisibility);
int32 GetNumSections() const;
void AddCollisionConvexMesh(TArray<FVector> ConvexVerts);
void ClearCollisionConvexMeshes();
```

Materials come from `UMeshComponent::SetMaterial(int32 ElementIndex, UMaterialInterface* Material)` — one material slot per section index.

Collision:

- `bUseComplexAsSimpleCollision` (default true) uses the rendered triangles for collision. Accurate, expensive, and cannot be simulated — set it to `false` and feed `AddCollisionConvexMesh` when the mesh must be dynamic.
- `bUseAsyncCooking` moves physics cooking off the game thread. Collision lags a frame or more behind the visual mesh; use it for far-away streamed geometry.

`UpdateMeshSection_LinearColor` moves existing vertices and refreshes collision, but cannot change vertex or triangle count — call `CreateMeshSection_LinearColor` when topology changes. Build the arrays on a worker thread, then call the component on the game thread; see [async mesh generation](references/procedural-mesh-patterns.md#async-mesh-generation-pattern).
## Dynamic Mesh and Geometry Script

`UDynamicMeshComponent` (`GeometryFramework`, header `Components/DynamicMeshComponent.h`) plus the Geometry Script libraries (`GeometryScriptingCore`) are the modern path: boolean operations, remeshing, normals recomputation, and baking to a `UStaticMesh` asset (editor only — `CopyMeshToStaticMesh` errors "Not currently supported at Runtime" outside `WITH_EDITOR`, `MeshAssetFunctions.cpp:471`).

```csharp
PublicDependencyModuleNames.AddRange(new string[] { "GeometryFramework", "GeometryScriptingCore" });
```

| Library | Representative functions |
|---|---|
| `UGeometryScriptLibrary_MeshPrimitiveFunctions` | `AppendBox`, `AppendSphereLatLong`, `AppendSphereBox`, `AppendCapsule`, `AppendBoxWithCollision` |
| `UGeometryScriptLibrary_MeshBooleanFunctions` | `ApplyMeshBoolean(TargetMesh, TargetTransform, ToolMesh, ToolTransform, Operation, Options, Debug)` |
| `UGeometryScriptLibrary_MeshDeformFunctions` | `ApplyPerlinNoiseToMesh2(TargetMesh, Selection, Options, Debug)` |
| `UGeometryScriptLibrary_MeshNormalsFunctions` | `RecomputeNormals(TargetMesh, CalculateOptions, bDeferChangeNotifications, Debug)`, `SetPerFaceNormals` |
| `UGeometryScriptLibrary_StaticMeshFunctions` | `CopyMeshToStaticMesh`, `CopyMeshFromStaticMeshV2` |

A worked example is in [dynamic mesh with Geometry Script](references/procedural-mesh-patterns.md#dynamic-mesh-with-geometry-script).

Collision on `UDynamicMeshComponent`: `EnableComplexAsSimpleCollision()`, `SetComplexAsSimpleCollisionEnabled(bool bEnabled, bool bImmediateUpdate)`, `SetSimpleCollisionShapes(const FKAggregateGeom&, bool bUpdateCollision)`, `bDeferCollisionUpdates` + `UpdateCollision(bool bOnlyIfPending)`. `ADynamicMeshActor` ships a component at the root via `GetDynamicMeshComponent()`.
## Instanced static meshes

| | `UInstancedStaticMeshComponent` | `UHierarchicalInstancedStaticMeshComponent` |
|---|---|---|
| Header | `Components/InstancedStaticMeshComponent.h` | `Components/HierarchicalInstancedStaticMeshComponent.h` |
| Best for | Small, frequently mutated sets | Large, mostly static sets |
| Culling | Start/end cull distance | Hierarchical tree plus cull distance |
| Removal | Cheap | Triggers a tree rebuild (`bAutoRebuildTreeOnInstanceChanges`, `BuildTreeIfOutdated`) |

```cpp
virtual int32 AddInstance(const FTransform& InstanceTransform, bool bWorldSpace = false);
virtual TArray<int32> AddInstances(const TArray<FTransform>& InstanceTransforms, bool bShouldReturnIndices,
    bool bWorldSpace = false, bool bUpdateNavigation = true);
virtual bool UpdateInstanceTransform(int32 InstanceIndex, const FTransform& NewInstanceTransform,
    bool bWorldSpace = false, bool bMarkRenderStateDirty = false, bool bTeleport = false);
virtual bool BatchUpdateInstancesTransforms(int32 StartInstanceIndex, const TArray<FTransform>& NewInstancesTransforms,
    bool bWorldSpace = false, bool bMarkRenderStateDirty = false, bool bTeleport = false);
bool GetInstanceTransform(int32 InstanceIndex, FTransform& OutInstanceTransform, bool bWorldSpace = false) const;
virtual bool RemoveInstance(int32 InstanceIndex);
virtual bool RemoveInstances(const TArray<int32>& InstancesToRemove);
virtual void PreAllocateInstancesMemory(int32 AddedInstanceCount);
int32 GetNumInstances() const;
virtual void SetNumCustomDataFloats(int32 InNumCustomDataFloats);
virtual bool SetCustomDataValue(int32 InstanceIndex, int32 CustomDataIndex, float CustomDataValue,
    bool bMarkRenderStateDirty = false);
void SetCullDistances(int32 StartCullDistance, int32 EndCullDistance);
const TArray<FBodyInstance*>& GetInstanceBodies() const;
```

Per-instance floats set with `SetNumCustomDataFloats` / `SetCustomDataValue` are read in materials through the PerInstanceCustomData node. Cull properties: `InstanceStartCullDistance`, `InstanceEndCullDistance`, `InstanceLODDistanceScale`, `bUseGpuLodSelection`.

Batch large populations: `PreAllocateInstancesMemory` first, build the whole `TArray<FTransform>`, then one `AddInstances` call. A full seeded scatter that traces onto terrain and fills per-instance custom data is in [vegetation scatter](references/procedural-mesh-patterns.md#vegetation-scatter-hism).

Foliage (module `Foliage`): painted foliage lives on `AInstancedFoliageActor` backed by `UFoliageInstancedStaticMeshComponent`; simulation-driven placement uses `UProceduralFoliageComponent` with a `UProceduralFoliageSpawner`. PCG's Static Mesh Spawner node is usually the better fit for graph-driven scatter.
## Extended guidance

Detailed sections are preserved unchanged in [references/extended-guidance.md](references/extended-guidance.md) to keep the primary skill body under the 24 KB progressive-loading threshold.
