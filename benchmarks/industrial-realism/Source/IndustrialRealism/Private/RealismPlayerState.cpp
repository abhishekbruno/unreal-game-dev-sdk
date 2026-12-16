#include "RealismPlayerState.h"

ARealismPlayerState::ARealismPlayerState()
{
	PrimaryActorTick.bCanEverTick = false;
}

void ARealismPlayerState::ResetMission(int32 InTotalCores)
{
	CollectedCores = 0;
	TotalCores = FMath::Max(1, InTotalCores);
	DoorsOpened = 0;
	ElapsedSeconds = 0.0f;
	bPowerRestored = false;
	bVictoryAchieved = false;
	CurrentZoneName = TEXT("Exterior Loading Yard");
	InteractionPrompt.Reset();
	ObjectiveSummary = FString::Printf(TEXT("Recover %d Diagnostic Power Cores (0/%d)"), TotalCores, TotalCores);
	LastEventBanner = TEXT("Facility telemetry initialized.");
	OnStateChanged.Broadcast();
}

void ARealismPlayerState::RegisterCoreCollected(const FString& CoreLabel)
{
	CollectedCores = FMath::Clamp(CollectedCores + 1, 0, TotalCores);
	bPowerRestored = (CollectedCores >= TotalCores);
	if (bPowerRestored)
	{
		ObjectiveSummary = TEXT("Power grid nominal — proceed to Control Room Evacuation Console");
		LastEventBanner = FString::Printf(TEXT("%s installed. All %d cores synchronized."), *CoreLabel, TotalCores);
	}
	else
	{
		ObjectiveSummary = FString::Printf(TEXT("Recover Diagnostic Power Cores (%d/%d)"), CollectedCores, TotalCores);
		LastEventBanner = FString::Printf(TEXT("Recovered %s (%d/%d)"), *CoreLabel, CollectedCores, TotalCores);
	}
	OnStateChanged.Broadcast();
}

void ARealismPlayerState::IncrementDoorsOpened()
{
	++DoorsOpened;
	OnStateChanged.Broadcast();
}

void ARealismPlayerState::SetCurrentZone(const FString& ZoneName)
{
	if (!ZoneName.Equals(CurrentZoneName))
	{
		CurrentZoneName = ZoneName;
		OnStateChanged.Broadcast();
	}
}

void ARealismPlayerState::SetInteractionPrompt(const FString& Prompt)
{
	if (!Prompt.Equals(InteractionPrompt))
	{
		InteractionPrompt = Prompt;
		OnStateChanged.Broadcast();
	}
}

void ARealismPlayerState::SetVictoryAchieved(const FString& Message)
{
	bVictoryAchieved = true;
	ObjectiveSummary = TEXT("Facility stabilized — telemetry lockout verified");
	LastEventBanner = Message;
	InteractionPrompt.Reset();
	OnStateChanged.Broadcast();
}

void ARealismPlayerState::AddElapsedTime(float DeltaSeconds)
{
	if (!bVictoryAchieved)
	{
		ElapsedSeconds += FMath::Max(0.0f, DeltaSeconds);
	}
}
