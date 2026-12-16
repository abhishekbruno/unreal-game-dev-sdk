#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "SDKBenchmarkRunner.h"
#include "RealismGameMode.generated.h"

class ARealismCollectible;
class ARealismDoor;
class ARealismExitZone;
class ARealismPlayerState;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ARealismGameMode();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	ARealismPlayerState* GetRealismPlayerState() const;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	void NotifyCoreCollected(ARealismCollectible* Core);

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	void NotifyDoorToggled(ARealismDoor* Door);

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	void TriggerVictory(AActor* Activator);

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	void RestartFacility();

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|Gameplay")
	void HandlePlayerInteract();

	UFUNCTION(Exec, BlueprintCallable, Category = "IndustrialRealism|Benchmark")
	void StartAutomatedUpscalingSweep();

	void SetActiveDoor(ARealismDoor* Door);
	void ClearActiveDoor(ARealismDoor* Door);
	void SetActiveExitZone(ARealismExitZone* ExitZone);
	void ClearActiveExitZone(ARealismExitZone* ExitZone);
	void UpdatePromptFromContext();

protected:
	virtual void BeginPlay() override;

private:
	struct FBenchmarkStep
	{
		FString Label;
		ESDKUpscalerMode Upscaler;
		float ScreenPercentage;
		bool bDynamicRes;
	};

	TWeakObjectPtr<ARealismDoor> ActiveDoor;
	TWeakObjectPtr<ARealismExitZone> ActiveExitZone;

	// Automated live GPU & upscaling benchmark state machine
	UPROPERTY()
	TObjectPtr<ASDKBenchmarkRunner> BenchmarkRunner;

	TArray<FBenchmarkStep> BenchmarkSteps;
	TArray<FSDKBenchmarkSampleOutput> BenchmarkResults;
	int32 BenchmarkStepIndex = -1;
	bool bWaitingWarmup = false;
	double PhaseStartTime = 0.0;

	void StepBenchmarkSweep();
	void WriteBenchmarkResultsJson();
	void UpdatePlayerZoneName();
	void StepAutoTest(float DeltaSeconds);

	bool bAutoTestActive = false;
	int32 AutoTestPhase = 0;
	double AutoTestTimer = 0.0;
};
