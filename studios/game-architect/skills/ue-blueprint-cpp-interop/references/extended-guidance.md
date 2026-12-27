# Extended guidance: ue-blueprint-cpp-interop

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Calling Blueprint from Native Code

| Need | Use |
|---|---|
| A hook the designer fills in | `UFUNCTION(BlueprintImplementableEvent)`, called by its plain name |
| A hook with a C++ default | `UFUNCTION(BlueprintNativeEvent)`, called by its plain name |
| Fire an event many graphs listen to | `UPROPERTY(BlueprintAssignable)` multicast, `Broadcast(...)` |
| Call a function that exists only in a Blueprint asset | `FindFunction` + `ProcessEvent` |
| Read defaults off a Blueprint class | `TSubclassOf<T>::GetDefaultObject()`, `UClass::GetDefaultObject<T>()` |

```cpp
// The params struct must match the function's parameter list exactly, in declaration order.
struct FMyOnScoredParams
{
    int32 Points;
    FString Reason;
};

void MyNotifyScored(UObject* Target, int32 Points)
{
    if (!Target) { return; }

    if (UFunction* Func = Target->FindFunction(FName(TEXT("OnScored"))))
    {
        checkf(Func->ParmsSize == sizeof(FMyOnScoredParams), TEXT("OnScored signature changed"));
        FMyOnScoredParams Params;
        Params.Points = Points;
        Params.Reason = TEXT("Kill");
        Target->ProcessEvent(Func, &Params);
    }
}
```

`FindFunction` returns null when the Blueprint was renamed or recompiled away, so always branch on it (`FindFunctionChecked` asserts instead). Prefer a `BlueprintImplementableEvent` declaration whenever C++ owns the contract — it is type-checked at compile time.

```cpp
// SpawnClassPath is a UPROPERTY(EditDefaultsOnly) TSoftClassPtr<AMyActor> set to BP_MyThing
void MyInspectSpawnClass(const TSoftClassPtr<AMyActor>& SpawnClassPath)
{
    if (UClass* LoadedClass = SpawnClassPath.LoadSynchronous())
    {
        const AMyActor* Defaults = LoadedClass->GetDefaultObject<AMyActor>();
        const bool bIsBlueprintClass = Cast<UBlueprintGeneratedClass>(LoadedClass) != nullptr;   // UClass hides IsA (Class.h:4853)
        UE_LOG(LogMyGame, Log, TEXT("Default health %.1f, Blueprint class %d"), Defaults->GetHealth(), bIsBlueprintClass ? 1 : 0);
    }
}
```

`LoadSynchronous` blocks the game thread; for streamed loads use the Asset Manager (`ue-data-assets-tables`). `UBlueprintGeneratedClass` (`Engine/BlueprintGeneratedClass.h`) is the runtime `UClass` a compiled Blueprint produces — test for it when native and Blueprint classes must be handled differently.

## Subsystems and Settings in Blueprint

- Every `UGameInstanceSubsystem`, `UWorldSubsystem`, `ULocalPlayerSubsystem` and `UEngineSubsystem` subclass automatically gets a `Get <Subsystem>` node (`UK2Node_GetSubsystem`); its `BlueprintCallable` members then appear on that object. No extra specifier is needed. Subsystem lifetimes and native accessors: `ue-cpp-foundations`.
- `UDeveloperSettings` (`Engine/DeveloperSettings.h`, module `DeveloperSettings`) auto-registers a Project Settings page. Declare it `UCLASS(Config=Game, DefaultConfig, meta=(DisplayName="My Game"))`, mark fields `UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category=…)`, and add a `UFUNCTION(BlueprintPure)` static accessor returning `GetDefault<UMyGameSettings>()` — Blueprint has no node for `GetDefault`. `GetContainerName()`, `GetCategoryName()` and `GetSectionName()` are overridable to move the page.
- `UFUNCTION(Exec)` declares a console command; the console routes to PlayerInput, PlayerController, Pawn, HUD, GameMode, CheatManager, GameState, PlayerCameraManager and GameInstance. `meta=(DevelopmentOnly)` compiles a `BlueprintCallable` out of Shipping, as `UKismetSystemLibrary::PrintString` does.

## Editor-Callable Functions

`CallInEditor` — see `AMyActor::SnapToGround` above — is a `UFUNCTION` specifier, not a `meta=` key, and the function takes no parameters. It runs against the editor world, so guard anything that assumes PIE. Details customizations, editor utility widgets and asset actions: `ue-editor-tools`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `meta=(HideAssetPicker)` | `meta=(HidePinAssetPicker)` | `UE_DEPRECATED(5.6)` in `UObject/ObjectMacros.h:1673` |
| `Delegate.ProcessMulticastDelegate<UObject>(Params)` | `Delegate.ProcessDelegate<UObject>(Params)` | `UE_DEPRECATED(5.8)` in `UObject/ScriptDelegates.h:1462` |
| `SomeClass->ClassDefaultObject` | `GetDefault<T>()`, `UClass::GetDefaultObject<T>()` | `UE_DEPRECATED(5.6)` in `UObject/Class.h:4045` |
| `GENERATED_UCLASS_BODY()`, `GENERATED_IINTERFACE_BODY()` | `GENERATED_BODY()` | Legacy aliases in `UObject/ObjectMacros.h:802-805` |
| `Cast<IMyInterface>(Obj)->Foo()` on a Blueprint implementer | `IMyInterface::Execute_Foo(Obj, …)` | Blueprint implementers have no `IMyInterface` pointer (`UObject/ScriptInterface.h:135`) |
| `Obj->Foo_Implementation()` to raise a `BlueprintNativeEvent` | `Obj->Foo()` | The plain name is the generated dispatch thunk (`UObject/ObjectMacros.h:997`) |
| A C++ body for a `BlueprintImplementableEvent` | Declare it and stop | UHT generates the body (`UObject/ObjectMacros.h:992`) |
| `UPROPERTY(BlueprintReadWrite)` on a private member | Add `meta=(AllowPrivateAccess="true")`, or make it protected | UHT error "BlueprintReadWrite should not be used on private members" |
| `UENUM(BlueprintType) enum class EMyState : uint32` | `enum class EMyState : uint8` | UHT error "Invalid BlueprintType enum base - currently only uint8 supported" |
| `TArray<TArray<T>>` or `TMap<K, TArray<V>>` in a `UPROPERTY` | Wrap the inner container in a `USTRUCT` | `TArray`/`TMap` clear `CanBeContainerValue`/`CanBeContainerKey` in UHT |
| `AddNewAction` without a `FindExistingAction` guard | Check `LatentInfo.UUID` first | `Engine/LatentActionManager.h:121,143` |
| `NewObject<UMyAsyncAction>()` returned without registering | `RegisterWithGameInstance(WorldContextObject)` | `Kismet/BlueprintAsyncActionBase.h:37` |

## Common Mistakes

**`BlueprintNativeEvent` without `_Implementation`, or a C++ body for a `BlueprintImplementableEvent`:** the first is an unresolved external, the second a duplicate symbol (UHT already emitted one). A native event needs `virtual void Foo_Implementation(...)` defined; an implementable event needs no definition at all.

**`BlueprintPure` with side effects:** the compiler prunes unused pure nodes and re-evaluates the rest at each consumer, so the side effect runs an unpredictable number of times. Use `BlueprintCallable`.

**A non-const reference parameter that was meant as an input:**
```cpp
static void Scale(FVector& Value, double Factor);                 // WRONG: Value becomes an output pin
static void Scale(UPARAM(ref) FVector& Value, double Factor);     // RIGHT: by-reference input
static void Scale(const FVector& Value, double Factor);           // RIGHT: plain input
```

**A library function that needs the world but declares no `WorldContext`:** `GetWorld()` returns null on a `UBlueprintFunctionLibrary` CDO. Take `const UObject* WorldContextObject`, tag it `meta=(WorldContext="WorldContextObject")` and resolve with `GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::LogAndReturnNull)`.

**`BlueprintReadWrite` on a private member:** a UHT error, not a warning. Add `meta=(AllowPrivateAccess="true")`.

**Nested containers in a `UPROPERTY`:** UHT rejects `TArray<TArray<T>>` and `TMap<K, TArray<V>>`. Wrap the inner container in a `USTRUCT(BlueprintType)`.

**A latent action added without the UUID guard:** re-entering the node stacks duplicate actions and the completion pin fires once per copy. Check `FindExistingAction<FMyWaitAction>(LatentInfo.CallbackTarget, LatentInfo.UUID)` first.

**An async action collected mid-flight:** an action that never calls `RegisterWithGameInstance` lives only for the frame it was created on, so a delegate firing later never reaches it. Register in the factory and call `SetReadyToDestroy()` exactly once when finished.

**`Cast<IMyInterface>(Obj)` on a Blueprint implementer:** returns null and the call is silently skipped. Test with `Obj->Implements<UMyInterface>()` and dispatch with `IMyInterface::Execute_Foo(Obj, …)`.

**A static async factory without `meta=(BlueprintInternalUseOnly="true")`:** Blueprint offers both the proxy node and a bare call to the factory, and the bare call returns an object nothing ever activates.

## Related Skills

- `ue-cpp-foundations` — `UCLASS`/`UPROPERTY`/`UFUNCTION` fundamentals, containers, delegates, subsystem lifetimes, GC
- `ue-actor-component-architecture` — Actor and component lifecycle, spawning, `BlueprintSpawnableComponent`
- `ue-gameplay-framework` — GameMode, PlayerController, damage, the classes Blueprint most often extends
- `ue-editor-tools` — details customization, editor utility widgets, asset actions, editor subsystems
- `ue-async-threading` — `AsyncTask`, `UE::Tasks`, timers and thread safety behind an async node
- `ue-data-assets-tables` — `UDataAsset`, DataTable rows, soft references and Asset Manager loading
- `ue-ui-umg-slate` — `UUserWidget` C++ bases, `BindWidget`, exposing widget data to Blueprint
