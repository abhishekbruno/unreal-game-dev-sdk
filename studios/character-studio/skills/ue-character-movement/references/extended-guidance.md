# Extended guidance: ue-character-movement

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Root Motion

`FRootMotionSource` (`GameFramework/RootMotionSource.h`) drives movement from gameplay code. Base fields: `Priority` (`uint16`, higher wins), `LocalID` (`uint16`), `InstanceName`, `Duration` (negative means it runs until removed), `AccumulateMode` (`ERootMotionAccumulateMode::Override` or `Additive`), `FinishVelocityParams` (`ERootMotionFinishVelocityMode`).

| Struct | Key fields | Use |
|---|---|---|
| `FRootMotionSource_ConstantForce` | `Force`, `StrengthOverTime` | Knockback, wind |
| `FRootMotionSource_RadialForce` | `Location`, `LocationActor`, `Radius`, `Strength`, `bIsPush`, `bNoZForce` | Explosions, vortex |
| `FRootMotionSource_MoveToForce` | `StartLocation`, `TargetLocation`, `PathOffsetCurve` | Dash to a fixed point |
| `FRootMotionSource_MoveToDynamicForce` | `StartLocation`, `SetTargetLocation()` | Homing dash |
| `FRootMotionSource_JumpForce` | `Rotation`, `Distance`, `Height`, `TimeMappingCurve` | Targeted jump arc |

```cpp
// UCharacterMovementComponent
uint16 ApplyRootMotionSource(TSharedPtr<FRootMotionSource> SourcePtr);
TSharedPtr<FRootMotionSource> GetRootMotionSource(FName InstanceName);
TSharedPtr<FRootMotionSource> GetRootMotionSourceByID(uint16 RootMotionSourceID);
void RemoveRootMotionSource(FName InstanceName);
void RemoveRootMotionSourceByID(uint16 RootMotionSourceID);
bool HasRootMotionSources() const;
```

```cpp
TSharedPtr<FRootMotionSource_ConstantForce> Knockback = MakeShared<FRootMotionSource_ConstantForce>();
Knockback->InstanceName = TEXT("Knockback");
Knockback->Duration = 0.3f;
Knockback->Force = KnockbackDirection * KnockbackStrength;
Knockback->AccumulateMode = ERootMotionAccumulateMode::Override;
Knockback->Priority = 5;
GetCharacterMovement()->ApplyRootMotionSource(Knockback);
```

Active sources live in `CurrentRootMotion` (`FRootMotionSourceGroup`) and are folded into velocity by `virtual void ApplyRootMotionToVelocity(float deltaTime)`. Animation root motion is a separate path: `RootMotionParams` (`FRootMotionMovementParams`) filled from the anim graph, queried with `HasAnimRootMotion()`, and replicated through `FRepRootMotionMontage`. Montage authoring and `UAnimInstance::SetRootMotionMode` belong to `ue-animation-system`.

## Custom Gravity

```cpp
virtual void SetGravityDirection(const FVector& GravityDir);
bool HasCustomGravity() const;
FVector GetGravityDirection() const;
FQuat GetWorldToGravityTransform() const;
FQuat GetGravityToWorldTransform() const;
FVector RotateGravityToWorld(const FVector& World) const;
FVector RotateWorldToGravity(const FVector& Gravity) const;
FVector ProjectToGravityFloor(const FVector& Vector) const;
FVector::FReal GetGravitySpaceZ(const FVector& Vector) const;
void SetGravitySpaceZ(FVector& Vector, const FVector::FReal Z) const;
```

`GravityDirection`, `WorldToGravityTransform`, `GravityToWorldTransform` and `bHasCustomGravity` are protected — always go through the accessors, and always set the direction with `SetGravityDirection` so the cached quaternions are rebuilt. The default is `UCharacterMovementComponent::DefaultGravityDirection`. Walking, falling and floor detection all operate in gravity space when `HasCustomGravity()` is true; in custom `Phys*` code use `ProjectToGravityFloor` / `GetGravitySpaceZ` instead of hard-coded `Z` arithmetic.

## NavMesh Walking

`MOVE_NavWalking` projects the capsule onto the navmesh instead of sweeping against world geometry — far cheaper for crowds, and the reason AI characters can stand on nothing. `FindNavFloor(const FVector& TestLocation, FNavLocation& NavFloorLocation) const` performs the projection.

| Property | Effect |
|---|---|
| `bProjectNavMeshWalking` | Raycast to underlying geometry to conform height |
| `bProjectNavMeshOnBothWorldChannels` | Use `WorldStatic` and `WorldDynamic` for that raycast |
| `bSlideAlongNavMeshEdge` | Slide along the navmesh edge instead of projecting a point and moving to it |

Avoidance: `bUseRVOAvoidance`, `AvoidanceWeight`, and `AvoidanceGroup` (`FNavAvoidanceMask`) set through `SetAvoidanceGroupMask(const FNavAvoidanceMask&)`. Nav data, queries and pathfinding belong to `ue-ai-navigation`.

## Key Properties

| Property | Default | Notes |
|---|---|---|
| `MaxWalkSpeed` | 600 | Ground speed cap |
| `MaxWalkSpeedCrouched` | 300 | Half of `MaxWalkSpeed` by default |
| `MaxSwimSpeed` | 300 | |
| `MaxFlySpeed` | 600 | |
| `MaxCustomMovementSpeed` | 600 | Cap returned by `GetMaxSpeed()` in `MOVE_Custom` |
| `MaxAcceleration` | 2048 | |
| `BrakingDecelerationWalking` | 2048 | Matches `MaxAcceleration` by default |
| `GroundFriction` | 8 | |
| `GravityScale` | 1 | Multiplier on world gravity |
| `JumpZVelocity` | 420 | |
| `AirControl` | 0.05 | Lateral control while falling |
| `MaxStepHeight` | 45 | |
| `WalkableFloorZ` | 0.71 | About 44.8 degrees; set via `SetWalkableFloorAngle` |
| `MaxSimulationTimeStep` | 0.05 | Sub-step cap |
| `MaxSimulationIterations` | 8 | Sub-steps per frame |
| `NetworkSmoothingMode` | `Exponential` (`CharacterMovementComponent.cpp:718`) | `ENetworkSmoothingMode::Disabled`, `Linear`, `Exponential` |
| `bOrientRotationToMovement` | false | Rotate toward velocity |
| `bUseControllerDesiredRotation` | false | Rotate toward controller rotation |

`bOrientRotationToMovement` and `bUseControllerDesiredRotation` fight each other each frame — pick one.

## ACharacter API

```cpp
virtual void Jump();                                     // BlueprintCallable, sets bPressedJump
virtual void StopJumping();                              // BlueprintCallable
bool CanJumpInternal() const;                            // BlueprintNativeEvent, DisplayName "CanJump"
virtual bool CanJumpInternal_Implementation() const;     // override this
virtual void LaunchCharacter(FVector LaunchVelocity, bool bXYOverride, bool bZOverride);
virtual void Landed(const FHitResult& Hit);
virtual void Crouch(bool bClientSimulation = false);
virtual void UnCrouch(bool bClientSimulation = false);
```

Jump state: `bPressedJump`, `JumpMaxHoldTime`, `JumpMaxCount`, `JumpCurrentCount`, `JumpCurrentCountPreJump`. The CMC side is `virtual bool DoJump(bool bReplayingMoves, float DeltaTime)` and `virtual bool CanAttemptJump() const`. Blueprint events: `OnLanded`, `OnLaunched`, `OnWalkingOffLedge`, `OnReachedJumpApex`.

`bXYOverride`/`bZOverride` replace the corresponding velocity components instead of adding to them; `LaunchCharacter` routes through `UCharacterMovementComponent::Launch(FVector const&)` and `HandlePendingLaunch()`.

Crouching: `bIsCrouched` is the replicated flag; the capsule half-height is `SetCrouchedHalfHeight(const float)` / `GetCrouchedHalfHeight()` on the CMC.

Accessors: `GetCharacterMovement()`, `GetCapsuleComponent()` (`UCapsuleComponent`), `GetMesh()` (`USkeletalMeshComponent`).

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `ACharacter::GetMovementBase()` | `GetMovementBaseObject()` / `GetMovementBaseInterfaceData()` | `UE_DEPRECATED(5.8)` in `GameFramework/Character.h` |
| `UCharacterMovementComponent::GetMovementBase()` | `GetMovementBaseObject()` | `UE_DEPRECATED(5.8)` in `GameFramework/CharacterMovementComponent.h` |
| `SetBase(UPrimitiveComponent*, FName, bool)` | `SetBase(FMovementBaseInterfaceData*, FName, bool)` | `UE_DEPRECATED(5.8)` in `Character.h`, `CharacterMovementComponent.h` |
| Any `MovementBaseUtility` helper taking `const UPrimitiveComponent*` | the same name taking `const FMovementBaseInterfaceData*` (`AddTickDependency`/`RemoveTickDependency` take a non-const `UPrimitiveComponent*` in the old form) | `UE_DEPRECATED(5.8)` in `Character.h` |
| `FBasedMovementInfo::MovementBase` | `FBasedMovementInfo::MovementBaseInterfaceData` | `UE_DEPRECATED(5.8)` in `Character.h` |
| `FRepRootMotionMontage::MovementBase` | `FRepRootMotionMontage::PhysicsObjectOwner` | `UE_DEPRECATED(5.8)` in `Character.h` |
| `FCharacterNetworkMoveData::MovementBase` | `MovementBasePhysicsObjectOwner` | `UE_DEPRECATED(5.8)` in `GameFramework/CharacterMovementReplication.h` |
| `FSavedMove_Character::StartBase` / `EndBase` | `StartMovementBaseInterfaceData` / `EndMovementBaseInterfaceData` | `UE_DEPRECATED(5.8)` in `CharacterMovementComponent.h` |
| `GetLastServerMovementBase()` / `LastServerMovementBase` | `GetLastServerMovementBaseInterfaceData()` / `LastMovementBaseInterfaceData` | `UE_DEPRECATED(5.8)` in `CharacterMovementComponent.h` |
| `ServerMoveHandleClientError`, `ServerCheckClientError`, `ClientAdjustPosition_Implementation`, `RevertMove` and the other `UPrimitiveComponent*` correction virtuals | the `FMovementBaseInterfaceData*` overloads | `UE_DEPRECATED(5.8)` in `CharacterMovementComponent.h` |
| `DoJump(bool bReplayingMoves)` | `DoJump(bool bReplayingMoves, float DeltaTime)` | `UE_DEPRECATED_FORGAME(5.5)` in `CharacterMovementComponent.h` |
| Public `CrouchedHalfHeight` | `SetCrouchedHalfHeight()` / `GetCrouchedHalfHeight()` | `UE_DEPRECATED_FORGAME(5.0)` in `CharacterMovementComponent.h` |
| `SetAvoidanceGroup(int32)` | `SetAvoidanceGroupMask(const FNavAvoidanceMask&)` | `meta=(DeprecatedFunction)` in `CharacterMovementComponent.h` |
| `UNavMovementComponent::bUseAccelerationForPaths`, `FixedPathBrakingDistance`, `bUpdateNavAgentWithOwnersCollision`, `bUseFixedBrakingDistanceForPaths`, `bStopMovementAbortPaths` | the matching `NavMovementProperties.*` field | `UE_DEPRECATED(5.5)` in `GameFramework/NavMovementComponent.h` |
| `ServerMove`, `ServerMoveDual`, `ServerMoveOld`, `ClientAdjustPosition`, `ClientAckGoodMove` RPCs | `ServerMovePacked` / `ClientMoveResponsePacked` | `DEPRECATED_CHARACTER_MOVEMENT_RPC` in `CharacterMovementReplication.h` (`SUPPORT_DEPRECATED_CHARACTER_MOVEMENT_RPCS` defaults to `0`) |

## Common Mistakes

**Treating the movement base as a component:** `GetMovementBase()` is deprecated and `FBasedMovementInfo::MovementBase` no longer carries the base. Read `GetMovementBaseInterfaceData()` and cast `GetMovementBaseObject()` only when you genuinely need a `UPrimitiveComponent`.

**Overriding the `UPrimitiveComponent*` correction virtuals:** a subclass that overrides the deprecated `ServerCheckClientError` / `ClientAdjustPosition_Implementation` overload compiles but is never called, so corrections silently fall back to base behaviour. Override the `FMovementBaseInterfaceData*` overloads.

**Calling `Super::PhysCustom` last, or not at all:** the base implementation forwards to `ACharacter::K2_UpdateCustomMovement`. Call it first, then run your mode.

**Writing `Velocity` directly instead of `CalcVelocity`:** bypasses friction, braking and acceleration clamping.
```cpp
// WRONG
Velocity = GetLastInputVector() * MaxWalkSpeed;
// RIGHT
CalcVelocity(DeltaTime, GroundFriction, false, BrakingDecelerationWalking);
```

**Using `MoveUpdatedComponent` in custom `Phys*` code:** it does not resolve initial penetration, so the capsule gets stuck in geometry. Use `SafeMoveUpdatedComponent`.

**Not saving custom state in `FSavedMove_Character`:** anything not captured in `SetMoveFor` and restored in `PrepMoveFor` is lost during correction replay, which shows up as rubber-banding only under latency.

**Reusing a stack-local network move data container:** `SetNetworkMoveDataContainer` stores a pointer. A container that goes out of scope leaves a dangling pointer on the CMC.

**Setting `WalkableFloorZ` directly:** it is computed from `WalkableFloorAngle`. Call `SetWalkableFloorAngle()` so both stay consistent.

**Hard-coding `Z` while custom gravity is active:** use `ProjectToGravityFloor`, `GetGravitySpaceZ` and `RotateWorldToGravity` instead of `Velocity.Z`.

## Related Skills

- `ue-mover` — the Mover plugin (Experimental in 5.8): `UMoverComponent`, movement modes as data, layered moves, ChaosMover
- `ue-networking-replication` — RPC rules, net roles, `DOREPLIFETIME`, push model, relevancy; the transport CMC prediction rides on
- `ue-animation-system` — montages, anim graph, `SetRootMotionMode`, animation-driven locomotion
- `ue-gameplay-framework` — `ACharacter` in the GameMode/Controller/Pawn hierarchy, possession, input routing
- `ue-physics-collision` — sweeps, collision channels and responses used by floor detection and step-up
- `ue-gameplay-abilities` — abilities and ability tasks that trigger movement modes or root motion sources
- `ue-ai-navigation` — navmesh generation and queries behind `MOVE_NavWalking`, avoidance configuration
- `ue-actor-component-architecture` — actor and component lifecycle, attachment, spawning and tick configuration
- `ue-gameplay-cameras` — spring arms, view targets, camera modifiers, shakes and the Gameplay Camera System
- `ue-input-system` — Enhanced Input actions, mapping contexts, triggers, modifiers and user settings
