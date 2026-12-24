---
name: ue-ai-navigation
description: "Use when writing Unreal Engine C++ AI — AI controllers, behavior tree nodes, blackboards, AI perception, navmesh pathfinding, EQS queries or Smart Objects. Also use when the user mentions 'AAIController', 'UBTTaskNode', 'ExecuteTask', 'FinishLatentTask', 'UBlackboardComponent', 'FBlackboardKeySelector', 'UAIPerceptionComponent', 'FAIStimulus', 'UAISenseConfig_Sight', 'MoveTo', 'UNavigationSystemV1', 'ProjectPointToNavigation', 'UNavArea', 'ANavLinkProxy', 'UEnvQueryManager', 'FEnvQueryRequest', 'EQS', 'navmesh', 'USmartObjectSubsystem' or 'ZoneGraph'. For State Tree authoring, see ue-state-trees; for Mass crowds, see ue-mass-entity; for the movement component that executes paths, see ue-character-movement."
---

## Antigravity & SDK V2 Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Adapted from `quodsoler/unreal-engine-skills` (`MIT License`, Copyright (c) 2025 quodsoler)
- **Associated Capability IDs:** `ai-navmesh-patrol`
- **Discovery & Invocation:** Discover capabilities before execution via `uesdk capabilities list` or the `sdk-mcp` gateway (`list_capabilities`, `inspect_capability`). Do not assume live Unreal write execution for `KNOWLEDGE_ONLY` capabilities.
- **Safety & Approval:** Never issue unguarded Unreal mutations. Route scene, asset, and Blueprint writes through the Rust `sdk-mcp` execution gateway and `unreal-antigravity-bridge` with project identity verification, dirty-package checks, and explicit operator approval.
- **Verification & Failure Handling:** After any mutation or C++/Python build step, verify saved packages on disk, editor readback, or bounded PIE telemetry. On identity mismatch, dirty-world block, or timeout, abort cleanly without replaying uncertain writes.

# UE AI and Navigation

Target engine: **UE 5.8**. APIs below are verified against the 5.8 headers; older forms are listed under "Deprecated — do not use".

Classic UE AI runs on a server-only `AAIController` that owns a brain component (`UBehaviorTreeComponent`), a `UBlackboardComponent`, a `UAIPerceptionComponent` and a `UPathFollowingComponent`. Behavior trees, perception and EQS live in the `AIModule`; navmesh generation and queries live in `NavigationSystem`; BT tasks that wrap gameplay tasks need `GameplayTasks`. Smart Objects (`SmartObjectsModule`, plugin `SmartObjects`), ZoneGraph (`ZoneGraph`, Experimental in 5.8), MassAI (Experimental in 5.8) and NavCorridor (Experimental in 5.8) are opt-in plugins. Add what you use to `PublicDependencyModuleNames` in your `.Build.cs`, e.g. `"AIModule", "NavigationSystem", "GameplayTasks"`.

## Context

Read `.agents/ue-project-context.md` if it exists (module names, conventions, enabled plugins, GAS/networking setup). Do not stop if it is missing.

Identify the area from the request and the codebase. Ask only when two plausible readings would produce different code.

| Request is about… | Go to |
|---|---|
| Possessing a pawn, running a tree, move requests, focus | [AI Controller](#ai-controller) |
| Reading/writing AI knowledge, key selectors, observers | [Blackboard](#blackboard) |
| Custom tasks, decorators, services, node memory | [Behavior Tree Nodes](#behavior-tree-nodes) |
| Sight/hearing/damage senses, stimuli sources | [AI Perception](#ai-perception) |
| Path queries, projection, random points, invokers | [Navigation and Pathfinding](#navigation-and-pathfinding) |
| Area costs, query filters, jump/off-mesh links | [Nav Areas, Filters and Off-Mesh Links](#nav-areas-filters-and-off-mesh-links) |
| Cover/flank/patrol point selection, custom contexts | [EQS Environment Query System](#eqs-environment-query-system) |
| State Tree instead of a behavior tree | [State Tree for AI](#state-tree-for-ai) |
| Interactable world objects, slot claiming | [Smart Objects](#smart-objects) |
| Lane-based crowds, large agent counts | [ZoneGraph, MassAI and NavCorridor](#zonegraph-massai-and-navcorridor) |

## Implementation recipes

Review the [AI controller and behavior recipes](references/ai-controller-and-behavior-recipes.md) for implementation examples.

## Navigation and Pathfinding

```cpp
#include "NavigationPath.h"
#include "NavigationSystem.h"

UNavigationSystemV1* NavSys = UNavigationSystemV1::GetCurrent(GetWorld());
if (!NavSys) { return; }

FNavLocation RandomPoint;
const bool bFoundRandom = NavSys->GetRandomReachablePointInRadius(Origin, 1500.f, RandomPoint);

FNavLocation Projected;
const bool bOnNavMesh = NavSys->ProjectPointToNavigation(WorldLocation, Projected, FVector(500.f, 500.f, 500.f));

// Blueprint-facing helpers, equally usable from C++ (all static, all take a world context):
UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), Start, End, GetPawn());
const bool bReachable = Path && Path->IsValid() && !Path->IsPartial();

FVector HitLocation;
const bool bBlocked = UNavigationSystemV1::NavigationRaycast(GetWorld(), Start, End, HitLocation);

// Native path, with the full FNavPathPoint list:
const FPathFindingQuery Query(this, *NavSys->GetDefaultNavDataInstance(), Start, End);
const FPathFindingResult Result = NavSys->FindPathSync(Query);
const int32 NumPoints = Result.IsSuccessful() ? Result.Path->GetPathPoints().Num() : 0;
```

`UNavigationPath` exposes `PathPoints`, `GetPathLength()`, `IsValid()` and `IsPartial()`; `FPathFindingResult` exposes `Path`, `IsSuccessful()` and `IsPartial()`.

Async: `FindPathAsync(const FNavAgentProperties&, FPathFindingQuery, const FNavPathQueryDelegate&, EPathFindingMode::Type)`; the delegate is `DECLARE_DELEGATE_ThreeParams(FNavPathQueryDelegate, uint32 QueryID, ENavigationQueryResult::Type, FNavPathSharedPtr)`, so a handler with any other signature will not compile.

| Situation | Do this |
|---|---|
| No navmesh at all | Place an `ANavMeshBoundsVolume`; without one no tiles generate |
| Procedural / runtime geometry | Set the navmesh Runtime Generation to Dynamic; registering or moving navigation-relevant components dirties and rebuilds only the touched tiles (`AddDirtyArea`, `NavigationSystem.h:973`). `NavSys->Build()` rebuilds all nav data — use it once after bulk generation, not per change |
| Open world / streamed levels | Add `UNavigationInvokerComponent` to AI pawns and set `TileGenerationRadius` / `TileRemovalRadius` (or `SetGenerationRadii`) |
| Flying or swimming agents | Set `FNavAgentProperties::bCanFly` / `bCanSwim` on the movement component's `NavAgentProps`; the agent only uses nav data whose flags match |
| Crowd avoidance between many agents | Use `UCrowdFollowingComponent` and `SetCrowdSimulationState`, `SetCrowdAvoidanceQuality`, `SetCrowdSeparationWeight`, `SetCrowdCollisionQueryRange` |

Agent generation settings live on `ARecastNavMesh` (`Cast<ARecastNavMesh>(NavSys->GetDefaultNavDataInstance())`): `AgentRadius`, `AgentHeight`, `AgentMaxSlope`, `TileSizeUU`, and per-resolution step height through `GetAgentMaxStepHeight(ENavigationDataResolution)` / `SetAgentMaxStepHeight(ENavigationDataResolution, float)`. Tiles are identified by `FNavTileRef`, not raw indices — `GetNavMeshTileBounds(FNavTileRef)` and `GetNavMeshTileXY(FNavTileRef, int32&, int32&, int32&)` are the current overloads.

## Nav Areas, Filters and Off-Mesh Links

Subclass `UNavArea` per traversal domain and set `DefaultCost`, `FixedAreaEnteringCost` and `DrawColor`. Built-in areas: `UNavArea_Default`, `UNavArea_Null` (unwalkable), `UNavArea_Obstacle`, `UNavArea_LowHeight`, and `UNavAreaMeta_SwitchByAgent` for per-agent substitution. Paint areas at runtime with `UNavModifierComponent` (`AreaClass`, optional `AreaClassToReplace`, `FailsafeExtent`, `bIncludeAgentHeight`, and the setters `SetAreaClass` / `SetAreaClassToReplace`) or in-level with `ANavModifierVolume`.

**Per-mesh walkable areas.** `UNavCollisionBase` has two mutually exclusive modes: `bIsDynamicObstacle` paints an obstacle modifier after generation, while `bUseSurfaceArea` makes `UNavCollision::AreaClass` flow into rasterization, so the mesh's own triangles become that area. Use the surface mode when a mesh *is* the terrain type (mud, water, rooftop) rather than an obstacle on it.

A query filter is a `UNavigationQueryFilter` subclass — it needs a real class body, not a forward declaration:

```cpp
// MyNavFilter.h
#pragma once

#include "CoreMinimal.h"
#include "NavFilters/NavigationQueryFilter.h"
#include "MyNavFilter.generated.h"

UCLASS()
class MYGAME_API UMyNavFilter : public UNavigationQueryFilter
{
    GENERATED_BODY()

public:
    UMyNavFilter();
};

// MyNavFilter.cpp
#include "MyNavFilter.h"
#include "NavAreas/NavArea_Obstacle.h"

UMyNavFilter::UMyNavFilter()
{
    FNavigationFilterArea& AvoidObstacles = Areas.AddDefaulted_GetRef();
    AvoidObstacles.AreaClass = UNavArea_Obstacle::StaticClass();
    AvoidObstacles.bIsExcluded = true;
}
```

Pass it as the `FilterClass` argument: `MoveToActor(Target, -1.f, true, true, true, UMyNavFilter::StaticClass());`. Each `FNavigationFilterArea` entry can instead override cost with `bOverrideTravelCost` + `TravelCostOverride` or `bOverrideEnteringCost` + `EnteringCostOverride`. `UNavigationQueryFilter::GetQueryFilter(NavData, Querier, FilterClass)` resolves the runtime `FSharedConstNavQueryFilter`; override `InitializeFilter(const ANavigationData&, const UObject*, FNavigationQueryFilter&)` for dynamic rules.

**Off-mesh links.** Drop an `ANavLinkProxy` in the level: its `PointLinks` array holds simple links, `SegmentLinks` holds segment links, and its `UNavLinkCustomComponent` (via `GetSmartLinkComp()`) gives you the smart-link path — `SetLinkData(RelativeStart, RelativeEnd, ENavLinkDirection::Type)`, `SetEnabled(bool)`, `SetEnabledArea(TSubclassOf<UNavArea>)`, and `SetMoveReachedLink(FOnMoveReachedLink const&)` to run code (a jump, a ladder climb) when an agent reaches the link. `ANavLinkProxy::OnSmartLinkReached` is the Blueprint-facing equivalent. Recast can also generate jump links automatically from the `NavLinkJumpConfigs` array of `FNavLinkGenerationJumpConfig` on `ARecastNavMesh`.

## EQS Environment Query System

```cpp
#include "EnvironmentQuery/EnvQueryManager.h"
#include "EnvironmentQuery/EnvQueryTypes.h"

// AMyAIController declares: TObjectPtr<UEnvQuery> FindCoverQuery and
// void HandleCoverQueryFinished(TSharedPtr<FEnvQueryResult> Result).
void AMyAIController::RunCoverQuery()
{
    if (!FindCoverQuery) { return; }

    // Querier = pawn; a controller querier puts the Querier context at the controller (EnvQueryContext_Querier.cpp:19-21)
    FEnvQueryRequest Request(FindCoverQuery, GetPawn());
    Request.SetFloatParam(TEXT("SearchRadius"), 1200.f);
    Request.Execute(EEnvQueryRunMode::SingleResult, this, &AMyAIController::HandleCoverQueryFinished);
}

void AMyAIController::HandleCoverQueryFinished(TSharedPtr<FEnvQueryResult> Result)
{
    UBlackboardComponent* BlackboardComp = GetBlackboardComponent();
    if (BlackboardComp && Result.IsValid() && Result->IsSuccessful())
    {
        BlackboardComp->SetValueAsVector(TEXT("CoverLocation"), Result->GetItemAsLocation(0));
    }
}
```

`FQueryFinishedSignature` is `DECLARE_DELEGATE_OneParam(FQueryFinishedSignature, TSharedPtr<FEnvQueryResult>)`. Run modes: `SingleResult`, `RandomBest5Pct`, `RandomBest25Pct`, `AllMatching`. Results expose `Items`, `GetItemAsLocation(int32)`, `GetItemAsActor(int32)`, `GetItemScore(int32)`, `IsSuccessful()`, `IsAborted()`. Other entry points: `UEnvQueryManager::GetCurrent(WorldContextObject)->RunQuery(Request, RunMode, FinishDelegate)` returns the query id for cancellation; `RunInstantQuery(Request, RunMode)` blocks and returns the result on the spot (use sparingly); `UEnvQueryManager::RunEQSQuery(WorldContextObject, QueryTemplate, Querier, RunMode, WrapperClass)` is the Blueprint wrapper.

Subclass hooks, all const: `UEnvQueryGenerator::GenerateItems(FEnvQueryInstance&)`, `UEnvQueryTest::RunTest(FEnvQueryInstance&)`, `UEnvQueryContext::ProvideContext(FEnvQueryInstance&, FEnvQueryContextData&)`. Blueprint contexts derive from `UEnvQueryContext_BlueprintBase` and implement `ProvideSingleActor`, `ProvideSingleLocation`, `ProvideActorsSet` or `ProvideLocationsSet`.

Place an `AEQSTestingPawn` (`EnvironmentQuery/EQSTestingPawn.h`) in the level to preview a query's scored items in-editor without PIE; set its `QueryTemplate` and `QueryConfig`.

Generator and test property tables, a custom C++ context, scoring recipes and ready-made query configurations: [EQS reference](references/eqs-reference.md).

## State Tree for AI

Behavior trees suit reactive combat with priority-based interrupts; State Trees suit flatter state machines and Smart Object flows. For AI, use `UStateTreeAIComponent` (from `Components/StateTreeAIComponent.h`) rather than the plain `UStateTreeComponent`: it returns `UStateTreeAIComponentSchema`, which guarantees an `AAIController` context value. Build.cs needs `StateTreeModule` **and** `GameplayStateTreeModule`.

Task, condition, evaluator and schema authoring belongs to `ue-state-trees`.

## Smart Objects

`SmartObjects` is an opt-in plugin (`SmartObjectsModule`). Put a `USmartObjectComponent` on world actors and give it a `USmartObjectDefinition` (`GetDefinition()` / `SetDefinition()`); AI finds and claims slots through `USmartObjectSubsystem`.

```cpp
#include "SmartObjectSubsystem.h"
#include "SmartObjectRequestTypes.h" // FSmartObjectRequest, FSmartObjectRequestFilter, FSmartObjectRequestResult

USmartObjectSubsystem* Subsystem = USmartObjectSubsystem::GetCurrent(GetWorld());
if (!Subsystem) { return; }

FSmartObjectRequestFilter Filter;
const FSmartObjectRequest Request(FBox::BuildAABB(Origin, FVector(500.f)), Filter);
const FSmartObjectRequestResult Result = Subsystem->FindSmartObject(Request, GetPawn());
if (Result.IsValid())
{
    const FSmartObjectClaimHandle Claim = Subsystem->MarkSlotAsClaimed(Result.SlotHandle, ESmartObjectClaimPriority::Normal);
    FVector SlotLocation;
    if (Subsystem->GetSlotLocation(Claim, SlotLocation))
    {
        MoveToLocation(SlotLocation);
    }
    Subsystem->MarkSlotAsFree(Claim); // in real code, only once the interaction ends
}
```

`ESmartObjectClaimPriority` values are `Low`, `BelowNormal`, `Normal`, `AboveNormal`, `High`. `FindSmartObjects` returns every match; `FindSmartObjectsInList` restricts the search to actors you already have. The `GameplayBehaviorSmartObjects` plugin (Experimental in 5.8) adds `GameplayBehavior`-driven slot behaviours, and `UBlackboardKeyType_SOClaimHandle` lets a BT hold a claim handle in a blackboard key.

## ZoneGraph, MassAI and NavCorridor

| Plugin | Maturity in 5.8 | Use it for | Entry points |
|---|---|---|---|
| ZoneGraph | Experimental | Lane graphs for traffic and pedestrian flow instead of free navmesh movement | `UZoneGraphSubsystem::FindNearestLane` / `FindOverlappingLanes`, `AZoneGraphData`, `UZoneShapeComponent`, `UE::ZoneGraph::Query` helpers |
| MassAI | Experimental | Thousands of lightweight agents with no actor per agent | `UMassStateTreeProcessor`, `FMassStateTreeExecutionContext`, modules `MassAIBehavior`, `MassNavigation`, `MassZoneGraphNavigation`, `MassNavMeshNavigation` |
| NavCorridor | Experimental | Steering inside a corridor around a navmesh path rather than along its polyline | `FNavCorridor`, `FNavCorridorParams`, `FNavCorridorPortal`, `FNavCorridorLocation` |

Mass agent authoring, fragments and processors belong to `ue-mass-entity`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `EPointOnCircleSpacingMethod` | `EEnvQueryPointSpacingMethod` | `UE_DEPRECATED(5.8)` in `EnvironmentQuery/Generators/EnvQueryGenerator_OnCircle.h:15` |
| `USmartObjectComponent::SetSmartObjectEnabled` (BlueprintPure) | `K2_SetSmartObjectEnabled` | `UE_DEPRECATED(5.8)` in `SmartObjectComponent.h:101` |
| `USmartObjectComponent::SetSmartObjectEnabledForReason` (BlueprintPure) | `K2_SetSmartObjectEnabledForReason` | `UE_DEPRECATED(5.8)` in `SmartObjectComponent.h:118` |
| `FNavLinkGenerationJumpDownConfig` | `FNavLinkGenerationJumpConfig` | `UE_DEPRECATED(5.7)` in `NavMesh/LinkGenerationConfig.h:159` |
| `UAIPerceptionComponent::RefreshStimulus` | `ConditionallyStoreSuccessfulStimulus(FAIStimulus&, const FAIStimulus&)` | `UE_DEPRECATED(5.6)` in `Perception/AIPerceptionComponent.h:448` |
| `UPathFollowingComponent::SetMovementComponent(UNavMovementComponent*)` | `SetNavMovementInterface(INavMovementInterface*)` (the deprecation message's `SetNavMoveInterface` does not exist) | `UE_DEPRECATED(5.5)` in `Navigation/PathFollowingComponent.h:282`; replacement at `:286` |
| `ARecastNavMesh` tile functions taking `int32 TileIndex` | overloads taking `FNavTileRef` | `UE_DEPRECATED(5.5)` in `NavMesh/RecastNavMesh.h:1134,1141,1151,1161` |
| `ARecastNavMesh::AgentMaxStepHeight` | `GetAgentMaxStepHeight(ENavigationDataResolution)` / `NavMeshResolutionParams` | `UE_DEPRECATED(all)` in `NavMesh/RecastNavMesh.h:718` |
| `UBehaviorTreeComponent::RequestExecution(const UBTDecorator*)` | `RequestBranchEvaluation` | "replaced by" comment, `BehaviorTree/BehaviorTreeComponent.h:153` |
| `UNavigationSystemV1::K2_GetRandomPointInNavigableRadius` | `K2_GetRandomLocationInNavigableRadius` | `DeprecatedFunction` in `NavigationSystem.h:1484` |

## Common Mistakes

**Forgetting the notify-flags macro:** a `TickTask` or `OnSearchStart` override never runs unless the constructor calls `INIT_TASK_NODE_NOTIFY_FLAGS()` / `INIT_SERVICE_NODE_NOTIFY_FLAGS()` — the flags, not the override, decide what the tree calls.

**Per-instance state as a member:** BT node objects are shared by every AI running the tree, so `float ElapsedTime;` as a `UPROPERTY` is a cross-agent data race. Put it in a struct sized by `GetInstanceMemorySize()` and reach it with `CastInstanceNodeMemory<T>()`.

**Returning `InProgress` and never finishing:** the task hangs forever. Every latent path must end in `FinishLatentTask` or `FinishLatentAbort`.

**Blackboard mistakes:** `FOnBlackboardChangeNotification` returns `EBlackboardNotificationResult`, so a void observer will not bind; and BT nodes should expose a `FBlackboardKeySelector` rather than hard-coding key names, so designers can rebind and `ResolveSelectedKey` can validate against the asset.

**No `ANavMeshBoundsVolume`:** with no bounds volume no tiles generate and every `MoveTo` fails silently. For procedural geometry use Dynamic runtime generation (plus one `NavSys->Build()` after bulk generation), or `UNavigationInvokerComponent`.

**Assuming the AI exists on clients:** `AAIController` is server-only. Replicate results through the pawn's replicated properties; the blackboard and behavior tree are not replicated.

**Polling instead of throttling:** prefer `UBTDecorator_Blackboard` with `FlowAbortMode` or `WaitForMessage` over per-frame checks; keep service `Interval` at or above 0.5 s with a `RandomDeviation`; gate EQS with `UBTDecorator_Cooldown`, prefer `SingleResult` over `AllMatching`, and put cheap filter tests before trace and pathfinding tests.

## Related Skills

For agent queries, changing tile generations, partial routes and crowd avoidance, use the [Recast and Detour validation reference](references/recast-first-wave.md). Validate against Unreal's configured navigation features and engine build.

- `ue-state-trees` — State Tree tasks, conditions, evaluators, schemas and Mass behaviours
- `ue-mass-entity` — Mass fragments, processors and crowd simulation for large agent counts
- `ue-character-movement` — the movement component that executes the paths this skill requests
- `ue-gameplay-framework` — GameMode spawning, controller/pawn ownership, possession lifecycle
- `ue-physics-collision` — trace channels and collision responses used by sight and EQS trace tests
- `ue-gameplay-tags-messaging` — gameplay tags used by `UBTDecorator_CheckGameplayTagsOnActor` and EQS tag tests
- `ue-actor-component-architecture` — component creation, ownership and replication patterns
- `ue-mover` — the Mover plugin: movement modes, layered moves and rollback networking
- `ue-testing-debugging` — automation tests, logging, assertions, profiling and debug drawing

## Captured native paths

Use simulation_navigation_validate on a guarded native capture before using a path. Check returned generation, status, path bounds and endpoint tolerance. The fixture does not verify corridor geometry or run Unreal. See the [simulation kernel implementation report](../../../../docs/spatial-simulation-engineering/KERNEL_IMPLEMENTATION_REPORT.md) for provenance, measured constraints and offline validation.
