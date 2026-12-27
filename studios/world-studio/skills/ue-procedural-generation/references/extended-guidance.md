# Extended guidance: ue-procedural-generation

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Splines

```cpp
// USplineComponent — Components/SplineComponent.h
void AddSplinePoint(const FVector& Position, ESplineCoordinateSpace::Type CoordinateSpace, bool bUpdateSpline = true);
void SetSplinePoints(const TArray<FVector>& Points, ESplineCoordinateSpace::Type CoordinateSpace, bool bUpdateSpline = true);
void SetSplinePointType(int32 PointIndex, ESplinePointType::Type Type, bool bUpdateSpline = true);
void SetTangentsAtSplinePoint(int32 PointIndex, const FVector& InArriveTangent, const FVector& InLeaveTangent,
    ESplineCoordinateSpace::Type CoordinateSpace, bool bUpdateSpline = true);
void SetClosedLoop(bool bInClosedLoop, bool bUpdateSpline = true);
virtual void UpdateSpline();
float GetSplineLength() const;
FVector GetLocationAtDistanceAlongSpline(float Distance, ESplineCoordinateSpace::Type CoordinateSpace) const;
FTransform GetTransformAtDistanceAlongSpline(float Distance, ESplineCoordinateSpace::Type CoordinateSpace,
    bool bUseScale = false) const;
void GetLocationAndTangentAtSplinePoint(int32 PointIndex, FVector& Location, FVector& Tangent,
    ESplineCoordinateSpace::Type CoordinateSpace) const;
float FindInputKeyClosestToWorldLocation(const FVector& WorldLocation) const;
```

`ESplinePointType::Type`: `Linear`, `Curve`, `Constant`, `CurveClamped`, `CurveCustomTangent`. `ESplineCoordinateSpace::Type`: `Local`, `World`.

Pass `bUpdateSpline = false` while batching edits and call `UpdateSpline()` once — each update rebuilds the reparameterization table. Distance along the spline is arc length; the input key is not, so always space instances by distance.

```cpp
// USplineMeshComponent — one deformed mesh per spline segment
void AMyRoadActor::BuildSegment(USplineComponent* Spline, UStaticMesh* RoadMesh, int32 SegmentIndex)
{
    USplineMeshComponent* SegmentMesh = NewObject<USplineMeshComponent>(this);
    SegmentMesh->SetMobility(EComponentMobility::Movable);
    SegmentMesh->SetupAttachment(Spline);
    SegmentMesh->SetStaticMesh(RoadMesh);
    SegmentMesh->SetForwardAxis(ESplineMeshAxis::X, /*bUpdateMesh=*/false);
    SegmentMesh->RegisterComponent();

    FVector StartPos, StartTangent, EndPos, EndTangent;
    Spline->GetLocationAndTangentAtSplinePoint(SegmentIndex, StartPos, StartTangent, ESplineCoordinateSpace::Local);
    Spline->GetLocationAndTangentAtSplinePoint(SegmentIndex + 1, EndPos, EndTangent, ESplineCoordinateSpace::Local);
    SegmentMesh->SetStartAndEnd(StartPos, StartTangent, EndPos, EndTangent, /*bUpdateMesh=*/true);
}
```

## Noise and deterministic random

```cpp
#include "Math/RandomStream.h"
#include "Math/UnrealMathUtility.h"

// All three return a continuous value in [-1, 1]
float SampleNoise(const FVector& Position, float Frequency)
{
    const float N1 = FMath::PerlinNoise1D(Position.X * Frequency);
    const float N2 = FMath::PerlinNoise2D(FVector2D(Position.X, Position.Y) * Frequency);
    const float N3 = FMath::PerlinNoise3D(Position * Frequency);
    return (N1 + N2 + N3) / 3.f;
}

FTransform MakeSeededTransform(int32 Seed, const FVector& Origin)
{
    FRandomStream Stream(Seed);
    const float Unit = Stream.GetFraction();              // [0, 1), same as FRand()
    const double Offset = Stream.FRandRange(-50.0, 50.0);
    const int32 Variant = Stream.RandRange(0, 3);         // inclusive on both ends
    const FVector Direction = Stream.VRand();             // uniform unit vector

    return FTransform(FRotator(0.0, Unit * 360.0, 0.0),
                      Origin + Direction * Offset,
                      FVector(1.0 + Variant * 0.1));
}
```

Determinism rules:

- Derive every stream from one project seed. `FRandomStream::Initialize(int32)` resets a stream; `GetCurrentSeed()` / `GetInitialSeed()` let you checkpoint one.
- Inside PCG, seed per point from `ReadRanges.SeedRange[Index]`, or take the node seed from `FPCGContext::GetSeed()`. Do not call `FMath::Rand`.
- For networked generation, replicate the seed (GameState or spawn parameter) and use `Generate(bForce)`; `GenerateLocal` never replicates.
- Sort inputs before consuming them when order affects the result — iteration order of gathered actor data is not guaranteed stable.

Octave/fractal noise, Poisson disc sampling, marching cubes, BSP dungeons and wave function collapse are implemented in [procedural mesh patterns](../references/procedural-mesh-patterns.md).

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `FSimplePCGElement` | `IPCGElement` | `UE_DEPRECATED(5.4)` in `PCGElement.h:271` |
| `IPCGElement::Initialize(const FPCGDataCollection&, TWeakObjectPtr<UPCGComponent>, const UPCGNode*)` | `Initialize(const FPCGInitializeElementParams&)` | `UE_DEPRECATED(5.6)` in `PCGElement.h:147` |
| `FPCGContext::SourceComponent` | `FPCGContext::ExecutionSource` | `UE_DEPRECATED(5.6)` in `PCGContext.h:122` |
| `FPCGContext::GetComponentName()` | `GetExecutionSourceName()` | `UE_DEPRECATED(5.6)` in `PCGContext.h:207` |
| `FPCGContext::Stack` | `GetStack()` | `UE_DEPRECATED(5.6)` in `PCGContext.h:147` |
| `UPCGSpatialData::IntersectWith/ProjectOn/UnionWith/Subtract/CopyInternal` without a context | overloads taking `FPCGContext*` | `UE_DEPRECATED(5.5)` in `Data/PCGSpatialData.h:208-280` |
| `ToPointData()` (no context) | `ToBasePointData(FPCGContext*)` / `ToBasePointDataWithContext` | `DeprecatedFunction` in `Data/PCGSpatialData.h:159` |
| `UPCGPointData::GetOctree()` / `IsOctreeDirty()` | `GetPointOctree()` / `IsPointOctreeDirty()` | `UE_DEPRECATED(5.6)` in `Data/PCGPointData.h:145,147` |
| `UPCGComponent::CleanupLocal(bRemoveComponents, bSave)` | `CleanupLocal(bRemoveComponents)` | `UE_DEPRECATED(5.6)` in `PCGComponent.h:236` |
| `UPCGComponent::GenerateLocal(..., EPCGHiGenGrid Grid, ...)` | overload taking a `uint32` grid size | `UE_DEPRECATED(5.8)` in `PCGComponent.h:872` |
| `UPCGGraph::HiGenExponential` / `GetGridExponential()` | `HiGenGridSizeMultiplier` / `GetGridSizeMultiplier()` | `UE_DEPRECATED(5.8)` in `PCGGraph.h:866,872` |
| `UPCGGraph::bIsEditorOnly` | `ShouldCook` (`FPerPlatformBool`) | `UE_DEPRECATED(5.8)` in `PCGGraph.h:868` |
| `UPCGSettings::BP_GetTypeUnionOfIncidentEdges` | `GetTypeUnionIDOfIncidentEdges` | `UE_DEPRECATED(5.7)` in `PCGSettings.h:520` |
| `UInstancedStaticMeshComponent::InstanceBodies` | `GetInstanceBodies()` | `UE_DEPRECATED(5.8)` in `Components/InstancedStaticMeshComponent.h:524` |
| `UInstancedStaticMeshComponent::InitInstanceBody` | `InstancePhysicsBodies` | `UE_DEPRECATED(5.8)` in `Components/InstancedStaticMeshComponent.h:771` |
| `ApplyPerlinNoiseToMesh` | `ApplyPerlinNoiseToMesh2` | `UE_DEPRECATED(5.7)` in `GeometryScript/MeshDeformFunctions.h:401` |
| `CopyMeshToStaticMesh` without `bUseSectionMaterials` | overload taking `bUseSectionMaterials` | `UE_DEPRECATED(5.5)` in `GeometryScript/MeshAssetFunctions.h:311` |

## Common Mistakes

**Iterating `FPCGPoint` arrays in a custom element:** `GetPoints()` only exists on `UPCGPointData`, so PCG silently converts every input and you pay a full copy. Override `SupportsBasePointDataInputs` to return `true` and read `FConstPCGPointValueRanges`.

**Forgetting `AllocateProperties` before writing:** `FPCGPointValueRanges` built with `bAllocate = false` leaves unallocated ranges empty, so indexing them fails the `checkf` range check (`Utils/PCGValueRange.h:139`). Call `SetNumPoints` then `AllocateProperties` for every property you intend to write.

**`GenerateLocal` in multiplayer:** it is not a network function, so clients never generate. Use `Generate(bool bForce)` (`NetMulticast, Reliable`) and replicate the seed.

**Generating from `Tick`:** PCG generation schedules graph tasks. Use `GenerateOnDemand` and call `Generate` only when inputs change, or `GenerateAtRuntime` and let the scheduler budget it.

**Caching a node that spawns actors:** leaving `IsCacheable` at `true` for a node that creates actors or components produces duplicated or missing artifacts on regeneration. Return `false`.

**Expecting `UpdateMeshSection_LinearColor` to change topology:** it only rewrites existing vertices. Adding or removing triangles requires `CreateMeshSection_LinearColor`.

**Clockwise triangle winding:** front faces are counter-clockwise, so clockwise triangles vanish under back-face culling.

**Calling `AddSplinePoint` with `bUpdateSpline = true` in a loop:** each call rebuilds the whole reparameterization table. Pass `false` and call `UpdateSpline()` once.

**Spacing instances by spline input key:** the key is not proportional to arc length. Step by distance and use `GetTransformAtDistanceAlongSpline`.

**`bMarkRenderStateDirty = true` on every instance update:** each call re-uploads the instance buffer. Leave it `false` in the loop and call `MarkRenderStateDirty()` once.

**Expecting Nanite from `UProceduralMeshComponent`:** it has no Nanite path. Bake to a `UStaticMesh` in the editor with `CopyMeshToStaticMesh` (editor-only) or scatter Nanite static meshes with PCG and instanced components.

## Related Skills

- `ue-actor-component-architecture` — component construction, registration, attachment and lifecycle for the components created here
- `ue-physics-collision` — collision profiles, body setup, complex vs simple collision, traces used to project scatter onto terrain
- `ue-materials-rendering` — material instances, PerInstanceCustomData, Nanite and virtual texturing for generated geometry
- `ue-world-level-streaming` — World Partition, data layers and HLODs that PCG partitioning and runtime generation build on
- `ue-async-threading` — `ParallelFor`, `Async`, task graph and thread-safety rules for background mesh and point computation
- `ue-mass-entity` — large agent populations, an alternative to instanced components for crowds
- `ue-data-assets-tables` — data assets and data tables that drive generation parameters and mesh/prop tables
- `ue-niagara-effects` — Niagara systems, user parameters, data interfaces and data channels

## Advanced Geometry & Terrain Coordination (ARC 02)

- Generate parametric building massing/facade specs offline with `geometry_architecture_generate`, then let PCG/HISM place modular wall bays, trims, furniture and ornaments; see [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md).
- Drive PCG scatter masks from `terrain_erosion_simulate` and `terrain_hydrology_analyze` outputs (`terrain_derived_masks.py` in [`ue-geological-terrain-authoring`](../ue-geological-terrain-authoring/SKILL.md)); exclude river cells and cliff slopes from foliage rules.
- For native Landscape/PCG asset creation use the API recipes in [`native-landscape-layer-and-pcg-api.md`](../ue-geological-terrain-authoring/references/native-landscape-layer-and-pcg-api.md); kernel tools never write `.umap`/`.uasset` files.
