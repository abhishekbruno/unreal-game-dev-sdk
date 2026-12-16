#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RealismExitZone.generated.h"

class UBoxComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismExitZone : public AActor
{
	GENERATED_BODY()

public:
	ARealismExitZone();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> SceneRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ConsolePlinth;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ConsoleMonitor;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> FloorPad;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> ReadinessLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UBoxComponent> InteractBox;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|Exit")
	bool bTriggeredVictory = false;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Exit")
	bool TryCompleteExtraction(bool bFacilityPowered);

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Exit")
	void ResetExitZone();

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void HandleTriggerBegin(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UFUNCTION()
	void HandleTriggerEnd(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex);
};
