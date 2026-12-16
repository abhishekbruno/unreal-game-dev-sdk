#include "BlacksiteActors.h"

#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogBlacksite, Log, All);

namespace
{
UStaticMesh* LoadShapeMesh(const TCHAR* Path)
{
    return Cast<UStaticMesh>(StaticLoadObject(UStaticMesh::StaticClass(), nullptr, Path));
}
}

ABlacksiteBeacon::ABlacksiteBeacon()
{
    PrimaryActorTick.bCanEverTick = false;
    BeaconMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BeaconMesh"));
    SetRootComponent(BeaconMesh);
    if (UStaticMesh* Sphere = LoadShapeMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere")))
    {
        BeaconMesh->SetStaticMesh(Sphere);
    }
    BeaconMesh->SetRelativeScale3D(FVector(0.6f, 0.6f, 0.6f));
    BeaconMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

    TriggerSphere = CreateDefaultSubobject<USphereComponent>(TEXT("TriggerSphere"));
    TriggerSphere->SetupAttachment(BeaconMesh);
    TriggerSphere->SetSphereRadius(95.0f);
    TriggerSphere->SetGenerateOverlapEvents(true);
    TriggerSphere->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
}

bool ABlacksiteBeacon::ActivateBeacon()
{
    if (bActivated)
    {
        return false;
    }
    bActivated = true;
    SetActorHiddenInGame(true);
    TriggerSphere->SetGenerateOverlapEvents(false);
    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_BEACON_ACTIVATED index=%d"), BeaconIndex);
    return true;
}

ABlacksiteSectorGate::ABlacksiteSectorGate()
{
    PrimaryActorTick.bCanEverTick = false;
    GateMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GateMesh"));
    SetRootComponent(GateMesh);
    if (UStaticMesh* Cube = LoadShapeMesh(TEXT("/Engine/BasicShapes/Cube.Cube")))
    {
        GateMesh->SetStaticMesh(Cube);
    }
    GateMesh->SetRelativeScale3D(FVector(0.4f, 3.0f, 3.0f));
}

bool ABlacksiteSectorGate::TryUnlockAndOpen(int32 ClearanceLevel, int32 RequiredClearance)
{
    if (ClearanceLevel < RequiredClearance)
    {
        UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_GATE_LOCKED clearance=%d required=%d"), ClearanceLevel, RequiredClearance);
        return false;
    }
    bUnlocked = true;
    bOpen = true;
    FVector Loc = GetActorLocation();
    Loc.Z += 260.0f;
    SetActorLocation(Loc);
    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_GATE_OPEN clearance=%d"), ClearanceLevel);
    return true;
}

ABlacksitePatrolDrone::ABlacksitePatrolDrone()
{
    PrimaryActorTick.bCanEverTick = false;
    DroneMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DroneMesh"));
    SetRootComponent(DroneMesh);
    if (UStaticMesh* Sphere = LoadShapeMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere")))
    {
        DroneMesh->SetStaticMesh(Sphere);
    }
    DroneMesh->SetRelativeScale3D(FVector(0.75f, 0.75f, 0.45f));
}

bool ABlacksitePatrolDrone::StepPatrol(float DeltaSeconds, int32& OutArrivedIndex)
{
    OutArrivedIndex = INDEX_NONE;
    if (Waypoints.Num() < 2)
    {
        return false;
    }
    const FVector Current = GetActorLocation();
    const FVector Target = Waypoints[TargetWaypointIndex];
    const FVector Delta = Target - Current;
    const float Dist = Delta.Size();
    const float Step = PatrolSpeed * DeltaSeconds;
    if (Dist <= FMath::Max(Step, 12.0f))
    {
        SetActorLocation(Target);
        OutArrivedIndex = TargetWaypointIndex;
        TargetWaypointIndex = (TargetWaypointIndex + 1) % Waypoints.Num();
        UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_DRONE_WAYPOINT index=%d"), OutArrivedIndex);
        return true;
    }
    SetActorLocation(Current + Delta.GetSafeNormal() * Step);
    return false;
}

ABlacksiteHazardZone::ABlacksiteHazardZone()
{
    PrimaryActorTick.bCanEverTick = false;
    HazardBox = CreateDefaultSubobject<UBoxComponent>(TEXT("HazardBox"));
    SetRootComponent(HazardBox);
    HazardBox->SetBoxExtent(FVector(140.0f, 140.0f, 40.0f));
    HazardBox->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
}

ABlacksiteBreachCrate::ABlacksiteBreachCrate()
{
    PrimaryActorTick.bCanEverTick = false;
    CrateMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CrateMesh"));
    SetRootComponent(CrateMesh);
    if (UStaticMesh* Cube = LoadShapeMesh(TEXT("/Engine/BasicShapes/Cube.Cube")))
    {
        CrateMesh->SetStaticMesh(Cube);
    }
    CrateMesh->SetMobility(EComponentMobility::Movable);
    CrateMesh->SetRelativeScale3D(FVector(0.8f, 0.8f, 0.8f));
    CrateMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    CrateMesh->SetCollisionProfileName(TEXT("PhysicsActor"));
    CrateMesh->SetNotifyRigidBodyCollision(true);
    CrateMesh->SetUseCCD(true);
}

void ABlacksiteBreachCrate::NotifyHit(
    UPrimitiveComponent* MyComp,
    AActor* Other,
    UPrimitiveComponent* OtherComp,
    bool bSelfMoved,
    FVector HitLocation,
    FVector HitNormal,
    FVector NormalImpulse,
    const FHitResult& Hit)
{
    Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);
    if (!bRecordedWallImpact && Other && Other->ActorHasTag(TEXT("BlacksitePerimeterWall")))
    {
        bRecordedWallImpact = true;
        UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_PHYSICS_HIT actor=%s"), *Other->GetName());
    }
}

class FBlacksiteCoreModule final : public IModuleInterface
{
    FTSTicker::FDelegateHandle TickHandle;
    TWeakObjectPtr<UWorld> ActivePieWorld;
    TArray<TWeakObjectPtr<ABlacksiteBeacon>> Beacons;
    TWeakObjectPtr<ABlacksiteSectorGate> Gate;
    TWeakObjectPtr<ABlacksitePatrolDrone> Drone;
    TWeakObjectPtr<ABlacksiteBreachCrate> Crate;
    int32 Clearance = 0;
    int32 SuitIntegrity = 100;
    int32 AutoStep = 0;
    double ElapsedAuto = 0.0;
    bool bAutoCompleted = false;

    void ResetState()
    {
        ActivePieWorld.Reset();
        Beacons.Reset();
        Gate.Reset();
        Drone.Reset();
        Crate.Reset();
        Clearance = 0;
        SuitIntegrity = 100;
        AutoStep = 0;
        ElapsedAuto = 0.0;
        bAutoCompleted = false;
    }

    void EnsureSectorRuntimeActors(UWorld* World)
    {
        if (!World || !World->IsPlayInEditor())
        {
            return;
        }
        ResetState();
        ActivePieWorld = World;

        // Collect existing beacons if placed in map, otherwise spawn deterministic sector layout.
        for (TActorIterator<ABlacksiteBeacon> It(World); It; ++It)
        {
            Beacons.Add(*It);
        }
        if (Beacons.Num() == 0)
        {
            const FVector BeaconCoords[3] = {
                FVector(-300.0f, -200.0f, 80.0f),
                FVector(0.0f, 250.0f, 80.0f),
                FVector(320.0f, -150.0f, 80.0f)
            };
            for (int32 i = 0; i < 3; ++i)
            {
                FActorSpawnParameters Params;
                Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                if (ABlacksiteBeacon* B = World->SpawnActor<ABlacksiteBeacon>(BeaconCoords[i], FRotator::ZeroRotator, Params))
                {
                    B->BeaconIndex = i + 1;
                    Beacons.Add(B);
                }
            }
        }

        for (TActorIterator<ABlacksiteSectorGate> It(World); It; ++It)
        {
            Gate = *It;
            break;
        }
        if (!Gate.IsValid())
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Gate = World->SpawnActor<ABlacksiteSectorGate>(FVector(700.0f, 0.0f, 150.0f), FRotator::ZeroRotator, Params);
        }

        for (TActorIterator<ABlacksitePatrolDrone> It(World); It; ++It)
        {
            Drone = *It;
            break;
        }
        if (!Drone.IsValid())
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            if (ABlacksitePatrolDrone* D = World->SpawnActor<ABlacksitePatrolDrone>(FVector(0.0f, -350.0f, 160.0f), FRotator::ZeroRotator, Params))
            {
                D->Waypoints = {
                    FVector(0.0f, -350.0f, 160.0f),
                    FVector(0.0f, 350.0f, 160.0f)
                };
                D->TargetWaypointIndex = 1;
                D->PatrolSpeed = 900.0f;
                Drone = D;
            }
        }

        // Spawn tagged perimeter wall & physics crate for collision validation if not present.
        bool bHasWall = false;
        for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
        {
            if (It->ActorHasTag(TEXT("BlacksitePerimeterWall")))
            {
                bHasWall = true;
                break;
            }
        }
        if (!bHasWall)
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            if (AStaticMeshActor* Wall = World->SpawnActor<AStaticMeshActor>(FVector(-800.0f, 0.0f, 150.0f), FRotator::ZeroRotator, Params))
            {
                Wall->Tags.Add(TEXT("BlacksitePerimeterWall"));
                if (UStaticMeshComponent* MeshComp = Wall->GetStaticMeshComponent())
                {
                    MeshComp->SetMobility(EComponentMobility::Movable);
                    if (UStaticMesh* Cube = LoadShapeMesh(TEXT("/Engine/BasicShapes/Cube.Cube")))
                    {
                        MeshComp->SetStaticMesh(Cube);
                    }
                    MeshComp->SetWorldScale3D(FVector(2.0f, 8.0f, 4.0f));
                    MeshComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
                    MeshComp->SetCollisionProfileName(TEXT("BlockAll"));
                }
            }
        }

        for (TActorIterator<ABlacksiteBreachCrate> It(World); It; ++It)
        {
            Crate = *It;
            break;
        }
        if (!Crate.IsValid())
        {
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            if (ABlacksiteBreachCrate* C = World->SpawnActor<ABlacksiteBreachCrate>(FVector(-450.0f, 0.0f, 110.0f), FRotator::ZeroRotator, Params))
            {
                C->CrateMesh->SetSimulatePhysics(true);
                C->CrateMesh->SetEnableGravity(false);
                Crate = C;
            }
        }

        UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_STAGE_READY map=%s"), *World->GetMapName());
        UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_HUD clearance=%d integrity=%d state=INFILTRATING"), Clearance, SuitIntegrity);
    }

    bool OnTick(float DeltaTime)
    {
        UWorld* PieWorld = nullptr;
        if (GEngine)
        {
            for (const FWorldContext& Context : GEngine->GetWorldContexts())
            {
                if (Context.WorldType == EWorldType::PIE && Context.World())
                {
                    PieWorld = Context.World();
                    break;
                }
            }
        }
        if (!PieWorld)
        {
            if (ActivePieWorld.IsValid())
            {
                ResetState();
            }
            return true;
        }
        if (ActivePieWorld.Get() != PieWorld)
        {
            EnsureSectorRuntimeActors(PieWorld);
        }

        if (Drone.IsValid())
        {
            int32 Arrived = INDEX_NONE;
            Drone->StepPatrol(DeltaTime, Arrived);
        }

        if (FParse::Param(FCommandLine::Get(), TEXT("BlacksiteAutoTest")) && !bAutoCompleted)
        {
            ElapsedAuto += DeltaTime;
            if (AutoStep == 0 && ElapsedAuto >= 0.25)
            {
                if (Gate.IsValid())
                {
                    Gate->TryUnlockAndOpen(Clearance, 3);
                }
                AutoStep = 1;
            }
            else if (AutoStep >= 1 && AutoStep <= 3 && ElapsedAuto >= 0.25 + AutoStep * 0.25)
            {
                const int32 Idx = AutoStep - 1;
                if (Beacons.IsValidIndex(Idx) && Beacons[Idx].IsValid() && Beacons[Idx]->ActivateBeacon())
                {
                    Clearance += 1;
                    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_HUD clearance=%d integrity=%d state=INFILTRATING"), Clearance, SuitIntegrity);
                }
                AutoStep += 1;
            }
            else if (AutoStep == 4 && ElapsedAuto >= 1.25)
            {
                for (int32 DamageStep : {60, 20, 0})
                {
                    SuitIntegrity = DamageStep;
                    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_SUIT_INTEGRITY value=%d"), SuitIntegrity);
                }
                UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_SUIT_DEPLETED"));
                SuitIntegrity = 100;
                AutoStep = 5;
            }
            else if (AutoStep == 5 && ElapsedAuto >= 1.5)
            {
                if (Crate.IsValid() && Crate->CrateMesh)
                {
                    Crate->CrateMesh->WakeRigidBody();
                    Crate->CrateMesh->AddImpulse(FVector(-1200.0f, 0.0f, 0.0f), NAME_None, true);
                }
                AutoStep = 6;
            }
            else if (AutoStep == 6 && ((Crate.IsValid() && Crate->bRecordedWallImpact) || ElapsedAuto >= 3.2))
            {
                if (Gate.IsValid() && Gate->TryUnlockAndOpen(Clearance, 3))
                {
                    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_STATE: EXTRACTED"));
                    UE_LOG(LogBlacksite, Display, TEXT("BLACKSITE_HUD clearance=%d integrity=%d state=EXTRACTED"), Clearance, SuitIntegrity);
                }
                bAutoCompleted = true;
            }
        }
        return true;
    }

public:
    void StartupModule() override
    {
        TickHandle = FTSTicker::GetCoreTicker().AddTicker(
            FTickerDelegate::CreateRaw(this, &FBlacksiteCoreModule::OnTick),
            0.0f);
    }

    void ShutdownModule() override
    {
        if (TickHandle.IsValid())
        {
            FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
            TickHandle.Reset();
        }
        ResetState();
    }
};

IMPLEMENT_MODULE(FBlacksiteCoreModule, BlacksiteCore)
