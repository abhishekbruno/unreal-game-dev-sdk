#include "RealismCollectible.h"
#include "RealismGameMode.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

ARealismCollectible::ARealismCollectible()
{
	PrimaryActorTick.bCanEverTick = true;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	SetRootComponent(SceneRoot);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylMesh(TEXT("/Engine/BasicShapes/Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube"));

	PedestalBase = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PedestalBase"));
	PedestalBase->SetupAttachment(SceneRoot);
	if (CubeMesh.Object) { PedestalBase->SetStaticMesh(CubeMesh.Object); }
	PedestalBase->SetRelativeLocation(FVector(0.0f, 0.0f, 18.0f));
	PedestalBase->SetRelativeScale3D(FVector(0.65f, 0.65f, 0.36f));
	PedestalBase->SetCastShadow(true);

	HousingCylinder = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HousingCylinder"));
	HousingCylinder->SetupAttachment(SceneRoot);
	if (CylMesh.Object) { HousingCylinder->SetStaticMesh(CylMesh.Object); }
	HousingCylinder->SetRelativeLocation(FVector(0.0f, 0.0f, 64.0f));
	HousingCylinder->SetRelativeScale3D(FVector(0.32f, 0.32f, 0.56f));
	HousingCylinder->SetCastShadow(true);

	TopCap = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TopCap"));
	TopCap->SetupAttachment(HousingCylinder);
	if (CylMesh.Object) { TopCap->SetStaticMesh(CylMesh.Object); }
	TopCap->SetRelativeLocation(FVector(0.0f, 0.0f, 52.0f));
	TopCap->SetRelativeScale3D(FVector(1.18f, 1.18f, 0.14f));
	TopCap->SetCastShadow(true);

	CoreIndicatorBand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreIndicatorBand"));
	CoreIndicatorBand->SetupAttachment(HousingCylinder);
	if (CylMesh.Object) { CoreIndicatorBand->SetStaticMesh(CylMesh.Object); }
	CoreIndicatorBand->SetRelativeScale3D(FVector(1.06f, 1.06f, 0.24f));

	StatusBeacon = CreateDefaultSubobject<UPointLightComponent>(TEXT("StatusBeacon"));
	StatusBeacon->SetupAttachment(HousingCylinder);
	StatusBeacon->SetRelativeLocation(FVector(0.0f, 0.0f, 30.0f));
	StatusBeacon->SetLightColor(FLinearColor(0.20f, 0.72f, 0.95f));
	StatusBeacon->SetIntensity(360.0f);
	StatusBeacon->SetAttenuationRadius(240.0f);
	StatusBeacon->ContactShadowLength = 0.06f;

	PickupTrigger = CreateDefaultSubobject<USphereComponent>(TEXT("PickupTrigger"));
	PickupTrigger->SetupAttachment(SceneRoot);
	PickupTrigger->SetRelativeLocation(FVector(0.0f, 0.0f, 64.0f));
	PickupTrigger->SetSphereRadius(95.0f);
	PickupTrigger->SetCollisionProfileName(TEXT("Trigger"));
}

void ARealismCollectible::BeginPlay()
{
	Super::BeginPlay();
	InitialCoreLoc = HousingCylinder->GetRelativeLocation();
	PickupTrigger->OnComponentBeginOverlap.AddDynamic(this, &ARealismCollectible::HandleOverlapBegin);
}

void ARealismCollectible::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bCollected && HousingCylinder)
	{
		BobTime += DeltaSeconds;
		HousingCylinder->AddRelativeRotation(FRotator(0.0f, 45.0f * DeltaSeconds, 0.0f));
		HousingCylinder->SetRelativeLocation(InitialCoreLoc + FVector(0.0f, 0.0f, FMath::Sin(BobTime * 2.4f) * 3.5f));
	}
}

void ARealismCollectible::CollectCore()
{
	if (bCollected)
	{
		return;
	}
	bCollected = true;
	HousingCylinder->SetVisibility(false, true);
	StatusBeacon->SetVisibility(false);
	PickupTrigger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
	{
		GM->NotifyCoreCollected(this);
	}
}

void ARealismCollectible::ResetCore()
{
	bCollected = false;
	HousingCylinder->SetVisibility(true, true);
	HousingCylinder->SetRelativeLocation(InitialCoreLoc);
	StatusBeacon->SetVisibility(true);
	PickupTrigger->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
}

void ARealismCollectible::HandleOverlapBegin(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (!bCollected && Cast<APawn>(OtherActor))
	{
		CollectCore();
	}
}
