# Extended guidance: ue-mover

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Backends and Networking

`IMoverBackendLiaisonInterface` (`Backends/MoverBackendLiaison.h`) is the contract: `GetCurrentSimTimeMs()`, `GetCurrentSimFrame()`, `IsAsync()`, `IsFixedDt()`, `ShouldResim()`, the pending/presentation sync-state accessors, and `OnSimulationRollback(NewSyncState, NewBaseTimeStep, PreRollbackTimeStep)`. Set the implementing component class on `UMoverComponent::BackendClass`.

| Backend | Use for | Notes |
|---|---|---|
| `UMoverNetworkPredictionLiaisonComponent` | networked or standalone play | Network Prediction (Beta in 5.8); fixed or independent ticking, rollback + resim |
| `UMoverStandaloneLiaisonComponent` | standalone, no physics-driven movement | no Network Prediction overhead |
| `UChaosMoverBackendComponent` | physics-driven pawns | ChaosMover (Experimental in 5.8); async, fixed dt, Chaos Networked Physics |

Network model: every endpoint simulates a shared timeline, clients running slightly ahead. Clients send only input cmds for a given sim frame; the server buffers them, simulates, and broadcasts state. Clients compare and decide whether to roll back and resimulate — `FMoverSyncState::ShouldReconcile` compares `MovementMode`, `SyncStateCollection` and `MovementModifiers`.

Consequences for your code:

- Everything the simulation reads next frame must be in the sync state (or aux state) and must `NetSerialize`. State cached on a mode object, a layered move that skips a field in `NetSerialize`, or blackboard data is not restored on rollback.
- `GenerateMove` / `SimulationTick` / `ApplyMovementEffect` re-run during resimulation. Keep them deterministic: no RNG without seeded state, no spawning, no one-shot audio or VFX. Use `FMoverTimeStep::bIsResimulating` and `FMoverEventContext::bIsCausedByRollback` to gate cosmetic work.
- `ProduceInput` does **not** re-run on resim, and runs only on the controlling instance — aim assist and lock-on belong there, movement logic does not.
- Simulated proxies: prefer `ENetworkLOD::Interpolated`; forward prediction of other players mispredicts on direction changes and jumps.
- Mover does not solve GAS/movement synchronisation; GAS still replicates independently.

For RPC rules, net roles, `DOREPLIFETIME` and push model, see `ue-networking-replication`.

## Reading State and Events

```cpp
static void MyReadMoverState(const UMoverComponent& MoverComp)
{
    const FMoverSyncState& SyncState = MoverComp.GetSyncState();
    const FName ModeName             = MoverComp.GetMovementModeName();
    const FVector Velocity           = MoverComp.GetVelocity();
    const FVector Intent             = MoverComp.GetMovementIntent();
    const FRotator TargetOrientation = MoverComp.GetTargetOrientation();
    const bool bGrounded             = MoverComp.HasGameplayTag(Mover_IsOnGround, /*bExactMatch=*/false);

    FHitResult FloorHit;
    const bool bHasFloor = MoverComp.TryGetFloorCheckHitResult(FloorHit);

    UE_LOG(LogMyGame, Verbose, TEXT("%s: mode %s, speed %.1f, grounded %d, floor %d, intent %s, facing %s"),
        *SyncState.MovementMode.ToString(), *ModeName.ToString(), Velocity.Size(),
        bGrounded ? 1 : 0, bHasFloor ? 1 : 0, *Intent.ToString(), *TargetOrientation.ToString());
}
```

Multicast delegates on `UMoverComponent`: `OnPreSimulationTick` (`FMover_OnPreSimTick`), `OnPostSimulationTick` (`FMover_OnPostSimTick`), `OnPostMovement` (`FMover_OnPostMovement`), `OnPostSimulationRollback` (`FMover_OnPostSimRollback`), `OnMovementModeChanged` (`FMover_OnMovementModeChanged`), `OnTeleportSucceeded`, `OnTeleportFailed`, `OnBasedMovementApplied`, `OnGameplayTagAdded`, `OnGameplayTagRemoved`, `OnMovementTransitionTriggered`, `OnPostFinalize`, plus the C++-only `OnPostSimEventReceived`. `UCharacterMoverComponent` adds `OnStanceChanged`.

Native tags declared in `MoverTypes.h`: `Mover_IsOnGround`, `Mover_IsInAir`, `Mover_IsFalling`, `Mover_IsFlying`, `Mover_IsSwimming`, `Mover_IsCrouching`, `Mover_IsNavWalking`, `Mover_AnimRootMotion`, `Mover_SkipAnimRootMotion`, `Mover_SkipVerticalAnimRootMotion`, `Mover_DisableLanding`. Add your own with `AddGameplayTag` / `RemoveGameplayTag`; query with `HasGameplayTag` or `GetGameplayTags()`.

## Integration Points

- **Animation** — `GetPredictedTrajectory(FMoverPredictTrajectoryParams)` returns `TArray<FTrajectorySampleInfo>` for motion matching. `FLayeredMove_AnimRootMotion` and `FLayeredMove_AnimRootMotion_SimDriven` drive root motion; `ConvertLocalRootMotionToWorld` plus `ProcessLocalRootMotionDelegate` / `ProcessWorldRootMotionDelegate` let Motion Warping hook in. `MoverAnimNext` (Experimental in 5.8) bridges to UAF. Montages and anim graph belong to `ue-animation-system`.
- **AI** — add `UNavMoverComponent` alongside the Mover component; it implements `INavMovementInterface` and `IRVOAvoidanceInterface`, and `ConsumeNavMovementData(OutIntent, OutVelocity)` feeds `ProduceInput`. `UNavWalkingMode` / `UAsyncNavWalkingMode` project onto the navmesh. Navmesh generation and queries belong to `ue-ai-navigation`.
- **Mass** — `MoverIntegrations` (Experimental in 5.8) supplies `UMoverMassAgentTrait`, `UMoverMassAgentOrientationSyncTrait` and `UMassMoverInputComponent` (an `IMoverInputProducerInterface` component). Entity/processor design belongs to `ue-mass-entity`.
- **Physics** — kinematic modes sweep with `UMovementUtils::TrySafeMoveUpdatedComponent` and `TryMoveToSlideAlongSurface`; impacts route through `HandleImpact(FMoverOnImpactParams&)`. ChaosMover instead drives a Chaos character-ground constraint on the physics thread. Channels, sweeps and responses belong to `ue-physics-collision`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `UBaseMovementMode::OnActivate()` | `Activate()` | `UE_DEPRECATED(5.6)` in `MovementMode.h` |
| `UBaseMovementMode::OnDeactivate()` | `Deactivate()` | `UE_DEPRECATED(5.6)` in `MovementMode.h` |
| `UBaseMovementMode::OnGenerateMove()` | `GenerateMove_Implementation()` | `UE_DEPRECATED(5.6)` in `MovementMode.h` |
| `UBaseMovementMode::OnSimulationTick()` | `SimulationTick_Implementation()` | `UE_DEPRECATED(5.6)` in `MovementMode.h` |
| `UBaseMovementModeTransition::OnEvaluate()` | `Evaluate_Implementation()` | `UE_DEPRECATED(5.6)` in `MovementModeTransition.h` |
| `UBaseMovementModeTransition::OnTrigger()` | `Trigger_Implementation()` | `UE_DEPRECATED(5.6)` in `MovementModeTransition.h` |
| `UMoverComponent::GetFutureTrajectory()` | `GetPredictedTrajectory()` | `UE_DEPRECATED(5.5)` in `MoverComponent.h` |
| `UMoverComponent::HasValidCachedState()` | nothing — state is always valid now | `UE_DEPRECATED(5.6)` in `MoverComponent.h` |
| `UMoverComponent::HasValidCachedInputCmd()` | nothing — input cmd is always valid now | `UE_DEPRECATED(5.6)` in `MoverComponent.h` |
| `SetTransforms_WorldSpace(Loc, Orient, Velocity, Base, BaseBone)` | the overload taking `FVector WorldAngularVelocityDegrees` | `UE_DEPRECATED(5.7)` in `MoverDataModelTypes.h` |
| `UMovementUtils::ComputeAngularVelocity(FRotator, ...)` | `ComputeAngularVelocityDegrees()` | `UE_DEPRECATED(5.7)` in `MoveLibrary/MovementUtils.h` |
| `UMovementUtils::ApplyAngularVelocity(FRotator, FRotator, float)` | `ApplyAngularVelocityToRotator()` / `ApplyAngularVelocityToQuat()` | `UE_DEPRECATED(5.7)` in `MoveLibrary/MovementUtils.h` |
| `UMovementUtils::IsAngularVelocityZero(FRotator)` | angular velocity is an `FVector` — test it directly | `UE_DEPRECATED(5.7)` in `MoveLibrary/MovementUtils.h` |
| `UFloorQueryUtils::FindFloor` / `ComputeFloorDist` with loose float params | the overloads taking `FFloorCheckSettings` | `UE_DEPRECATED(5.8)` in `MoveLibrary/FloorQueryUtils.h` |
| `UAirMovementUtils::IsValidLandingSpot` / `TryMoveToFallAlongSurface` / `TestFallingMoveAlongHitSurface` with loose float params | the `FFloorCheckSettings` overloads | `UE_DEPRECATED(5.8)` in `MoveLibrary/AirMovementUtils.h` |
| `UGroundMovementUtils::TryMoveToStepUp` / `TestMoveToStepOver` with loose float params | the `FFloorCheckSettings` overloads | `UE_DEPRECATED(5.8)` in `MoveLibrary/GroundMovementUtils.h` |
| `EBlackboardPersistencePolicy::NextFrameOnly` | `EBlackboardPersistencePolicy::ThroughNextFrame` | `UE_DEPRECATED(5.8)` in `MoveLibrary/RollbackBlackboard.h` |

## Common Mistakes

**Storing per-frame state on the mode object:** a mode is a shared instanced `UObject`, not per-frame storage. A member written in `SimulationTick` is never rolled back, so it silently desyncs under latency. Put it in a `FMoverDataStructBase` inside `FMoverSyncState` and add the type to `PersistentSyncStateDataTypes`.

**Forgetting the backend:** `UMoverComponent` has no `TickComponent`-driven update. With no `BackendClass` set to a component implementing `IMoverBackendLiaisonInterface` — and, for the Network Prediction liaison, the `NetworkPrediction` plugin enabled — the actor simply never moves.

**Mixing CMC and Mover on one pawn:** two components fighting over the same root produces jitter and corrections. Pick one; `UMoverComponent` does not need `ACharacter`.

**Assuming CMC APIs exist:**
```cpp
// WRONG — no such members on UMoverComponent
MoverComp.Velocity = FVector(0.0, 0.0, 600.0);
MoverComp.SetMovementMode(MOVE_Flying);

// RIGHT
static void MyStartFlyingJump(UMoverComponent& MoverComp)
{
    TSharedPtr<FLayeredMove_JumpImpulseOverDuration> Jump = MakeShared<FLayeredMove_JumpImpulseOverDuration>();
    Jump->UpwardsSpeed = 600.f;
    MoverComp.QueueLayeredMove(Jump);
    MoverComp.QueueNextMode(DefaultModeNames::Flying);
}
```

**Omitting a field from `NetSerialize`:** a layered move or state struct that serializes only some of its fields replays with different values after a correction, producing rubber-banding that appears only under latency. Serialize everything the move reads, and call `Super::NetSerialize(Ar)` first.

**Queueing a move you then mutate:** `QueueLayeredMove`, `QueueMovementModifier` and `QueueInstantMovementEffect` keep your `TSharedPtr` in a queue that the simulation (possibly on another thread) flushes later, and the sync state clones it after that. Changes made afterwards race with the simulation and may or may not be seen — never touch the struct once queued.

**Expecting an immediate mode change:** `QueueNextMode` takes effect on the next simulation frame, not the calling frame. Read back with `GetNextMovementModeName()`, not `GetMovementModeName()`.

**Spawning or playing effects inside the simulation:** mode and layered-move code re-runs during resimulation. Gate cosmetic work on `!TimeStep.bIsResimulating`, or do it from `OnPostFinalize` / `OnMovementModeChanged`.

**Two modifiers of the same type:** Mover keeps only one per type because the default `Matches` compares the struct type. Override `Matches` with fields your `NetSerialize` also writes if you need several.

**Trusting the blackboard:** `UMoverBlackboard` entries are invalidated on rollback and on mode changes. Always handle `TryGet` returning false, and never read a value as a different type than it was stored with.

## Related Skills

- `ue-character-movement` — `UCharacterMovementComponent`, `ACharacter`, `FSavedMove_Character`; the system Mover is intended to succeed
- `ue-networking-replication` — net roles, RPCs, `DOREPLIFETIME`, push model, relevancy; the replication layer under the Mover backends
- `ue-animation-system` — montages, anim graph, root motion and motion matching fed by Mover trajectories
- `ue-ai-navigation` — navmesh generation, pathfollowing and avoidance behind `UNavMoverComponent` and `UNavWalkingMode`
- `ue-physics-collision` — collision channels, sweeps and Chaos bodies used by Mover sweeps and the ChaosMover backend
- `ue-gameplay-framework` — pawn, controller and possession wiring around a Mover actor
- `ue-input-system` — Enhanced Input actions and mappings that feed `ProduceInput`
- `ue-mass-entity` — Mass entities and processors behind the `MoverIntegrations` traits
