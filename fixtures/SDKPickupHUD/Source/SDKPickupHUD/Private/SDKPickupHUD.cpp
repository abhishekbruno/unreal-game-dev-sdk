#include "Blueprint/UserWidget.h"
#include "Components/ActorComponent.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "DrawDebugHelpers.h"
#include "PhysicsEngine/PhysicsHandleComponent.h"
#include "SDKTelekinesisCrate.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"
#include "UObject/StructOnScope.h"

DEFINE_LOG_CATEGORY_STATIC(LogSDKPickupHUD, Log, All);

class FSDKPickupHUDModule final : public IModuleInterface
{
    FTSTicker::FDelegateHandle TickHandle;
    TWeakObjectPtr<UWorld> ActiveWorld;
    TWeakObjectPtr<UUserWidget> Hud;
    int32 LastCollected = INDEX_NONE;
    TWeakObjectPtr<UActorComponent> HealthComponent;
    float LastHealth = -1.0f;
    double NextHazardDamage = 0.0;
    bool bInteractHeld = false;
    bool bWon = false;
    bool bRestartHeld = false;
    TOptional<FTransform> StartTransform;

    void RestartRun(APawn* Pawn, AActor* Door, const TArray<AActor*>& Cores)
    {
        auto Invoke = [](UObject* Object, const TCHAR* Name)
        {
            if (UFunction* Function = Object->FindFunction(Name))
            {
                FStructOnScope Parameters(Function);
                Object->ProcessEvent(Function, Parameters.GetStructMemory());
            }
        };
        const FBoolProperty* Locked = FindFProperty<FBoolProperty>(Door->GetClass(), TEXT("IsLocked"));
        const FBoolProperty* Open = FindFProperty<FBoolProperty>(Door->GetClass(), TEXT("IsOpen"));
        if (!Locked || !Open || !HealthComponent.IsValid())
        {
            return;
        }
        Pawn->SetActorTransform(StartTransform.GetValue(), false, nullptr, ETeleportType::ResetPhysics);
        if (UPawnMovementComponent* Movement = Pawn->GetMovementComponent())
        {
            Movement->StopMovementImmediately();
        }
        for (AActor* Core : Cores)
        {
            Invoke(Core, TEXT("ResetCollectible"));
        }
        Invoke(HealthComponent.Get(), TEXT("ResetHealth"));
        if (Open->GetPropertyValue_InContainer(Door))
        {
            Locked->SetPropertyValue_InContainer(Door, false);
            Invoke(Door, TEXT("TryToggleDoor"));
        }
        Locked->SetPropertyValue_InContainer(Door, true);
        bWon = false;
        if (UTextBlock* State = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("StateText"))))
        {
            State->SetText(FText::FromString(TEXT("STATE: PLAYING")));
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_RESTART locked=%d open=%d text=%s"),
                Locked->GetPropertyValue_InContainer(Door), Open->GetPropertyValue_InContainer(Door),
                *State->GetText().ToString());
        }
    }

    int32 ExitTestStage = INDEX_NONE;
    double ExitTestTime = 0.0;
    TWeakObjectPtr<AStaticMeshActor> Patrol;
    int32 PatrolTarget = 1;

    static constexpr float GrabRange = 760.0f;
    TWeakObjectPtr<ASDKTelekinesisCrate> Crate;
    TWeakObjectPtr<UPhysicsHandleComponent> Handle;
    bool bGrabHeld = false;
    bool bThrowHeld = false;
    int32 PhysicsTestStage = 0;
    double ReleasedAt = 0.0;

    void GrabOrRelease(UWorld* World, APawn* Pawn, FVector Origin, FVector Direction)
    {
        if (Handle->GetGrabbedComponent())
        {
            Handle->ReleaseComponent();
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS released"));
            return;
        }
        FHitResult Hit;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(SDKTelekinesis), false, Pawn);
        World->LineTraceSingleByChannel(Hit, Origin, Origin + Direction * GrabRange, ECC_Visibility, Query);
        UPrimitiveComponent* Body = Hit.GetComponent();
        if (Hit.GetActor() != Crate.Get() || !Body || !Body->IsSimulatingPhysics())
        {
            return;
        }
        Handle->GrabComponentAtLocationWithRotation(Body, NAME_None,
            Crate->GetActorLocation(), Crate->GetActorRotation());
        if (Handle->GetGrabbedComponent() == Body)
        {
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS grabbed"));
        }
    }

    void ThrowCrate(FVector Direction)
    {
        if (UPrimitiveComponent* Body = Handle->GetGrabbedComponent())
        {
            Handle->ReleaseComponent();
            Crate->bTrackThrow = true;
            Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
            Body->AddImpulse(Direction * 1600.0f, NAME_None, true);
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS thrown"));
        }
    }

    void RunPhysicsTest(UWorld* World, APawn* Pawn)
    {
        const FVector Forward(0.0, -1.0, 0.0);
        const FVector Position = Crate->GetActorLocation();
        if (PhysicsTestStage == 0)
        {
            PhysicsTestStage = -1;
            GrabOrRelease(World, Pawn, Position - Forward * (GrabRange + 100.0f), Forward);
            if (Handle->GetGrabbedComponent())
            {
                return;
            }
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS range_rejected"));
            GrabOrRelease(World, Pawn, Position - Forward * 200.0f, Forward);
            if (Handle->GetGrabbedComponent())
            {
                Handle->SetTargetLocation(FVector(Position.X, Position.Y, 180.0));
                PhysicsTestStage = 1;
            }
        }
        else if (PhysicsTestStage == 1 && Position.Z > 125.0)
        {
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS moved"));
            GrabOrRelease(World, Pawn, Position, Forward);
            if (!Handle->GetGrabbedComponent())
            {
                ReleasedAt = World->GetTimeSeconds();
                PhysicsTestStage = 2;
            }
        }
        else if (PhysicsTestStage == 2 && World->GetTimeSeconds() - ReleasedAt > 0.4)
        {
            PhysicsTestStage = -1;
            // Stage the independent throw from below the wall's top.
            const FVector ThrowStart(-700.0, -900.0, 80.0);
            Crate->SetActorLocation(ThrowStart, false, nullptr, ETeleportType::ResetPhysics);
            Crate->GetStaticMeshComponent()->SetPhysicsLinearVelocity(FVector::ZeroVector);
            GrabOrRelease(World, Pawn, ThrowStart - Forward * 200.0f, Forward);
            if (Handle->GetGrabbedComponent())
            {
                ThrowCrate((Forward + FVector(0.0, 0.0, 0.25)).GetSafeNormal());
                PhysicsTestStage = 3;
            }
        }
        else if (PhysicsTestStage == 3 && Crate->bHitWestWall)
        {
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_TELEKINESIS wall_hit"));
            PhysicsTestStage = 4;
        }
    }

    void UpdateTelekinesis(UWorld* World, APlayerController* Controller, APawn* Pawn)
    {
        if (!Pawn)
        {
            return;
        }
        if (!Crate.IsValid())
        {
            UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
            if (!Mesh)
            {
                return;
            }
            FActorSpawnParameters Params;
            Params.Name = TEXT("SDK_TelekinesisCrate");
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Crate = World->SpawnActor<ASDKTelekinesisCrate>(
                FVector(-700.0, -650.0, 64.0), FRotator::ZeroRotator, Params);
            if (!Crate.IsValid())
            {
                return;
            }
            Crate->SetMobility(EComponentMobility::Movable);
            Crate->SetActorScale3D(FVector(0.6));
            UStaticMeshComponent* Body = Crate->GetStaticMeshComponent();
            Body->SetStaticMesh(Mesh);
            Body->SetCollisionProfileName(TEXT("PhysicsActor"));
            Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
            Body->SetNotifyRigidBodyCollision(true);
            Body->SetUseCCD(true);
            Body->SetSimulatePhysics(true);
        }
        if (!Handle.IsValid() || Handle->GetOwner() != Pawn)
        {
            UPhysicsHandleComponent* Component = NewObject<UPhysicsHandleComponent>(Pawn);
            Pawn->AddInstanceComponent(Component);
            Component->RegisterComponent();
            Handle = Component;
        }
        if (FParse::Param(FCommandLine::Get(), TEXT("SDKFixturePhysicsTest")))
        {
            RunPhysicsTest(World, Pawn);
            return;
        }
        FVector Origin;
        FRotator Aim;
        Controller->GetPlayerViewPoint(Origin, Aim);
        const FVector Forward = Aim.Vector();
        const bool bGrab = Controller->IsInputKeyDown(EKeys::Q);
        const bool bThrow = Controller->IsInputKeyDown(EKeys::F);
        if (LastHealth > 0.0f && !bWon)
        {
            if (bGrab && !bGrabHeld)
            {
                GrabOrRelease(World, Pawn, Origin, Forward);
            }
            if (bThrow && !bThrowHeld)
            {
                ThrowCrate(Forward);
            }
        }
        const FVector CrateLocation = Crate->GetActorLocation();
        if (Handle->GetGrabbedComponent())
        {
            if (LastHealth <= 0.0f || bWon || FVector::DistSquared(Origin, CrateLocation) > FMath::Square(GrabRange))
            {
                Handle->ReleaseComponent();
            }
            else
            {
                const FVector HoldPoint = Origin + Forward * 520.0f;
                Handle->SetTargetLocation(HoldPoint);
                DrawDebugLine(World, Origin + Forward * 50.0f, CrateLocation,
                    FColor::Cyan, false, 0.06f, 0, 1.5f);
            }
        }
        bGrabHeld = bGrab;
        bThrowHeld = bThrow;
    }

    void UpdatePatrol(UWorld* World, float DeltaTime)
    {
        static const FVector Waypoints[] = {
            FVector(-650.0, 450.0, 80.0), FVector(-250.0, 450.0, 80.0)
        };
        if (!Patrol.IsValid())
        {
            UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
            if (!Mesh)
            {
                return;
            }
            FActorSpawnParameters Parameters;
            Parameters.Name = TEXT("SDK_PatrolSentinel");
            Parameters.ObjectFlags |= RF_Transient;
            AStaticMeshActor* Actor = World->SpawnActor<AStaticMeshActor>(
                Waypoints[0], FRotator::ZeroRotator, Parameters);
            if (!Actor)
            {
                return;
            }
            Actor->SetMobility(EComponentMobility::Movable);
            UStaticMeshComponent* Body = Actor->GetStaticMeshComponent();
            Body->SetStaticMesh(Mesh);
            Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
            Actor->SetActorScale3D(FVector(0.9, 0.9, 1.6));
            Patrol = Actor;
            PatrolTarget = 1;
        }
        const FVector Target = Waypoints[PatrolTarget];
        const FVector Next = FMath::VInterpConstantTo(
            Patrol->GetActorLocation(), Target, DeltaTime, 180.0f);
        Patrol->SetActorLocation(Next, true);
        if (Patrol->GetActorLocation().Equals(Target, 1.0))
        {
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_PATROL waypoint=%d"), PatrolTarget);
            PatrolTarget = 1 - PatrolTarget;
        }
    }


    bool ExitTestInteract(UWorld* World, APawn* Pawn, AActor* Door,
                         const TArray<AActor*>& Cores, int32 Collected)
    {
        if (!FParse::Param(FCommandLine::Get(), TEXT("SDKFixtureDoorTest"))
            || !Pawn || !Door || Cores.Num() != 3)
        {
            return false;
        }
        const double Now = World->GetTimeSeconds();
        const FVector DoorApproach = Door->GetActorLocation() - FVector(175.0, 0.0, 0.0);
        if (ExitTestStage == INDEX_NONE)
        {
            Pawn->SetActorLocation(DoorApproach, false, nullptr, ETeleportType::ResetPhysics);
            ExitTestTime = Now + 0.2;
            ExitTestStage = 0;
        }
        else if (ExitTestStage == 0 && Now >= ExitTestTime)
        {
            ExitTestStage = 1;
            return true;
        }
        else if (ExitTestStage >= 1 && ExitTestStage <= 3 && Collected == ExitTestStage - 1)
        {
            if (Now >= ExitTestTime)
            {
                Pawn->SetActorLocation(Cores[ExitTestStage - 1]->GetActorLocation()
                    + FVector(0.0, 0.0, 240.0), false, nullptr, ETeleportType::ResetPhysics);
                ++ExitTestStage;
                ExitTestTime = Now + 1.0;
            }
        }
        else if (ExitTestStage == 4 && Collected == 3)
        {
            Pawn->SetActorLocation(DoorApproach, false, nullptr, ETeleportType::ResetPhysics);
            ExitTestTime = Now + 0.2;
            ExitTestStage = 5;
        }
        else if (ExitTestStage == 5 && Now >= ExitTestTime)
        {
            ExitTestStage = 6;
            return true;
        }
        return false;
    }

    void UpdateExit(APlayerController* Controller, AActor* Door, int32 Collected, bool bTestInteract)
    {
        const bool bPressed = Controller->IsInputKeyDown(EKeys::E);
        const bool bPressedThisTick = bPressed && !bInteractHeld;
        bInteractHeld = bPressed;
        APawn* Pawn = Controller->GetPawn();
        if (!Pawn || !Door || bWon || LastHealth <= 0.0f)
        {
            return;
        }
        const FBoolProperty* Locked = FindFProperty<FBoolProperty>(Door->GetClass(), TEXT("IsLocked"));
        const FBoolProperty* Open = FindFProperty<FBoolProperty>(Door->GetClass(), TEXT("IsOpen"));
        if (!Locked || !Open)
        {
            return;
        }
        Locked->SetPropertyValue_InContainer(Door, Collected < 3);
        if ((!bPressedThisTick && !bTestInteract)
            || FVector::DistSquared(Pawn->GetActorLocation(), Door->GetActorLocation()) > FMath::Square(220.0))
        {
            return;
        }
        if (UFunction* Toggle = Door->FindFunction(TEXT("TryToggleDoor")))
        {
            if (!Open->GetPropertyValue_InContainer(Door))
            {
                FStructOnScope Parameters(Toggle);
                Door->ProcessEvent(Toggle, Parameters.GetStructMemory());
            }
            const bool bOpen = Open->GetPropertyValue_InContainer(Door);
            if (bOpen && Collected == 3)
            {
                bWon = true;
                if (UTextBlock* Text = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("StateText"))))
                {
                    Text->SetText(FText::FromString(TEXT("STATE: WON")));
                    UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_EXIT_HUD %s"), *Text->GetText().ToString());
                }
            }
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_EXIT_RESULT cores=%d open=%d"), Collected, bOpen ? 1 : 0);
        }
    }


    void UpdateHealth(UWorld* World, APawn* Pawn, AActor* Hazard)
    {
        if (!Pawn || !Hud.IsValid())
        {
            return;
        }
        if (!HealthComponent.IsValid() || HealthComponent->GetOwner() != Pawn)
        {
            UClass* HealthClass = LoadClass<UActorComponent>(nullptr,
                TEXT("/Game/SDKVerticalSlice/Blueprints/AC_Health.AC_Health_C"));
            if (!HealthClass)
            {
                return;
            }
            UActorComponent* Component = Pawn->FindComponentByClass(HealthClass);
            if (!Component)
            {
                Component = NewObject<UActorComponent>(Pawn, HealthClass);
                Pawn->AddInstanceComponent(Component);
                Component->RegisterComponent();
            }
            HealthComponent = Component;
            LastHealth = -1.0f;
            NextHazardDamage = World->GetTimeSeconds() + 0.75;
        }
        UActorComponent* Health = HealthComponent.Get();
        const FNumericProperty* Current = FindFProperty<FNumericProperty>(Health->GetClass(), TEXT("CurrentHealth"));
        const FNumericProperty* Max = FindFProperty<FNumericProperty>(Health->GetClass(), TEXT("MaxHealth"));
        if (!Current || !Max || !Current->IsFloatingPoint() || !Max->IsFloatingPoint())
        {
            return;
        }
        auto Read = [Health](const FNumericProperty* Property)
        {
            return static_cast<float>(Property->GetFloatingPointPropertyValue(
                Property->ContainerPtrToValuePtr<void>(Health)));
        };
        const double Now = World->GetTimeSeconds();
        FVector Feet = Pawn->GetActorLocation();
        Feet.Z -= Pawn->GetSimpleCollisionHalfHeight();
        const bool bOnHazard = Hazard &&
            Hazard->GetComponentsBoundingBox().ExpandBy(FVector(0.0, 0.0, 30.0)).IsInsideOrOn(Feet);
        if (!bOnHazard)
        {
            NextHazardDamage = Now + 0.75;
        }
        else if (Now >= NextHazardDamage && Read(Current) > 0.0f)
        {
            NextHazardDamage = Now + 0.75;
            UFunction* ApplyDamage = Health->FindFunction(TEXT("ApplyDamage"));
            const FNumericProperty* Amount = ApplyDamage
                ? FindFProperty<FNumericProperty>(ApplyDamage, TEXT("Amount")) : nullptr;
            if (Amount && Amount->IsFloatingPoint())
            {
                FStructOnScope Parameters(ApplyDamage);
                Amount->SetFloatingPointPropertyValue(
                    Amount->ContainerPtrToValuePtr<void>(Parameters.GetStructMemory()), 35.0);
                Health->ProcessEvent(ApplyDamage, Parameters.GetStructMemory());
            }
        }
        const float Value = Read(Current);
        if (Value != LastHealth)
        {
            if (UTextBlock* Text = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("HealthText"))))
            {
                Text->SetText(FText::FromString(FString::Printf(TEXT("HP: %.0f / %.0f"), Value, Read(Max))));
                LastHealth = Value;
                if (Value == 0.0f)
                {
                    if (UTextBlock* State = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("StateText"))))
                    {
                        State->SetText(FText::FromString(TEXT("STATE: LOST")));
                    }
                }
                UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_HEALTH_HUD health=%.0f text=%s"),
                    Value, *Text->GetText().ToString());
            }
        }
    }


    bool Tick(float DeltaTime)
    {
        if (!GEngine)
        {
            return true;
        }

        UWorld* World = nullptr;
        for (const FWorldContext& Context : GEngine->GetWorldContexts())
        {
            UWorld* Candidate = Context.World();
            if (Context.WorldType == EWorldType::PIE && Candidate && Candidate->HasBegunPlay()
                && UWorld::RemovePIEPrefix(Candidate->GetPackage()->GetName())
                    == TEXT("/Game/SDKVerticalSlice/Maps/SentinelArena"))
            {
                World = Candidate;
                break;
            }
        }
        if (ActiveWorld.Get() != World)
        {
            ActiveWorld = World;
            Hud.Reset();
            Patrol.Reset();
            Crate.Reset();
            Handle.Reset();
            PhysicsTestStage = 0;
            bGrabHeld = false;
            bThrowHeld = false;
            HealthComponent.Reset();
            bInteractHeld = false;
            bWon = false;
            bRestartHeld = false;
            StartTransform.Reset();
            ExitTestStage = INDEX_NONE;
            LastCollected = INDEX_NONE;
        }
        if (!World)
        {
            return true;
        }

        APlayerController* Controller = World->GetFirstPlayerController();
        APlayerState* PlayerState = Controller ? Controller->GetPlayerState<APlayerState>() : nullptr;
        if (!PlayerState || !Controller->IsLocalController())
        {
            return true;
        }
        if (!Hud.IsValid())
        {
            UClass* HudClass = LoadClass<UUserWidget>(nullptr,
                TEXT("/Game/SDKVerticalSlice/UI/WBP_SentinelHUD.WBP_SentinelHUD_C"));
            if (!HudClass)
            {
                return true;
            }
            UUserWidget* Widget = CreateWidget<UUserWidget>(Controller, HudClass);
            if (!Widget || !Cast<UTextBlock>(Widget->GetWidgetFromName(TEXT("CoresText"))))
            {
                return true;
            }
            Widget->AddToViewport();
            Hud = Widget;
            LastCollected = INDEX_NONE;
        }

        int32 Total = 0;
        int32 Collected = 0;
        AActor* Hazard = nullptr;
        AActor* Door = nullptr;
        TArray<AActor*> Cores;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
#if WITH_EDITOR
            if (It->GetActorLabel() == TEXT("Sentinel_HazardZone"))
            {
                Hazard = *It;
            }
#endif
            if (It->GetClass()->GetFName() == FName(TEXT("BP_ExitDoor_C")))
            {
                Door = *It;
            }
            if (It->GetClass()->GetFName() != FName(TEXT("BP_EnergyCore_C")))
            {
                continue;
            }
            const FBoolProperty* Flag = FindFProperty<FBoolProperty>(It->GetClass(), TEXT("IsCollected"));
            if (Flag)
            {
                ++Total;
                Cores.Add(*It);
                Collected += Flag->GetPropertyValue_InContainer(*It) ? 1 : 0;
            }
        }
        APawn* Pawn = Controller->GetPawn();
        if (Pawn && !StartTransform.IsSet())
        {
            StartTransform = Pawn->GetActorTransform();
        }
        UpdatePatrol(World, DeltaTime);
        UpdateHealth(World, Pawn, Hazard);
        UpdateTelekinesis(World, Controller, Pawn);
        const bool bRestartPressed = Controller->IsInputKeyDown(EKeys::R);
        const bool bRestartEdge = bRestartPressed && !bRestartHeld;
        bRestartHeld = bRestartPressed;
        const bool bScriptedRestart = bWon && ExitTestStage == 6
            && FParse::Param(FCommandLine::Get(), TEXT("SDKFixtureRestartTest"));
        if (Pawn && Door && Total == 3 && (bRestartEdge || bScriptedRestart))
        {
            RestartRun(Pawn, Door, Cores);
            if (Handle.IsValid())
            {
                Handle->ReleaseComponent();
            }
            if (Crate.IsValid())
            {
                Crate->Destroy();
                Crate.Reset();
            }
            if (Patrol.IsValid())
            {
                Patrol->Destroy();
                Patrol.Reset();
            }
            return true;
        }
        if (Total == 3)
        {
            UpdateExit(Controller, Door, Collected,
                ExitTestInteract(World, Controller->GetPawn(), Door, Cores, Collected));
        }
        if (Total != 3 || Collected == LastCollected)
        {
            return true;
        }
        if (UTextBlock* Text = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("CoresText"))))
        {
            PlayerState->SetScore(static_cast<float>(Collected));
            Text->SetText(FText::FromString(FString::Printf(TEXT("Cores: %d / %d"), Collected, Total)));
            LastCollected = Collected;
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_SCORE_HUD cores=%d score=%.0f text=%s"),
                Collected, PlayerState->GetScore(), *Text->GetText().ToString());
        }
        return true;
    }

public:
    void StartupModule() override
    {
        TickHandle = FTSTicker::GetCoreTicker().AddTicker(
            FTickerDelegate::CreateRaw(this, &FSDKPickupHUDModule::Tick), 0.05f);
    }

    void ShutdownModule() override
    {
        FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
    }
};

IMPLEMENT_MODULE(FSDKPickupHUDModule, SDKPickupHUD)
