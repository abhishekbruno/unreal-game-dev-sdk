#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SDKGraphicsSettingsSubsystem.generated.h"

UENUM(BlueprintType)
enum class ESDKRenderingPreset : uint8
{
	Eco,
	Performance,
	Balanced,
	Quality,
	Ultra,
	Cinematic,
	Adaptive,
	Custom
};

UENUM(BlueprintType)
enum class ESDKUpscalerMode : uint8
{
	Native,
	FXAA,
	TAA,
	TSR,
	DLSS,
	DLAA,
	FSR,
	XeSS
};

USTRUCT(BlueprintType)
struct SDKVISUALCORE_API FSDKUpscalerCapability
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Graphics")
	ESDKUpscalerMode Mode = ESDKUpscalerMode::TSR;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Graphics")
	bool bSupported = false;

	UPROPERTY(BlueprintReadOnly, Category = "SDK|Graphics")
	FString StatusReason;
};

USTRUCT(BlueprintType)
struct SDKVISUALCORE_API FSDKGraphicsSettingsSnapshot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	FIntPoint Resolution = FIntPoint(1920, 1080);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 WindowMode = 1; // 0=Fullscreen, 1=WindowedFullscreen, 2=Windowed

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	ESDKRenderingPreset Preset = ESDKRenderingPreset::Balanced;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	ESDKUpscalerMode Upscaler = ESDKUpscalerMode::TSR;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	float ScreenPercentage = 80.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	bool bDynamicResolution = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	bool bFrameGeneration = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	bool bRayTracing = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	bool bVSync = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	float FrameRateLimit = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 TextureQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 ShadowQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 GlobalIlluminationQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 ReflectionQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 VolumetricFogQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 AmbientOcclusionLevels = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 EffectsQuality = 2;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Graphics")
	int32 PostProcessQuality = 2;
};

UCLASS(BlueprintType)
class SDKVISUALCORE_API USDKGraphicsSettingsSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	FSDKGraphicsSettingsSnapshot GetCurrentSettings() const { return CurrentSettings; }

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	TArray<FSDKUpscalerCapability> QueryUpscalerCapabilities() const;

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	bool IsFrameGenerationSupported(FString& OutReason) const;

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	bool IsHardwareRayTracingSupported(FString& OutReason) const;

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	FSDKGraphicsSettingsSnapshot BuildPresetSnapshot(ESDKRenderingPreset Preset) const;

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	bool ApplySettingsSnapshot(const FSDKGraphicsSettingsSnapshot& NewSettings, bool bSaveToDisk, bool& bOutRestartRequired, FString& OutStatusMessage);

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	bool RevertSettings();

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	FSDKGraphicsSettingsSnapshot ResetToDefaults(bool bSaveToDisk);

	UFUNCTION(BlueprintCallable, Category = "SDK|Graphics")
	FString GetGPUAdapterSummary() const;

private:
	FSDKGraphicsSettingsSnapshot CurrentSettings;
	FSDKGraphicsSettingsSnapshot PreviousSnapshot;
	bool bHasPreviousSnapshot = false;

	bool IsPluginEnabledOrPresent(const TCHAR* PluginName) const;
	void ApplyCVars(const FSDKGraphicsSettingsSnapshot& S);
	void SyncFromEngineUserSettings();
};
