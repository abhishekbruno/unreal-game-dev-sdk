# Extended guidance: ue-gameplay-framework

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Damage without GAS

Engine damage is one virtual plus four `UGameplayStatics` entry points. Use it when you do not have GAS; attributes, execution calculations and cues belong to `ue-gameplay-abilities`.

```cpp
// Dealing damage - server authority only. Needs Kismet/GameplayStatics.h.
// Target, Hit, ShotDirection, InstigatorController and IgnoreActors are locals of the caller.
UGameplayStatics::ApplyDamage(Target, 25.f, InstigatorController, this, UMyDamageType::StaticClass());
UGameplayStatics::ApplyPointDamage(Target, 40.f, ShotDirection, Hit,
    InstigatorController, this, UMyDamageType::StaticClass());
UGameplayStatics::ApplyRadialDamage(this, 100.f, Hit.ImpactPoint, 500.f,
    UMyDamageType::StaticClass(), IgnoreActors, this, InstigatorController, false, ECC_Visibility);
UGameplayStatics::ApplyRadialDamageWithFalloff(this, 100.f, 10.f, Hit.ImpactPoint, 200.f, 600.f, 1.f,
    UMyDamageType::StaticClass(), IgnoreActors, this, InstigatorController, ECC_Visibility);
```

```cpp
// Receiving damage. AMyCharacter declares UPROPERTY(Replicated) float Health = 100.f; and FName LastHitBone;
// Declaration:
// virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, class AController* EventInstigator, AActor* DamageCauser) override;
#include "Engine/DamageEvents.h"

float AMyCharacter::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
    const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);

    if (!HasAuthority() || Applied <= 0.f)
    {
        return 0.f;
    }

    if (DamageEvent.IsOfType(FPointDamageEvent::ClassID))
    {
        const FPointDamageEvent& Point = static_cast<const FPointDamageEvent&>(DamageEvent);
        LastHitBone = Point.HitInfo.BoneName;
    }

    Health = FMath::Max(0.f, Health - Applied);
    return Applied;
}
```

`FDamageEvent` carries `TSubclassOf<UDamageType> DamageTypeClass` and dispatches through `virtual bool IsOfType(int32 InID) const`. `FPointDamageEvent` adds `float Damage`, `FVector_NetQuantizeNormal ShotDirection` and `FHitResult HitInfo`; `FRadialDamageEvent` adds `FRadialDamageParams Params`, `FVector Origin` and `TArray<FHitResult> ComponentHits`. `UDamageType` is a `UObject` used as a class, never instanced per hit — subclass it to carry `float DamageImpulse`, `float DestructibleImpulse`, `float DamageFalloff`, `uint32 bCausedByWorld:1`, `uint32 bScaleMomentumByMass:1`.

Dynamic multicast alternatives to overriding `TakeDamage`, all on `AActor`:

| Delegate | Handler signature |
|---|---|
| `OnTakeAnyDamage` | `(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser)` |
| `OnTakePointDamage` | `(AActor* DamagedActor, float Damage, AController* InstigatedBy, FVector HitLocation, UPrimitiveComponent* FHitComponent, FName BoneName, FVector ShotFromDirection, const UDamageType* DamageType, AActor* DamageCauser)` |
| `OnTakeRadialDamage` | `(AActor* DamagedActor, float Damage, const UDamageType* DamageType, FVector Origin, const FHitResult& HitInfo, AController* InstigatedBy, AActor* DamageCauser)` |

Bind with `OnTakeAnyDamage.AddDynamic(this, &AMyCharacter::HandleAnyDamage);` and mark the handler `UFUNCTION()`. Gate damage with `void SetCanBeDamaged(bool bInCanBeDamaged)` / `bool CanBeDamaged() const`. Falling below `AWorldSettings::KillZ` calls `virtual void FellOutOfWorld(const class UDamageType& dmgType)` with `AWorldSettings::KillZDamageType`.

## GameInstance

One per process; survives every level load, including seamless travel. Override `virtual void Init()` (once at startup; `Super::Init()` initializes the game instance subsystems last, so use them only after that call), the protected `virtual void OnStart()` (once the instance is ready), and `virtual void Shutdown()` (on exit). `UGameInstance::GetWorld()` is `final` — do not override it. Game instance subsystems (`UGameInstanceSubsystem`) are the right home for cross-level services; the full subsystem table lives in `ue-cpp-foundations`.

| Need | Call |
|---|---|
| Game instance from an actor | `AActor::GetGameInstance<UMyGameInstance>()` or `UWorld::GetGameInstance<UMyGameInstance>()` |
| Game instance from any UObject with a world | `UGameplayStatics::GetGameInstance(const UObject* WorldContextObject)` |
| A game instance subsystem | `UGameInstance::GetSubsystem<UMyGameInstanceSubsystem>()` |
| First local player controller | `UWorld::GetFirstPlayerController()` or `UGameInstance::GetFirstLocalPlayerController(const UWorld* World = nullptr)` |
| A specific player controller | `UGameplayStatics::GetPlayerController(const UObject* WorldContextObject, int32 PlayerIndex)` |
| Game mode (server only) | `UWorld::GetAuthGameMode<AMyGameMode>()` or `UGameplayStatics::GetGameMode(const UObject* WorldContextObject)` |
| Game state | `UWorld::GetGameState<AMyGameState>()` or `UGameplayStatics::GetGameState(const UObject* WorldContextObject)` |

## Sessions

Two stacks ship in 5.8. Legacy `OnlineSubsystem` (modules `"OnlineSubsystem"`, `"OnlineSubsystemUtils"`; backends Null, Steam, EOS) is what most existing projects use. Online Services v2 (`Plugins/Online/OnlineServices`, module `"OnlineServicesInterface"`) is the modern path for new code, with `OnlineServicesOSSAdapter` bridging the two. Session code belongs on `UGameInstance` or a game instance subsystem, because it must outlive the level.

```cpp
// Legacy OnlineSubsystem - host. Needs OnlineSubsystem.h, OnlineSessionSettings.h and
// Interfaces/OnlineSessionInterface.h; CreateSessionHandle is an FDelegateHandle member.
IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
IOnlineSessionPtr Sessions = OSS ? OSS->GetSessionInterface() : nullptr;
if (Sessions.IsValid())
{
    FOnlineSessionSettings Settings;
    Settings.NumPublicConnections = 4;
    Settings.bShouldAdvertise = true;
    Settings.bIsLANMatch = false;
    Settings.bUsesPresence = true;

    CreateSessionHandle = Sessions->AddOnCreateSessionCompleteDelegate_Handle(
        FOnCreateSessionCompleteDelegate::CreateUObject(this, &UMyGameInstance::HandleCreateSessionComplete));
    Sessions->CreateSession(0, NAME_GameSession, Settings);
}
```

Search with `FOnlineSessionSearch` and `Sessions->FindSessions(0, SessionSearch.ToSharedRef())`; join with `Sessions->JoinSession(0, NAME_GameSession, SessionSearch->SearchResults[Index])`; then resolve the address with `Sessions->GetResolvedConnectString(NAME_GameSession, ConnectInfo)` and call `PlayerController->ClientTravel(ConnectInfo, TRAVEL_Absolute)`. Handlers are `void HandleCreateSessionComplete(FName SessionName, bool bWasSuccessful)`, `void HandleFindSessionsComplete(bool bWasSuccessful)` and `void HandleJoinSessionComplete(FName SessionName, EOnJoinSessionCompleteResult::Type Result)`. Release every stored `FDelegateHandle` with the matching `Clear...Delegate_Handle`. Full search/join code: [references/framework-class-map.md](../references/framework-class-map.md).

```cpp
// Online Services (v2). Needs Online/OnlineServices.h and Online/Sessions.h.
using namespace UE::Online;
TSharedPtr<IOnlineServices> Services = GetServices(EOnlineServices::Default);
ISessionsPtr SessionsV2 = Services.IsValid() ? Services->GetSessionsInterface() : nullptr;
```

v2 calls return `TOnlineAsyncOpHandle` / `TOnlineResult` instead of delegate handles; the sibling interfaces alongside `ISessions` are `IAuth`, `ILobbies`, `IAchievements`, `IPresence` and `ILeaderboards`.

## Travel

| Pattern | Call | Clients | GameMode / GameState |
|---|---|---|---|
| Server travel, non-seamless | `UWorld::ServerTravel(const FString& InURL, bool bAbsolute = false, bool bShouldSkipGameNotify = false)` | Disconnect and reconnect | Recreated |
| Server travel, seamless | Same call with `AGameModeBase::bUseSeamlessTravel = true` | Stay connected | Recreated |
| Move one client to another server | `APlayerController::ClientTravel(const FString& URL, ETravelType TravelType, bool bSeamless = false, FGuid MapPackageGuid = FGuid())` | That client only | n/a |
| Load a map locally | `UGameplayStatics::OpenLevel(const UObject* WorldContextObject, FName LevelName, bool bAbsolute = true, FString Options = FString(TEXT("")))` | n/a | Recreated |

From the GameMode, a listen-server map change is `GetWorld()->ServerTravel(TEXT("/Game/Maps/NewMap?listen"))`.

Seamless travel runs in two legs (current map → transition map → destination), and `virtual void GetSeamlessTravelActorList(bool bToTransition, TArray<AActor*>& ActorList)` is called for both. `UGameInstance`, `APlayerController` and `APlayerState` are carried across; `AGameModeBase`, `AGameStateBase`, pawns and level actors are not. `AGameModeBase::ProcessServerTravel(const FString& URL, bool bAbsolute = false)` is the override point for custom URL handling. Level streaming, World Partition and Data Layers belong to `ue-world-level-streaming`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `DispatchPostLogin(NewPlayer)` | override `OnPostLogin(AController* NewPlayer)`; it runs at the end of `PostLogin` | `UE_DEPRECATED(5.6)` in `GameFramework/GameModeBase.h:329` |
| `virtual void Possess(APawn*) override` / `virtual void UnPossess() override` | `OnPossess(APawn* aPawn)` / `OnUnPossess()` | `virtual final` in `GameFramework/Controller.h:284,288` |
| `Pawn->IsControlled()` | `IsPawnControlled()` or `IsPlayerControlled()` | `UE_DEPRECATED(4.24)` in `GameFramework/Pawn.h:254` |
| `Pawn->GetMovementBase()` | `GetMovementBaseObject()` or `GetMovementBaseInterfaceData()` | `UE_DEPRECATED(5.8)` in `GameFramework/Pawn.h:59`, `GameFramework/Character.h:797` |
| `Character->SetBase(UPrimitiveComponent*, BoneName, bNotifyActor)` | `SetBase(FMovementBaseInterfaceData*, const FName, bool)` | `UE_DEPRECATED(5.8)` in `GameFramework/Character.h:515` |
| `Pawn->RemoteViewPitch` | `GetRemoteViewPitch()` / `RemoteViewPitch16` | `UE_DEPRECATED(5.6)` in `GameFramework/Pawn.h:134` |
| `Actor->NetUpdateFrequency = 10.f` | `SetNetUpdateFrequency(10.f)` / `GetNetUpdateFrequency()` | `UE_DEPRECATED(5.5)` in `GameFramework/Actor.h:903` |
| `Actor->MinNetUpdateFrequency` / `Actor->NetCullDistanceSquared` direct access | `Set/GetMinNetUpdateFrequency()`, `Set/GetNetCullDistanceSquared()` | `UE_DEPRECATED(5.5)` in `GameFramework/Actor.h:898,908` |
| `PlayerController::InputKey(...)` old overload | overload taking `FInputKeyEventArgs` | `UE_DEPRECATED(5.6)` in `GameFramework/PlayerController.h:1785` |
| `PlayerController::InputTouch(...)` old overload | overload taking `FTouchId` | `UE_DEPRECATED(5.8)` in `GameFramework/PlayerController.h:1794` |
| `PlayerController::ProcessTouchHitResult(FInputDeviceId, uint32, ...)` | overload taking `FTouchId` | `UE_DEPRECATED(5.8)` in `GameFramework/PlayerController.h:2005` |
| `SetDeprecatedInputYawScale()` and the Pitch/Roll pair | Enhanced Input `UInputModifierScalar` | `UE_DEPRECATED(5.0)` in `GameFramework/PlayerController.h:511` |
| `UCheatManager::DebugCameraControllerRef` | `FDebugCameraManager` | `UE_DEPRECATED(5.8)` in `GameFramework/CheatManager.h:107` |

## Common Mistakes

**GameMode dereferenced on a client:** `GetAuthGameMode()` returns `nullptr` everywhere except the server, so `GetWorld()->GetAuthGameMode<AMyGameMode>()->EndMatch()` crashes there. Write `if (AMyGameMode* GM = GetWorld()->GetAuthGameMode<AMyGameMode>()) { GM->EndMatch(); }` instead.

**`ReplicatedUsing` with no OnRep declaration:** UHT fails the build. Every `ReplicatedUsing = OnRep_X` needs `UFUNCTION() void OnRep_X();` in the same class body.

**Replicated property with no `DOREPLIFETIME`:** it compiles, runs, and silently never replicates. Add `GetLifetimeReplicatedProps` with `Super::` first, then one `DOREPLIFETIME` per property.

**Overriding `Possess` / `UnPossess`:** both are `virtual final` on `AController`. Override `OnPossess(APawn* aPawn)` and `OnUnPossess()`.

**Overriding a `BlueprintNativeEvent` by its bare name:** `ChoosePlayerStart`, `FindPlayerStart`, `SpawnDefaultPawnFor`, `HandleStartingNewPlayer`, `ReadyToStartMatch`, `ReadyToEndMatch`, `PlayerCanRestart` and `MustSpectate` all need the `_Implementation` suffix, and the matching `Super::` call carries that suffix too when you chain.

**HUD, camera or audio work on a dedicated server:** those objects do not exist there. Guard presentation code with `if (GetNetMode() != NM_DedicatedServer)`.

**Wrong class for the data:** a score every client can see belongs on `APlayerState`, not `APlayerController`; a match timer clients read belongs on a replicated `AGameStateBase` property, not `AGameModeBase`; data that outlives a level belongs on `UGameInstance`, not `AGameStateBase`; pawn input binding belongs in `APawn::SetupPlayerInputComponent`, not the Character constructor.

**`GetPawn()` before the server acknowledges possession:** use `AcknowledgedPawn` when you need the pawn the server has confirmed.

**PIE with multiple players:** each player gets its own PlayerController but they share one GameMode instance. Set PIE "Number of Players" to 2 or more before trusting any multiplayer path.

## Related Skills

- `ue-gameplay-abilities` — GAS attributes, gameplay effects and ability-driven damage, the alternative to
- `ue-networking-replication` — `DOREPLIFETIME` conditions, `COND_*`, RPC rules, push model, Iris (Beta in 5.8)
- `ue-character-movement` — `UCharacterMovementComponent`, movement modes, `PhysCustom`, prediction, Mover
- `ue-gameplay-cameras` — `APlayerCameraManager`, view targets and blends, camera modifiers, Gameplay
- `ue-input-system` — Enhanced Input mapping contexts, input actions, modifiers and triggers
- `ue-actor-component-architecture` — actor lifecycle, components, attachment, tick groups
- `ue-cpp-foundations` — `UCLASS`/`UPROPERTY`/`UFUNCTION` specifiers, `TObjectPtr`, the subsystem table
- `ue-ui-umg-slate` — UMG widgets and retained UI, the usual alternative to canvas HUD drawing
- `ue-serialization-savegames` — `USaveGame`, slots, what to persist off `UGameInstance`
- `ue-world-level-streaming` — level streaming, World Partition, Data Layers, streaming sources
- `ue-ai-navigation` — AI controllers, behavior trees, perception, EQS and navmesh queries
- `ue-audio-system` — UAudioComponent, MetaSounds, submixes, attenuation and concurrency
- Also relevant: `ue-blueprint-cpp-interop`, `ue-game-features`, `ue-mover`, `ue-physics-collision`, `ue-state-trees`, `ue-testing-debugging`
