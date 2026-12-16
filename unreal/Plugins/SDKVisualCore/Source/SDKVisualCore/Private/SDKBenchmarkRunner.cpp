#include "SDKBenchmarkRunner.h"
#include "SDKVisualCore.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "RenderTimer.h"
#include "RHI.h"

ASDKBenchmarkRunner::ASDKBenchmarkRunner()
{
	PrimaryActorTick.bCanEverTick = true;
}

void ASDKBenchmarkRunner::BeginSamplingPass(const FString& PassLabel, float DurationSeconds)
{
	ActiveLabel = PassLabel;
	FrameTimesMs.Reset();
	GPUFrameTimesMs.Reset();
	GameThreadTimesMs.Reset();
	RenderThreadTimesMs.Reset();
	LastFrameTimestamp = FPlatformTime::Seconds();
	PassEndTime = LastFrameTimestamp + FMath::Max(0.5f, DurationSeconds);
	bSamplingActive = true;
	UE_LOG(LogSDKVisualCore, Display, TEXT("BENCHMARK_PASS_START label=%s duration=%.2f"), *ActiveLabel, DurationSeconds);
}

void ASDKBenchmarkRunner::ConfigureAndBeginPass(
	const FString& PassLabel,
	ESDKUpscalerMode Upscaler,
	float ScreenPercentage,
	bool bDynamicRes,
	float DurationSeconds)
{
	if (UWorld* World = GetWorld())
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
			{
				FSDKGraphicsSettingsSnapshot Snap = Sub->GetCurrentSettings();
				Snap.Preset = ESDKRenderingPreset::Custom;
				Snap.Upscaler = Upscaler;
				Snap.ScreenPercentage = ScreenPercentage;
				Snap.bDynamicResolution = bDynamicRes;
				bool bRestart = false;
				FString Msg;
				Sub->ApplySettingsSnapshot(Snap, false, bRestart, Msg);
			}
		}
	}
	BeginSamplingPass(PassLabel, DurationSeconds);
}

void ASDKBenchmarkRunner::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bSamplingActive)
	{
		return;
	}

	const double Now = FPlatformTime::Seconds();
	const float RawFrameMs = static_cast<float>((Now - LastFrameTimestamp) * 1000.0);
	LastFrameTimestamp = Now;

	if (RawFrameMs > 0.05f && RawFrameMs < 2000.0f)
	{
		FrameTimesMs.Add(RawFrameMs);
		const float GpuMs = static_cast<float>(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
		GPUFrameTimesMs.Add(GpuMs > 0.01f ? GpuMs : RawFrameMs);
		const float GameMs = static_cast<float>(FPlatformTime::ToMilliseconds(GGameThreadTime));
		const float RenderMs = static_cast<float>(FPlatformTime::ToMilliseconds(GRenderThreadTime));
		GameThreadTimesMs.Add(GameMs > 0.01f ? GameMs : RawFrameMs);
		RenderThreadTimesMs.Add(RenderMs > 0.01f ? RenderMs : RawFrameMs);
	}

	if (Now >= PassEndTime)
	{
		FinalizeSamplingPass();
	}
}

FSDKBenchmarkSampleOutput ASDKBenchmarkRunner::FinalizeSamplingPass()
{
	bSamplingActive = false;
	FSDKBenchmarkSampleOutput Out;
	Out.Label = ActiveLabel;
	Out.SampleCount = FrameTimesMs.Num();

	if (Out.SampleCount > 0)
	{
		float SumMs = 0.0f, SumGpu = 0.0f, SumGame = 0.0f, SumRender = 0.0f;
		for (int32 i = 0; i < Out.SampleCount; ++i)
		{
			SumMs += FrameTimesMs[i];
			SumGpu += GPUFrameTimesMs[i];
			SumGame += GameThreadTimesMs[i];
			SumRender += RenderThreadTimesMs[i];
		}
		Out.AvgFrameTimeMs = SumMs / static_cast<float>(Out.SampleCount);
		Out.AvgNativeFPS = Out.AvgFrameTimeMs > 0.01f ? (1000.0f / Out.AvgFrameTimeMs) : 0.0f;
		Out.AvgGPUFrameMs = SumGpu / static_cast<float>(Out.SampleCount);
		Out.AvgGameThreadMs = SumGame / static_cast<float>(Out.SampleCount);
		Out.AvgRenderThreadMs = SumRender / static_cast<float>(Out.SampleCount);

		TArray<float> Sorted = FrameTimesMs;
		Sorted.Sort([](float A, float B) { return A > B; }); // descending slowest frame times
		const int32 SlowIdx = FMath::Clamp(FMath::FloorToInt(static_cast<float>(Sorted.Num()) * 0.01f), 0, Sorted.Num() - 1);
		Out.OnePercentLowFPS = Sorted[SlowIdx] > 0.01f ? (1000.0f / Sorted[SlowIdx]) : 0.0f;
	}

	const FPlatformMemoryStats Mem = FPlatformMemory::GetStats();
	Out.ProcessUsedPhysicalMB = static_cast<int32>(Mem.UsedPhysical / (1024ULL * 1024ULL));

	if (IConsoleVariable* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
	{
		Out.ScreenPercentage = SP->GetFloat();
	}
	if (IConsoleVariable* AA = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod")))
	{
		Out.AntiAliasingMethod = AA->GetInt();
	}

	LastResult = Out;
	UE_LOG(LogSDKVisualCore, Display,
		TEXT("BENCHMARK_RESULT label=%s samples=%d native_fps=%.2f p1_low=%.2f frame_ms=%.2f gpu_ms=%.2f game_ms=%.2f render_ms=%.2f mem_mb=%d sp=%.0f aa=%d"),
		*Out.Label, Out.SampleCount, Out.AvgNativeFPS, Out.OnePercentLowFPS, Out.AvgFrameTimeMs,
		Out.AvgGPUFrameMs, Out.AvgGameThreadMs, Out.AvgRenderThreadMs, Out.ProcessUsedPhysicalMB,
		Out.ScreenPercentage, Out.AntiAliasingMethod);
	return Out;
}
