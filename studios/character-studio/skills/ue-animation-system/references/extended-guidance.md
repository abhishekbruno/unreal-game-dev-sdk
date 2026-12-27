# Extended guidance: ue-animation-system

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## 5.8 Animation Plugins

Each is disabled by default in the .uproject unless noted; add the module to Build.cs when you use its types.

| Plugin / module | 5.8 maturity | Key types and headers |
|---|---|---|
| `PoseSearch` | production | `FAnimNode_MotionMatching` (`PoseSearch/AnimNode_MotionMatching.h:18`), `UPoseSearchDatabase` (`PoseSearch/PoseSearchDatabase.h:502`); trajectories are `FTransformTrajectorySample` (`Runtime/Engine/Public/Animation/TrajectoryTypes.h:18`) |
| `Chooser` | production | `UChooserTable` (`Chooser.h:22`), `UChooserFunctionLibrary` (`ChooserFunctionLibrary.h:18`) — data-driven asset selection, commonly feeding motion matching |
| `MotionWarping` | Beta in 5.8 | `UMotionWarpingComponent` (`MotionWarpingComponent.h:100`), `URootMotionModifier` (`RootMotionModifier.h:71`); rotation offsets use `AdditionalRotationOffset` (`RootMotionModifier.h:407`) |
| `IKRig` | production, enabled by default | `UIKRigDefinition` (`Rig/IKRigDefinition.h:206`), `UIKRetargeter` (`Retargeter/IKRetargeter.h:70`) — runtime IK solving and animation retargeting |
| `ControlRig` | production, enabled by default | `UControlRig` (`ControlRig.h:63`), `FAnimNode_ControlRig` (`AnimNode_ControlRig.h:21`) — procedural rigs evaluated inside the AnimGraph |
| `BlendStack` | production | `FAnimNode_BlendStack` and `FAnimNode_BlendStack_Standalone` (`BlendStack/AnimNode_BlendStack.h:272,150`) — the blend stack motion matching is built on |
| `OptimusCore` (Deformer Graph) | Beta in 5.8 | `UOptimusDeformer` (`OptimusDeformer.h:132`) — GPU mesh deformation graphs |
| `UAF` | Experimental in 5.8 | `Plugins/Experimental/UAF/UAF`, module `UAF`: `UUAFRigVMAsset` (`AnimNextRigVMAsset.h:61`), `UUAFComponent` (`Component/AnimNextComponent.h:77`) — the successor animation framework |

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `FSmartName`, `FSmartNameMapping`, `FSmartNameContainer` | plain `FName` curve names | `UE_DEPRECATED(5.8)` in `Animation/SmartName.h:20,80,121` |
| Skeleton smart-name curve tables | `CurveMetaData` accessors on `USkeleton` | `UE_DEPRECATED(5.7)` in `Animation/Skeleton.h:505` |
| `AnimCurveUID` | `FName` curve names | `UE_DEPRECATED(5.7)` in `Animation/Skeleton.h:384` |
| `UAnimInstance::bNeedsUpdate` | `NeedsUpdate()` | `UE_DEPRECATED(5.7)` in `Animation/AnimInstance.h:389` |
| `USkeletalMeshComponent::SetAnimClass` | `SetAnimInstanceClass` | `UE_DEPRECATED(5.5)` in `Components/SkeletalMeshComponent.h:1084` |
| `USkeletalMeshComponent::AnimCurves` member | `GetAnimCurves()` / `GetCurveValue()` | `UE_DEPRECATED(5.6)` in `Components/SkeletalMeshComponent.h:470` |
| `UAnimSequence::RetargetSourceAsset` member | `GetRetargetSourceAsset` / `SetRetargetSourceAsset` | `UE_DEPRECATED(5.5)` in `Animation/AnimSequence.h:305` |
| `FTrajectorySample` | `FTransformTrajectorySample` | `UE_DEPRECATED(5.6)` in `Public/Animation/MotionTrajectoryTypes.h:10` |
| `FPoseSearchQueryTrajectorySample` | `FTransformTrajectorySample` | `UE_DEPRECATED(5.6)` in `PoseSearch/PoseSearchTrajectoryTypes.h:16` |
| `FPoseSearchDatabaseSequence`, `FPoseSearchDatabaseBlendSpace` | `FPoseSearchDatabaseAnimationAsset` | `UE_DEPRECATED(5.7)` in `PoseSearch/PoseSearchDatabase.h:228` |
| `EMotionWarpRotationType::OppositeDefault` / `OppositeFacing` | `AdditionalRotationOffset` | `UE_DEPRECATED(5.8)` in `MotionWarping/RootMotionModifier.h:309,312` |
| `FAnimInstanceProxy::GetSlotInertializationRequest` | `GetSlotInertializationRequestData` | `UE_DEPRECATED(5.5)` in `Public/Animation/AnimInstanceProxy.h:444` |
| `SetSubInstanceClassByTag`, `GetSubInstanceByTag` | `LinkAnimGraphByTag`, `GetLinkedAnimGraphInstanceByTag` | `UE_DEPRECATED(4.24)` in `Animation/AnimInstance.h:860,845` |
| `SetLayerOverlay`, `ClearLayerOverlay` | `LinkAnimClassLayers`, `UnlinkAnimClassLayers` | `UE_DEPRECATED(4.24)` in `Animation/AnimInstance.h:868,880` |
| `GetLayerSubInstanceByClass` | `GetLinkedAnimLayerInstanceByClass` | `UE_DEPRECATED(4.24)` in `Animation/AnimInstance.h:906` |

## Common Mistakes

**Touching the owning actor in `NativeThreadSafeUpdateAnimation`:** that function runs on a worker thread, so `TryGetPawnOwner()`, component queries and traces are unsafe there. Cache what you need in `NativeUpdateAnimation` or in `FAnimInstanceProxy::PreUpdate`, and read only those members on the worker thread.

**Binding montage delegates before `Montage_Play`:** `Montage_SetEndDelegate` and `Montage_SetBlendingOutDelegate` resolve the active montage instance, which does not exist yet. Call `Montage_Play` first, check the return value is greater than zero, then bind.

**Overriding `Received_Notify` in C++:** it is a `BlueprintImplementableEvent`. Override `Notify(USkeletalMeshComponent*, UAnimSequenceBase*, const FAnimNotifyEventReference&)` instead.

**Jumping sections from a queued notify:** queued notifies fire after the evaluation phase, so `Montage_JumpToSection` from one lands a frame late. Set `bIsNativeBranchingPoint = true` and override `BranchingPointNotify` for section control.

**Looking curves up by smart name or UID:** `FSmartName`, `FSmartNameMapping` and `AnimCurveUID` are deprecated. Pass `FName` to `GetCurveValue` and keep per-curve flags in `CurveMetaData`.

**Declaring a proxy override public:** `Initialize`, `PreUpdate`, `Update`, `Evaluate` and `PostUpdate` are protected on `FAnimInstanceProxy`, and so are `CreateAnimInstanceProxy` / `DestroyAnimInstanceProxy` on `UAnimInstance`. Keep the access level or the override will not compile.

**Skipping the base call:** every `Native*` override calls its `Super::` form, and every proxy override calls `FAnimInstanceProxy::<Name>`; the base implementations drive montage ticking, notify queues and proxy bookkeeping.

## Related Skills

- `ue-character-movement` — `UCharacterMovementComponent`, `RootMotionSource`, networked root motion prediction and correction.
- `ue-gameplay-abilities` — `UAbilityTask_PlayMontageAndWait`, GAS montage replication, ability-driven animation.
- `ue-actor-component-architecture` — `USkeletalMeshComponent` setup, attachment, component tick ordering.
- `ue-sequencer-cinematics` — Level Sequence animation tracks and cinematic playback on skeletal meshes.
- `ue-mass-entity` — crowd-scale animation through Mass representation instead of per-actor AnimInstances.
- `ue-cpp-foundations` — delegate binding, `UPROPERTY`/`UFUNCTION` specifiers, `TObjectPtr`.
- `ue-niagara-effects` — Niagara systems spawned from notifies and skeletal mesh data interfaces.
- `ue-audio-system` — UAudioComponent, MetaSounds, submixes, attenuation and concurrency
- `ue-mover` — the Mover plugin: movement modes, layered moves and rollback networking
