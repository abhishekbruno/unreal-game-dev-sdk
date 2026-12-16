#include "RealismExitZone.h"
#include "RealismGameMode.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

ARealismExitZone::ARealismExitZone()
{
	PrimaryActorTick.bCanEverTick = false;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	SetRootComponent(SceneRoot);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube"));

	FloorPad = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FloorPad"));
	FloorPad->SetupAttachment(SceneRoot);
	if (CubeMesh.Object) { FloorPad->SetStaticMesh(CubeMesh.Object); }
	FloorPad->SetRelativeLocation(FVector(0.0f, 0.0f, 4.0f));
	FloorPad->SetRelativeScale3D(FVector(2.2f, 2.2f, 0.08f));
	FloorPad->SetCastShadow(true);

	ConsolePlinth = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ConsolePlinth"));
	ConsolePlinth->SetupAttachment(SceneRoot);
	if (CubeMesh.Object) { ConsolePlinth->SetStaticMesh(CubeMesh.Object); }
	ConsolePlinth->SetRelativeLocation(FVector(85.0f, 0.0f, 54.0f));
	ConsolePlinth->SetRelativeScale3D(FVector(0.55f, 1.15f, 1.0f));
	ConsolePlinth->SetCastShadow(true);

	ConsoleMonitor = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ConsoleMonitor"));
	ConsoleMonitor->SetupAttachment(ConsolePlinth);
	if (CubeMesh.Object) { ConsoleMonitor->SetStaticMesh(CubeMesh.Object); }
	ConsoleMonitor->SetRelativeLocation(FVector(-14.0f, 0.0f, 64.0f));
	ConsoleMonitor->SetRelativeRotation(FRotator(-22.0f, 0.0f, 0.0f));
	ConsoleMonitor->SetRelativeScale3D(FVector(0.18f, 0.85f, 0.45f));

	ReadinessLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ReadinessLight"));
	ReadinessLight->SetupAttachment(SceneRoot);
	ReadinessLight->SetRelativeLocation(FVector(45.0f, 0.0f, 155.0f));
	ReadinessLight->SetLightColor(FLinearColor(0.95f, 0.58f, 0.18f));
	ReadinessLight->SetIntensity(320.0f);
	ReadinessLight->SetAttenuationRadius(260.0f);
	ReadinessLight->ContactShadowLength = 0.08f;

	InteractBox = CreateDefaultSubobject<UBoxComponent>(TEXT("InteractBox"));
	InteractBox->SetupAttachment(SceneRoot);
	InteractBox->SetRelativeLocation(FVector(0.0f, 0.0f, 90.0f));
	InteractBox->SetBoxExtent(FVector(145.0f, 145.0f, 95.0f));
	InteractBox->SetCollisionProfileName(TEXT("Trigger"));
}

void ARealismExitZone::BeginPlay()
{
	Super::BeginPlay();
	InteractBox->OnComponentBeginOverlap.AddDynamic(this, &ARealismExitZone::HandleTriggerBegin);
	InteractBox->OnComponentEndOverlap.AddDynamic(this, &ARealismExitZone::HandleTriggerEnd);
}

bool ARealismExitZone::TryCompleteExtraction(bool bFacilityPowered)
{
	if (!bFacilityPowered || bTriggeredVictory)
	{
		return false;
	}
	bTriggeredVictory = true;
	ReadinessLight->SetLightColor(FLinearColor(0.25f, 0.90f, 0.45f));
	if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
	{
		GM->TriggerVictory(this);
	}
	return true;
}

void ARealismExitZone::ResetExitZone()
{
	bTriggeredVictory = false;
	ReadinessLight->SetLightColor(FLinearColor(0.95f, 0.58f, 0.18f));
}

void ARealismExitZone::HandleTriggerBegin(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (Cast<APawn>(OtherActor))
	{
		if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
		{
			GM->SetActiveExitZone(this);
		}
	}
}

void ARealismExitZone::HandleTriggerEnd(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32)
{
	if (Cast<APawn>(OtherActor))
	{
		if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
		{
			GM->ClearActiveExitZone(this);
		}
	}
}
