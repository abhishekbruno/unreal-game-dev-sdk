#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RealismDoor.generated.h"

class UBoxComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismDoor : public AActor
{
	GENERATED_BODY()

public:
	ARealismDoor();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> SceneRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> LeftJamb;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> RightJamb;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HeaderLintle;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ThresholdPlate;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> DoorLeaf;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ReinforceRib;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ActuatorHousing;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> KeypadPanel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> StatusLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UBoxComponent> InteractTrigger;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "IndustrialRealism|Door")
	FString DoorLabel = TEXT("Sector Airlock Door");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "IndustrialRealism|Door")
	FVector OpenSlideOffset = FVector(0.0f, 195.0f, 0.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "IndustrialRealism|Door")
	bool bIsOpen = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "IndustrialRealism|Door")
	bool bRequiresAllCores = false;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Door")
	bool ToggleDoor(bool bFacilityPowered);

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Door")
	void ResetDoor();

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void HandleTriggerBeginOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UFUNCTION()
	void HandleTriggerEndOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);

private:
	FVector ClosedLeafLocation = FVector::ZeroVector;
	FVector ClosedRibLocation = FVector::ZeroVector;
	float OpenAlpha = 0.0f;
	void RefreshIndicatorColor();
};
