#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SDKGraphicsSettingsSubsystem.h"
#include "SDKBenchmarkRunner.generated.h"

USTRUCT(BlueprintType)
struct SDKVISUALCORE_API FSDKBenchmarkSampleOutput
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	FString Label;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	int32 SampleCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float AvgNativeFPS = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float OnePercentLowFPS = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float AvgFrameTimeMs = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float AvgGPUFrameMs = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float AvgGameThreadMs = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float AvgRenderThreadMs = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	int32 ProcessUsedPhysicalMB = 0;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	float ScreenPercentage = 100.0f;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	int32 AntiAliasingMethod = 4;
};

UCLASS(Blueprintable, BlueprintType)
class SDKVISUALCORE_API ASDKBenchmarkRunner : public AActor
{
	GENERATED_BODY()

public:
	ASDKBenchmarkRunner();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "SDK|Benchmark")
	void BeginSamplingPass(const FString& PassLabel, float DurationSeconds);

	UFUNCTION(BlueprintCallable, Category = "SDK|Benchmark")
	void ConfigureAndBeginPass(const FString& PassLabel, ESDKUpscalerMode Upscaler, float ScreenPercentage, bool bDynamicRes, float DurationSeconds);

	UFUNCTION(BlueprintCallable, Category = "SDK|Benchmark")
	FSDKBenchmarkSampleOutput FinalizeSamplingPass();

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	bool bSamplingActive = false;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Benchmark")
	FSDKBenchmarkSampleOutput LastResult;

private:
	FString ActiveLabel;
	double PassEndTime = 0.0;
	double LastFrameTimestamp = 0.0;
	TArray<float> FrameTimesMs;
	TArray<float> GPUFrameTimesMs;
	TArray<float> GameThreadTimesMs;
	TArray<float> RenderThreadTimesMs;
};
