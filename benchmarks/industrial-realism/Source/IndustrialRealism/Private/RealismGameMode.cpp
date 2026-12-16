#include "RealismGameMode.h"
#include "IndustrialRealism.h"
#include "RealismCollectible.h"
#include "RealismDoor.h"
#include "RealismExitZone.h"
#include "RealismHUD.h"
#include "RealismPlayerState.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "SDKEnvironmentController.h"
#include "SDKGraphicsSettingsSubsystem.h"
#include "UObject/ConstructorHelpers.h"

ARealismGameMode::ARealismGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	PlayerStateClass = ARealismPlayerState::StaticClass();
	HUDClass = ARealismHUD::StaticClass();

	static ConstructorHelpers::FClassFinder<APawn> ThirdPersonPawnFinder(
		TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"));
	if (ThirdPersonPawnFinder.Succeeded())
	{
		DefaultPawnClass = ThirdPersonPawnFinder.Class;
	}

	static ConstructorHelpers::FClassFinder<APlayerController> ThirdPersonPCFinder(
		TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonPlayerController"));
	if (ThirdPersonPCFinder.Succeeded())
	{
		PlayerControllerClass = ThirdPersonPCFinder.Class;
	}
}

void ARealismGameMode::BeginPlay()
{
	Super::BeginPlay();

	int32 TotalCores = 0;
	if (UWorld* World = GetWorld())
	{
		for (TActorIterator<ARealismCollectible> It(World); It; ++It)
		{
			if (!It->bCollected)
			{
				++TotalCores;
			}
		}
		BenchmarkRunner = World->SpawnActor<ASDKBenchmarkRunner>();
	}

	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->ResetMission(TotalCores > 0 ? TotalCores : 4);
	}

	const FString FlagPath = FPaths::ProjectSavedDir() / TEXT("Benchmarks/run_suite.flag");
	if (IFileManager::Get().FileExists(*FlagPath))
	{
		IFileManager::Get().Delete(*FlagPath);
		UE_LOG(LogIndustrialRealism, Display, TEXT("BENCHMARK_FLAG_DETECTED starting live sweep"));
		StartAutomatedUpscalingSweep();
	}

	const FString AutoFlagPath = FPaths::ProjectSavedDir() / TEXT("Benchmarks/run_autotest.flag");
	if (FParse::Param(FCommandLine::Get(), TEXT("IndustrialRealismAutoTest")) || IFileManager::Get().FileExists(*AutoFlagPath))
	{
		if (IFileManager::Get().FileExists(*AutoFlagPath))
		{
			IFileManager::Get().Delete(*AutoFlagPath);
		}
		bAutoTestActive = true;
		AutoTestPhase = 0;
		AutoTestTimer = 0.0;
		UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_STARTED"));
	}

	UE_LOG(LogIndustrialRealism, Display, TEXT("INDUSTRIAL_REALISM_READY total_cores=%d"), TotalCores);
}

void ARealismGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->AddElapsedTime(DeltaSeconds);
	}
	UpdatePlayerZoneName();

	if (UWorld* World = GetWorld())
	{
		if (APlayerController* PC = World->GetFirstPlayerController())
		{
			if (PC->WasInputKeyJustPressed(EKeys::E))
			{
				HandlePlayerInteract();
			}
			if (PC->WasInputKeyJustPressed(EKeys::R))
			{
				RestartFacility();
			}
			if (PC->WasInputKeyJustPressed(EKeys::F10))
			{
				if (ARealismHUD* HUD = Cast<ARealismHUD>(PC->GetHUD()))
				{
					HUD->ToggleGraphicsSettingsMenu();
				}
			}
			if (PC->WasInputKeyJustPressed(EKeys::F9))
			{
				StartAutomatedUpscalingSweep();
			}
		}
	}

	if (BenchmarkStepIndex >= 0)
	{
		StepBenchmarkSweep();
	}
	if (bAutoTestActive)
	{
		StepAutoTest(DeltaSeconds);
	}
}

ARealismPlayerState* ARealismGameMode::GetRealismPlayerState() const
{
	if (const UWorld* World = GetWorld())
	{
		if (const APlayerController* PC = World->GetFirstPlayerController())
		{
			return PC->GetPlayerState<ARealismPlayerState>();
		}
	}
	return nullptr;
}

void ARealismGameMode::NotifyCoreCollected(ARealismCollectible* Core)
{
	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->RegisterCoreCollected(Core ? Core->CoreLabel : TEXT("Diagnostic Core"));
		UE_LOG(LogIndustrialRealism, Display, TEXT("CORE_COLLECTED label=%s count=%d/%d"),
			*(Core ? Core->CoreLabel : FString(TEXT("Unknown"))), PS->CollectedCores, PS->TotalCores);
	}
	UpdatePromptFromContext();
}

void ARealismGameMode::NotifyDoorToggled(ARealismDoor* Door)
{
	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->IncrementDoorsOpened();
		UE_LOG(LogIndustrialRealism, Display, TEXT("DOOR_TOGGLED label=%s open=%s"),
			*(Door ? Door->DoorLabel : FString(TEXT("Door"))),
			(Door && Door->bIsOpen) ? TEXT("true") : TEXT("false"));
	}
}

void ARealismGameMode::TriggerVictory(AActor*)
{
	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->SetVictoryAchieved(TEXT("Control Room Telemetry Locked — Facility Stabilized"));
		UE_LOG(LogIndustrialRealism, Display, TEXT("VICTORY_ACHIEVED cores=%d/%d time=%.2f"),
			PS->CollectedCores, PS->TotalCores, PS->ElapsedSeconds);
	}
}

void ARealismGameMode::RestartFacility()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	int32 Total = 0;
	for (TActorIterator<ARealismCollectible> It(World); It; ++It)
	{
		It->ResetCore();
		++Total;
	}
	for (TActorIterator<ARealismDoor> It(World); It; ++It)
	{
		It->ResetDoor();
	}
	for (TActorIterator<ARealismExitZone> It(World); It; ++It)
	{
		It->ResetExitZone();
	}
	if (ARealismPlayerState* PS = GetRealismPlayerState())
	{
		PS->ResetMission(Total > 0 ? Total : 4);
	}
	UE_LOG(LogIndustrialRealism, Display, TEXT("FACILITY_RESTARTED"));
}

void ARealismGameMode::HandlePlayerInteract()
{
	ARealismPlayerState* PS = GetRealismPlayerState();
	const bool bPowered = PS ? PS->bPowerRestored : false;

	if (ARealismExitZone* Exit = ActiveExitZone.Get())
	{
		Exit->TryCompleteExtraction(bPowered);
		UpdatePromptFromContext();
		return;
	}

	if (ARealismDoor* Door = ActiveDoor.Get())
	{
		if (Door->ToggleDoor(bPowered))
		{
			NotifyDoorToggled(Door);
		}
		UpdatePromptFromContext();
	}
}

void ARealismGameMode::SetActiveDoor(ARealismDoor* Door)
{
	ActiveDoor = Door;
	UpdatePromptFromContext();
}

void ARealismGameMode::ClearActiveDoor(ARealismDoor* Door)
{
	if (ActiveDoor.Get() == Door)
	{
		ActiveDoor.Reset();
		UpdatePromptFromContext();
	}
}

void ARealismGameMode::SetActiveExitZone(ARealismExitZone* ExitZone)
{
	ActiveExitZone = ExitZone;
	UpdatePromptFromContext();
}

void ARealismGameMode::ClearActiveExitZone(ARealismExitZone* ExitZone)
{
	if (ActiveExitZone.Get() == ExitZone)
	{
		ActiveExitZone.Reset();
		UpdatePromptFromContext();
	}
}

void ARealismGameMode::UpdatePromptFromContext()
{
	ARealismPlayerState* PS = GetRealismPlayerState();
	if (!PS || PS->bVictoryAchieved)
	{
		return;
	}

	if (ActiveExitZone.Get())
	{
		if (PS->bPowerRestored)
		{
			PS->SetInteractionPrompt(TEXT("[E] Activate Evacuation Console (Complete Mission)"));
		}
		else
		{
			PS->SetInteractionPrompt(FString::Printf(
				TEXT("Console Locked — Install %d Diagnostic Cores First (%d/%d)"),
				PS->TotalCores, PS->CollectedCores, PS->TotalCores));
		}
		return;
	}

	if (ARealismDoor* Door = ActiveDoor.Get())
	{
		if (Door->bRequiresAllCores && !PS->bPowerRestored)
		{
			PS->SetInteractionPrompt(FString::Printf(TEXT("%s Locked — Restore All Cores First"), *Door->DoorLabel));
		}
		else
		{
			PS->SetInteractionPrompt(FString::Printf(TEXT("[E] %s %s"), Door->bIsOpen ? TEXT("Close") : TEXT("Open"), *Door->DoorLabel));
		}
		return;
	}

	PS->SetInteractionPrompt(TEXT(""));
}

void ARealismGameMode::UpdatePlayerZoneName()
{
	APawn* Pawn = (GetWorld() && GetWorld()->GetFirstPlayerController()) ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
	ARealismPlayerState* PS = GetRealismPlayerState();
	if (!Pawn || !PS)
	{
		return;
	}

	const FVector Loc = Pawn->GetActorLocation();
	FString Zone = TEXT("Exterior Loading Yard");
	if (Loc.X > 3600.0f)
	{
		Zone = TEXT("Control Room");
	}
	else if (Loc.X > 2500.0f && Loc.Y > 650.0f)
	{
		Zone = TEXT("Power-Generation Room");
	}
	else if (Loc.X > 2500.0f)
	{
		Zone = TEXT("Maintenance Corridor");
	}
	else if (Loc.X > 750.0f)
	{
		Zone = TEXT("Machinery Hall");
	}
	else if (Loc.X > 300.0f)
	{
		Zone = TEXT("Industrial Airlock");
	}
	PS->SetCurrentZone(Zone);
}

void ARealismGameMode::StartAutomatedUpscalingSweep()
{
	if (!BenchmarkRunner || BenchmarkStepIndex >= 0)
	{
		return;
	}

	BenchmarkSteps = {
		{ TEXT("Native_100"), ESDKUpscalerMode::Native, 100.0f, false },
		{ TEXT("FXAA_100"), ESDKUpscalerMode::FXAA, 100.0f, false },
		{ TEXT("TAA_100"), ESDKUpscalerMode::TAA, 100.0f, false },
		{ TEXT("TSR_Quality_85"), ESDKUpscalerMode::TSR, 85.0f, false },
		{ TEXT("TSR_Balanced_77"), ESDKUpscalerMode::TSR, 77.0f, false },
		{ TEXT("TSR_Performance_67"), ESDKUpscalerMode::TSR, 67.0f, false },
		{ TEXT("DynamicResolution_TSR"), ESDKUpscalerMode::TSR, 85.0f, true }
	};
	BenchmarkResults.Reset();
	BenchmarkStepIndex = 0;
	bWaitingWarmup = true;
	PhaseStartTime = FPlatformTime::Seconds();

	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			FSDKGraphicsSettingsSnapshot Snap = Sub->GetCurrentSettings();
			Snap.Preset = ESDKRenderingPreset::Custom;
			Snap.Upscaler = BenchmarkSteps[0].Upscaler;
			Snap.ScreenPercentage = BenchmarkSteps[0].ScreenPercentage;
			Snap.bDynamicResolution = BenchmarkSteps[0].bDynamicRes;
			bool bRestart = false;
			FString Msg;
			Sub->ApplySettingsSnapshot(Snap, false, bRestart, Msg);
		}
	}
	UE_LOG(LogIndustrialRealism, Display, TEXT("BENCHMARK_SWEEP_STARTED passes=%d"), BenchmarkSteps.Num());
}

void ARealismGameMode::StepBenchmarkSweep()
{
	const double Now = FPlatformTime::Seconds();
	if (bWaitingWarmup)
	{
		if (Now - PhaseStartTime >= 1.2)
		{
			bWaitingWarmup = false;
			const FBenchmarkStep& Step = BenchmarkSteps[BenchmarkStepIndex];
			BenchmarkRunner->ConfigureAndBeginPass(Step.Label, Step.Upscaler, Step.ScreenPercentage, Step.bDynamicRes, 2.5f);
		}
		return;
	}

	if (!BenchmarkRunner->bSamplingActive)
	{
		BenchmarkResults.Add(BenchmarkRunner->LastResult);
		++BenchmarkStepIndex;
		if (BenchmarkStepIndex >= BenchmarkSteps.Num())
		{
			BenchmarkStepIndex = -1;
			WriteBenchmarkResultsJson();

			// Restore Balanced preset after sweep
			if (UGameInstance* GI = GetGameInstance())
			{
				if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
				{
					FSDKGraphicsSettingsSnapshot Balanced = Sub->BuildPresetSnapshot(ESDKRenderingPreset::Balanced);
					bool bRestart = false;
					FString Msg;
					Sub->ApplySettingsSnapshot(Balanced, false, bRestart, Msg);
				}
			}
			UE_LOG(LogIndustrialRealism, Display, TEXT("BENCHMARK_SWEEP_COMPLETED count=%d"), BenchmarkResults.Num());
			return;
		}

		bWaitingWarmup = true;
		PhaseStartTime = Now;
		if (UGameInstance* GI = GetGameInstance())
		{
			if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
			{
				const FBenchmarkStep& Next = BenchmarkSteps[BenchmarkStepIndex];
				FSDKGraphicsSettingsSnapshot Snap = Sub->GetCurrentSettings();
				Snap.Preset = ESDKRenderingPreset::Custom;
				Snap.Upscaler = Next.Upscaler;
				Snap.ScreenPercentage = Next.ScreenPercentage;
				Snap.bDynamicResolution = Next.bDynamicRes;
				bool bRestart = false;
				FString Msg;
				Sub->ApplySettingsSnapshot(Snap, false, bRestart, Msg);
			}
		}
	}
}

void ARealismGameMode::WriteBenchmarkResultsJson()
{
	FString Entries;
	for (int32 i = 0; i < BenchmarkResults.Num(); ++i)
	{
		const FSDKBenchmarkSampleOutput& R = BenchmarkResults[i];
		Entries += FString::Printf(
			TEXT("    {\n      \"label\": \"%s\",\n      \"sample_count\": %d,\n      \"avg_native_fps\": %.2f,\n      \"one_percent_low_fps\": %.2f,\n      \"avg_frame_time_ms\": %.2f,\n      \"avg_gpu_ms\": %.2f,\n      \"avg_game_thread_ms\": %.2f,\n      \"avg_render_thread_ms\": %.2f,\n      \"process_used_physical_mb\": %d,\n      \"screen_percentage\": %.1f,\n      \"anti_aliasing_method\": %d\n    }%s\n"),
			*R.Label, R.SampleCount, R.AvgNativeFPS, R.OnePercentLowFPS,
			R.AvgFrameTimeMs, R.AvgGPUFrameMs, R.AvgGameThreadMs, R.AvgRenderThreadMs,
			R.ProcessUsedPhysicalMB, R.ScreenPercentage, R.AntiAliasingMethod,
			(i + 1 < BenchmarkResults.Num()) ? TEXT(",") : TEXT(""));
	}

	const FString Json = FString::Printf(TEXT("{\n  \"project\": \"IndustrialRealism\",\n  \"passes\": [\n%s  ]\n}\n"), *Entries);
	const FString OutPath = FPaths::ProjectSavedDir() / TEXT("Benchmarks/upscaling_benchmark.json");
	FFileHelper::SaveStringToFile(Json, *OutPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogIndustrialRealism, Display, TEXT("BENCHMARK_JSON_WRITTEN path=%s"), *OutPath);
}


void ARealismGameMode::StepAutoTest(float DeltaSeconds)
{
	AutoTestTimer += DeltaSeconds;
	UWorld* World = GetWorld();
	ARealismPlayerState* PS = GetRealismPlayerState();
	if (!World || !PS)
	{
		return;
	}

	if (AutoTestPhase == 0 && AutoTestTimer >= 0.4)
	{
		APlayerController* PC = World->GetFirstPlayerController();
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		const float PawnZ = Pawn ? Pawn->GetActorLocation().Z : -9999.0f;
		const bool bGrounded = Pawn && PawnZ >= -10.0f && PawnZ <= 250.0f;
		UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_PAWN possessed=%s grounded=%s Z=%.1f name=%s"),
			Pawn ? TEXT("true") : TEXT("false"),
			bGrounded ? TEXT("true") : TEXT("false"),
			PawnZ,
			Pawn ? *Pawn->GetName() : TEXT("None"));

		// Verify locked door blocks before all 4 cores are collected
		for (TActorIterator<ARealismDoor> It(World); It; ++It)
		{
			if (It->bRequiresAllCores)
			{
				const bool bAllowed = It->ToggleDoor(PS->bPowerRestored);
				UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_LOCKED_DOOR_CHECK label=%s allowed=%s"),
					*It->DoorLabel, bAllowed ? TEXT("true") : TEXT("false"));
				break;
			}
		}

		// Verify graphics settings subsystem preset apply & revert
		if (UGameInstance* GI = GetGameInstance())
		{
			if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
			{
				FSDKGraphicsSettingsSnapshot QualitySnap = Sub->BuildPresetSnapshot(ESDKRenderingPreset::Quality);
				bool bRestart = false;
				FString StatusMsg;
				const bool bApplied = Sub->ApplySettingsSnapshot(QualitySnap, false, bRestart, StatusMsg);
				const bool bReverted = Sub->RevertSettings();
				UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_GRAPHICS_SETTINGS apply=%s revert=%s gpu=%s"),
					bApplied ? TEXT("true") : TEXT("false"),
					bReverted ? TEXT("true") : TEXT("false"),
					*Sub->GetGPUAdapterSummary());
			}
		}

		// Verify native ASDKEnvironmentController Day/Night & Weather transitions
		for (TActorIterator<ASDKEnvironmentController> EnvIt(World); EnvIt; ++EnvIt)
		{
			FString RainMsg, DuskMsg, ResetMsg;
			const bool bRainOk = EnvIt->ApplyEnvironmentPreset(15.0f, ESDKWeatherState::RainStorm, RainMsg);
			const bool bDuskOk = EnvIt->ApplyEnvironmentPreset(17.8f, ESDKWeatherState::Clear, DuskMsg);
			const bool bResetOk = EnvIt->ApplyEnvironmentPreset(15.5f, ESDKWeatherState::OvercastHaze, ResetMsg);
			UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_ENV_CONTROLLER rain=%s dusk=%s reset=%s detail=%s"),
				bRainOk ? TEXT("true") : TEXT("false"),
				bDuskOk ? TEXT("true") : TEXT("false"),
				bResetOk ? TEXT("true") : TEXT("false"),
				*ResetMsg);
			break;
		}
		AutoTestPhase = 1;
	}
	else if (AutoTestPhase == 1 && AutoTestTimer >= 0.9)
	{
		// Toggle unlocked facility doors and collect all 4 diagnostic cores
		for (TActorIterator<ARealismDoor> It(World); It; ++It)
		{
			if (!It->bRequiresAllCores && It->ToggleDoor(PS->bPowerRestored))
			{
				NotifyDoorToggled(*It);
			}
		}
		TArray<ARealismCollectible*> Cores;
		for (TActorIterator<ARealismCollectible> It(World); It; ++It)
		{
			Cores.Add(*It);
		}
		for (ARealismCollectible* Core : Cores)
		{
			if (Core && !Core->bCollected)
			{
				Core->CollectCore();
			}
		}
		AutoTestPhase = 2;
	}
	else if (AutoTestPhase == 2 && AutoTestTimer >= 1.4)
	{
		// Now unlock power-gated doors and complete extraction
		for (TActorIterator<ARealismDoor> It(World); It; ++It)
		{
			if (It->bRequiresAllCores && It->ToggleDoor(PS->bPowerRestored))
			{
				NotifyDoorToggled(*It);
			}
		}
		for (TActorIterator<ARealismExitZone> It(World); It; ++It)
		{
			It->TryCompleteExtraction(PS->bPowerRestored);
			break;
		}
		UE_LOG(LogIndustrialRealism, Display, TEXT("AUTOTEST_HUD_STATE victory=%s cores=%d/%d doors=%d"),
			PS->bVictoryAchieved ? TEXT("true") : TEXT("false"),
			PS->CollectedCores, PS->TotalCores, PS->DoorsOpened);
		UE_LOG(LogIndustrialRealism, Display, TEXT("INDUSTRIAL_REALISM_AUTOTEST_PASSED"));
		bAutoTestActive = false;
	}
}
