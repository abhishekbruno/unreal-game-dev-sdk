#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "RealismPlayerState.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnRealismStateChanged);

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismPlayerState : public APlayerState
{
	GENERATED_BODY()

public:
	ARealismPlayerState();

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	int32 CollectedCores = 0;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	int32 TotalCores = 4;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	int32 DoorsOpened = 0;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	float ElapsedSeconds = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	bool bPowerRestored = false;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	bool bVictoryAchieved = false;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	FString CurrentZoneName = TEXT("Exterior Loading Yard");

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	FString InteractionPrompt;

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	FString ObjectiveSummary = TEXT("Locate 4 Diagnostic Power Cores");

	UPROPERTY(BlueprintReadOnly, Category = "IndustrialRealism|State")
	FString LastEventBanner;

	UPROPERTY(BlueprintAssignable, Category = "IndustrialRealism|State")
	FOnRealismStateChanged OnStateChanged;

	void ResetMission(int32 InTotalCores);
	void RegisterCoreCollected(const FString& CoreLabel);
	void IncrementDoorsOpened();
	void SetCurrentZone(const FString& ZoneName);
	void SetInteractionPrompt(const FString& Prompt);
	void SetVictoryAchieved(const FString& Message);
	void AddElapsedTime(float DeltaSeconds);
};
