# Extended guidance: ue-state-trees

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Component and AI Setup

`UStateTreeComponent : UBrainComponent, IGameplayTaskOwnerInterface, IStateTreeSchemaProvider` runs one tree on an actor. `UStateTreeAIComponent` derives from it and returns `UStateTreeAIComponentSchema`, which guarantees an `AAIController` context value — use it on AI controllers.

```cpp
// MyAIController.h — inside the AMyAIController class body
UPROPERTY(VisibleAnywhere, Category = "AI")
TObjectPtr<UStateTreeAIComponent> StateTreeComp;

// MyAIController.cpp
AMyAIController::AMyAIController()
{
    StateTreeComp = CreateDefaultSubobject<UStateTreeAIComponent>(TEXT("StateTree"));
    StateTreeComp->SetStartLogicAutomatically(true);
}
```

`bStartLogicAutomatically` is `protected`; write it through `SetStartLogicAutomatically(const bool)`. Public surface: `SetStateTree`, `SetStateTreeReference`, `AddLinkedStateTreeOverrides(FGameplayTag, FStateTreeReference)`, `RemoveLinkedStateTreeOverrides(FGameplayTag)`, `SendStateTreeEvent`, `GetStateTreeRunStatus`, and the `BlueprintAssignable` `OnStateTreeRunStatusChanged`. `StartLogic`, `StopLogic`, `PauseLogic` and `ResumeLogic` come from `UBrainComponent`.

Subclass and override the protected `SetContextRequirements(FStateTreeExecutionContext& Context, bool bLogErrors)` / `CollectExternalData(const FStateTreeExecutionContext& Context, const UStateTree* StateTree, TArrayView<const FStateTreeExternalDataDesc> Descs, TArrayView<FStateTreeDataView> OutDataViews) const` to publish extra context or external data.

### FStateTreeReference

```cpp
FStateTreeReference TreeRef;
TreeRef.SetStateTree(MyStateTreeAsset);          // also calls SyncParameters()
TreeRef.GetMutableParameters().SetValueFloat(TEXT("AggroRange"), 1500.f);
StateTreeComp->SetStateTreeReference(TreeRef);
```

`GetParameters()` returns `const FInstancedPropertyBag&` — mutating needs `GetMutableParameters()`.

## Scheduled Tick

A tree whose active tasks all opt out of ticking can sleep instead of running every frame. `FStateTreeScheduledTick::MakeSleep()`, `MakeNextFrame()`, `MakeEveryFrames()` and `MakeCustomTickRate(DeltaTime)` describe the desired cadence; `FStateTreeMinimalExecutionContext::AddScheduledTickRequest` / `UpdateScheduledTickRequest` / `RemoveScheduledTickRequest` manage a request, and `ScheduleNextTick()` wakes the tree. `UStateTreeComponent` implements this through `FStateTreeComponentExecutionExtension`, gated by `UStateTreeComponentSchema::IsScheduledTickAllowed()` and the `StateTree.Component.DefaultScheduledTickAllowed` console variable. A task that must not be counted sets `bConsideredForScheduling = false`.

For per-instance descriptions and custom tick scheduling on your own runner, implement `FStateTreeExecutionExtension` (`GetInstanceDescription`, `ScheduleNextTick`, `OnLinkedStateTreeOverridesSet`, `OnBeginApplyTransition`) and pass it in `FStartParameters::ExecutionExtension`.

## Mass Entity Integration

Mass behaviours use `UMassStateTreeSchema` and the `FMassStateTreeTaskBase`, `FMassStateTreeConditionBase` and `FMassStateTreeEvaluatorBase` node types, which add `GetDependencies(UE::MassBehavior::FStateTreeDependencyBuilder&) const` so the dynamically created `UMassStateTreeProcessor` (a `UMassSignalProcessorBase`) can build the right fragment query. Full setup, fragment table, signal names and processor flow are in [state-tree-mass-integration.md](../references/state-tree-mass-integration.md). For Mass architecture itself, see `ue-mass-entity`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `Start(const FInstancedPropertyBag*, int32 RandomSeed)` | `Start(FStartParameters)` | `UE_DEPRECATED(5.8)` in `StateTreeExecutionContext.h:492` |
| `AppendDebugInfoString(FString&, const FStateTreeExecutionContext&)` | `GetDebugInfo(const FStateTreeReadOnlyExecutionContext&)` | `UE_DEPRECATED(5.8)` in `StateTreeEvaluatorBase.h:44` |
| `EGenericAICheck` operator on the compare conditions | `UE::StateTree::EComparisonOperator` | `UE_DEPRECATED(5.8)` in `Conditions/StateTreeCommonConditions.h:47` |
| `STATETREE_POD_INSTANCEDATA(Type)` | `UE_STATETREE_ZEROED_TRIVIALLY_COPIED_NO_DESTRUCTOR_INSTANCEDATA(Type)` (or the `_CONSTRUCTED_` variant) | `UE_DEPRECATED_MACRO(5.8)` in `StateTreeTypes.h:1388` |
| `FStateTreePropertyRefExternalHandle` | `FStateTreePropertyRef` read through the execution context | `UE_DEPRECATED(5.8)` in `StateTreePropertyRef.h:295` |
| `AddDelegateListener(Listener, Delegate)` | `BindDelegate(Listener, Delegate)` | `UE_DEPRECATED(5.6)` in `StateTreeExecutionContext.h:530` |
| `RemoveDelegateListener(Listener)` | `UnbindDelegate(Listener)` | `UE_DEPRECATED(5.6)` in `StateTreeExecutionContext.h:541` |
| `FinishTask(const UE::StateTree::FFinishedTask&, EStateTreeFinishTaskType)` | `FinishTask(const FStateTreeTaskBase&, EStateTreeFinishTaskType)` | `UE_DEPRECATED(5.6)` in `StateTreeExecutionContext.h:790` |
| `FStateTreeWeakTaskRef` / `FStateTreeStrongTaskRef` | `FStateTreeWeakExecutionContext` | `UE_DEPRECATED(5.6)` in `StateTreeNodeRef.h:15,51` |
| `OnBindingChanged(…, const FStateTreePropertyPath&, …)` | the `FPropertyBindingPath` overload | `UE_DEPRECATED(5.6)` in `StateTreeNodeBase.h:186` |
| `TrySelectChildrenAtUniformRandom` | `TrySelectChildrenAtRandom` | `UE_DEPRECATED(all)` in `StateTreeTypes.h:196` |
| `TrySelectChildrenBasedOnRelativeUtility` | `TrySelectChildrenAtRandomWeightedByUtility` | `UE_DEPRECATED(all)` in `StateTreeTypes.h:197` |
| `Compile(FStateTreeDataView, TArray<FText>&)` | `Compile(UE::StateTree::ICompileNodeContext&)` | `UE_DEPRECATED(5.6)` `final` stub in `StateTreeNodeBase.h:141` |
| `StateTreeComp->bStartLogicAutomatically = true;` | `StateTreeComp->SetStartLogicAutomatically(true);` | `protected` in `Components/StateTreeComponent.h:187` |
| `TreeRef.GetParameters().SetValueFloat(…)` | `TreeRef.GetMutableParameters().SetValueFloat(…)` | const accessor in `StateTreeReference.h:61` |
| `FStateTreeActorContext` | `TStateTreeExternalDataHandle<AActor>` or a `Category = "Context"` instance-data property | no such type in the engine |

## Common Mistakes

**Omitting `GetInstanceDataType()`:** the single most common State Tree bug. `using FInstanceDataType = …;` documents the type; only the override registers storage.
```cpp
using FInstanceDataType = FMyTaskInstanceData;
virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
```

**Storing the execution context:** it is a per-tick view over `FStateTreeInstanceData`. Keep the instance data as a `UPROPERTY(Transient)` on the owner and rebuild the context each tick, or capture `FStateTreeWeakExecutionContext` if you need it later.

**Mutating the node struct:** every node virtual is `const`, so `Timer += DeltaTime;` on a member will not compile. Write to `Context.GetInstanceData(*this)`.

**Deriving from `FStateTreeTaskBase` directly:** stock schemas only allow `FStateTreeTaskCommonBase` and siblings, so the node never appears in the editor picker. Derive from the `*CommonBase` struct (or the Mass/AI base) that your schema accepts.

**Not guarding schema `Allow*` overrides with `#if WITH_EDITOR`:** the base declares them editor-only (`StateTreeSchema.h:96`), so an unguarded `override` compiles in the editor and fails in Game/Shipping targets.

**Side effects in `TestCondition`:** selection may test the same condition several times in a frame. Keep it pure; cache in the condition's `EnterState` instead.

**Leaving delegates bound:** `BindDelegate` in `EnterState` requires `UnbindDelegate` in `ExitState`, otherwise the listener fires against a state that is no longer active.

**Exceeding `MaxStates`:** the active state path is capped at 8. Deeper hierarchies fail selection rather than warning loudly.

**Assuming `Tick` runs:** with `bShouldCallTick = false`, or when a scheduled tick puts the tree to sleep, tasks do not tick and bound properties are not copied. Drive those tasks from events or delegates.

## Related Skills

- `ue-ai-navigation` — behaviour trees, perception, EQS, navigation and Smart Objects
- `ue-mass-entity` — Mass processors, fragments, traits, entity queries
- `ue-gameplay-abilities` — abilities and effects that drive or react to state changes
- `ue-gameplay-framework` — controllers, pawns and game-mode lifecycle around the tree
- `ue-actor-component-architecture` — component ownership, ticking and replication setup
- `ue-cpp-foundations` — `USTRUCT` rules, delegates, subsystem access
- `ue-gameplay-tags-messaging` — declaring gameplay tags used by State Tree events and transitions
- `ue-gameplay-cameras` — spring arms, view targets, camera modifiers, shakes and the Gameplay Camera System
