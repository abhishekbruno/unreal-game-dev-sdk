#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BlacksiteActors.generated.h"

class UBoxComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class BLACKSITECORE_API ABlacksiteBeacon : public AActor
{
    GENERATED_BODY()

public:
    ABlacksiteBeacon();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<UStaticMeshComponent> BeaconMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<USphereComponent> TriggerSphere;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blacksite")
    int32 BeaconIndex = 0;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    bool bActivated = false;

    UFUNCTION(BlueprintCallable, Category = "Blacksite")
    bool ActivateBeacon();
};

UCLASS()
class BLACKSITECORE_API ABlacksiteSectorGate : public AActor
{
    GENERATED_BODY()

public:
    ABlacksiteSectorGate();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<UStaticMeshComponent> GateMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    bool bUnlocked = false;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    bool bOpen = false;

    UFUNCTION(BlueprintCallable, Category = "Blacksite")
    bool TryUnlockAndOpen(int32 ClearanceLevel, int32 RequiredClearance);
};

UCLASS()
class BLACKSITECORE_API ABlacksitePatrolDrone : public AActor
{
    GENERATED_BODY()

public:
    ABlacksitePatrolDrone();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<UStaticMeshComponent> DroneMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blacksite")
    TArray<FVector> Waypoints;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    int32 TargetWaypointIndex = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blacksite")
    float PatrolSpeed = 350.0f;

    bool StepPatrol(float DeltaSeconds, int32& OutArrivedIndex);
};

UCLASS()
class BLACKSITECORE_API ABlacksiteHazardZone : public AActor
{
    GENERATED_BODY()

public:
    ABlacksiteHazardZone();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<UBoxComponent> HazardBox;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blacksite")
    float DamagePulse = 40.0f;
};

UCLASS()
class BLACKSITECORE_API ABlacksiteBreachCrate : public AActor
{
    GENERATED_BODY()

public:
    ABlacksiteBreachCrate();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    TObjectPtr<UStaticMeshComponent> CrateMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Blacksite")
    bool bRecordedWallImpact = false;

    virtual void NotifyHit(
        UPrimitiveComponent* MyComp,
        AActor* Other,
        UPrimitiveComponent* OtherComp,
        bool bSelfMoved,
        FVector HitLocation,
        FVector HitNormal,
        FVector NormalImpulse,
        const FHitResult& Hit) override;
};
