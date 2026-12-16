#include "RealismDoor.h"
#include "RealismGameMode.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

ARealismDoor::ARealismDoor()
{
	PrimaryActorTick.bCanEverTick = true;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	SetRootComponent(SceneRoot);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylMesh(TEXT("/Engine/BasicShapes/Cylinder"));

	auto MakePart = [&](const TCHAR* Name, UStaticMesh* Mesh, FVector Loc, FVector Scale) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(SceneRoot);
		if (Mesh) { Comp->SetStaticMesh(Mesh); }
		Comp->SetRelativeLocation(Loc);
		Comp->SetRelativeScale3D(Scale);
		Comp->SetCastShadow(true);
		return Comp;
	};

	LeftJamb = MakePart(TEXT("LeftJamb"), CubeMesh.Object, FVector(0.0f, -125.0f, 150.0f), FVector(0.38f, 0.24f, 3.0f));
	RightJamb = MakePart(TEXT("RightJamb"), CubeMesh.Object, FVector(0.0f, 125.0f, 150.0f), FVector(0.38f, 0.24f, 3.0f));
	HeaderLintle = MakePart(TEXT("HeaderLintel"), CubeMesh.Object, FVector(0.0f, 0.0f, 315.0f), FVector(0.44f, 2.8f, 0.35f));
	ThresholdPlate = MakePart(TEXT("ThresholdPlate"), CubeMesh.Object, FVector(0.0f, 0.0f, 3.0f), FVector(0.65f, 2.4f, 0.06f));
	DoorLeaf = MakePart(TEXT("DoorLeaf"), CubeMesh.Object, FVector(0.0f, 0.0f, 148.0f), FVector(0.16f, 2.25f, 2.86f));
	ReinforceRib = MakePart(TEXT("ReinforceRib"), CubeMesh.Object, FVector(0.0f, 0.0f, 148.0f), FVector(0.24f, 1.85f, 0.38f));
	ActuatorHousing = MakePart(TEXT("ActuatorHousing"), CylMesh.Object, FVector(18.0f, 75.0f, 315.0f), FVector(0.18f, 0.18f, 1.4f));
	ActuatorHousing->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
	KeypadPanel = MakePart(TEXT("KeypadPanel"), CubeMesh.Object, FVector(-26.0f, -125.0f, 128.0f), FVector(0.12f, 0.18f, 0.28f));

	StatusLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("StatusLight"));
	StatusLight->SetupAttachment(SceneRoot);
	StatusLight->SetRelativeLocation(FVector(-34.0f, -125.0f, 148.0f));
	StatusLight->SetIntensity(220.0f);
	StatusLight->SetAttenuationRadius(180.0f);
	StatusLight->bUseInverseSquaredFalloff = true;
	StatusLight->ContactShadowLength = 0.08f;

	InteractTrigger = CreateDefaultSubobject<UBoxComponent>(TEXT("InteractTrigger"));
	InteractTrigger->SetupAttachment(SceneRoot);
	InteractTrigger->SetRelativeLocation(FVector(0.0f, 0.0f, 140.0f));
	InteractTrigger->SetBoxExtent(FVector(150.0f, 150.0f, 140.0f));
	InteractTrigger->SetCollisionProfileName(TEXT("Trigger"));
}

void ARealismDoor::BeginPlay()
{
	Super::BeginPlay();
	ClosedLeafLocation = DoorLeaf->GetRelativeLocation();
	ClosedRibLocation = ReinforceRib->GetRelativeLocation();
	OpenAlpha = bIsOpen ? 1.0f : 0.0f;
	InteractTrigger->OnComponentBeginOverlap.AddDynamic(this, &ARealismDoor::HandleTriggerBeginOverlap);
	InteractTrigger->OnComponentEndOverlap.AddDynamic(this, &ARealismDoor::HandleTriggerEndOverlap);
	RefreshIndicatorColor();
}

void ARealismDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bIsOpen ? 1.0f : 0.0f;
	if (!FMath::IsNearlyEqual(OpenAlpha, Target, 0.002f))
	{
		OpenAlpha = FMath::FInterpTo(OpenAlpha, Target, DeltaSeconds, 5.5f);
		const FVector Delta = OpenSlideOffset * OpenAlpha;
		DoorLeaf->SetRelativeLocation(ClosedLeafLocation + Delta);
		ReinforceRib->SetRelativeLocation(ClosedRibLocation + Delta);
	}
}

bool ARealismDoor::ToggleDoor(bool bFacilityPowered)
{
	if (bRequiresAllCores && !bFacilityPowered)
	{
		RefreshIndicatorColor();
		return false;
	}
	bIsOpen = !bIsOpen;
	RefreshIndicatorColor();
	return true;
}

void ARealismDoor::ResetDoor()
{
	bIsOpen = false;
	OpenAlpha = 0.0f;
	DoorLeaf->SetRelativeLocation(ClosedLeafLocation);
	ReinforceRib->SetRelativeLocation(ClosedRibLocation);
	RefreshIndicatorColor();
}

void ARealismDoor::RefreshIndicatorColor()
{
	if (!StatusLight)
	{
		return;
	}
	if (bIsOpen)
	{
		StatusLight->SetLightColor(FLinearColor(0.25f, 0.85f, 0.45f));
	}
	else if (bRequiresAllCores)
	{
		StatusLight->SetLightColor(FLinearColor(0.90f, 0.28f, 0.18f));
	}
	else
	{
		StatusLight->SetLightColor(FLinearColor(0.95f, 0.68f, 0.22f));
	}
}

void ARealismDoor::HandleTriggerBeginOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (Cast<APawn>(OtherActor))
	{
		if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
		{
			GM->SetActiveDoor(this);
		}
	}
}

void ARealismDoor::HandleTriggerEndOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32)
{
	if (Cast<APawn>(OtherActor))
	{
		if (ARealismGameMode* GM = GetWorld() ? GetWorld()->GetAuthGameMode<ARealismGameMode>() : nullptr)
		{
			GM->ClearActiveDoor(this);
		}
	}
}
