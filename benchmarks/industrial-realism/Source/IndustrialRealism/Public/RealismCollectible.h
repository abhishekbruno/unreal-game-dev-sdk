#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RealismCollectible.generated.h"

class USphereComponent;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismCollectible : public AActor
{
	GENERATED_BODY()

public:
	ARealismCollectible();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> SceneRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> PedestalBase;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HousingCylinder;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> TopCap;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> CoreIndicatorBand;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> StatusBeacon;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USphereComponent> PickupTrigger;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "IndustrialRealism|Collectible")
	FString CoreLabel = TEXT("Diagnostic Core");

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|Collectible")
	bool bCollected = false;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Collectible")
	void CollectCore();

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Collectible")
	void ResetCore();

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void HandleOverlapBegin(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
		UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

private:
	FVector InitialCoreLoc = FVector::ZeroVector;
	float BobTime = 0.0f;
};
