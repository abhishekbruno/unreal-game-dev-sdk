#include "SDKGraphicsSettingsSubsystem.h"
#include "SDKVisualCore.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Interfaces/IPluginManager.h"
#include "RHI.h"

void USDKGraphicsSettingsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	SyncFromEngineUserSettings();
	PreviousSnapshot = CurrentSettings;
	bHasPreviousSnapshot = true;
}

bool USDKGraphicsSettingsSubsystem::IsPluginEnabledOrPresent(const TCHAR* PluginName) const
{
	const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName);
	return Plugin.IsValid() && Plugin->IsEnabled();
}

FString USDKGraphicsSettingsSubsystem::GetGPUAdapterSummary() const
{
	return GRHIAdapterName.IsEmpty() ? TEXT("Unknown RHI Adapter") : GRHIAdapterName;
}

bool USDKGraphicsSettingsSubsystem::IsFrameGenerationSupported(FString& OutReason) const
{
	const bool bPlugin = IsPluginEnabledOrPresent(TEXT("Streamline")) || IsPluginEnabledOrPresent(TEXT("DLSS"));
	const FString Adapter = GetGPUAdapterSummary();
	if (!bPlugin)
	{
		OutReason = FString::Printf(TEXT("Disabled on %s: Streamline/DLSS Frame Generation plugin not installed."), *Adapter);
		return false;
	}
	if (!Adapter.Contains(TEXT("RTX 40")) && !Adapter.Contains(TEXT("RTX 50")))
	{
		OutReason = FString::Printf(TEXT("Unsupported on %s: requires RTX 40/50 Ada/Blackwell Optical Flow."), *Adapter);
		return false;
	}
	OutReason = TEXT("Supported");
	return true;
}

bool USDKGraphicsSettingsSubsystem::IsHardwareRayTracingSupported(FString& OutReason) const
{
	const FString Adapter = GetGPUAdapterSummary();
	if (Adapter.Contains(TEXT("RTX 2050")) || Adapter.Contains(TEXT("GTX")))
	{
		OutReason = FString::Printf(TEXT("Restricted on %s: <= 4 GB VRAM budget prefers Software Lumen RT."), *Adapter);
		return false;
	}
	if (Adapter.Contains(TEXT("RTX")) || Adapter.Contains(TEXT("RX 6")) || Adapter.Contains(TEXT("RX 7")) || Adapter.Contains(TEXT("Arc")))
	{
		OutReason = TEXT("Hardware RT capable");
		return true;
	}
	OutReason = FString::Printf(TEXT("Unavailable on %s"), *Adapter);
	return false;
}

TArray<FSDKUpscalerCapability> USDKGraphicsSettingsSubsystem::QueryUpscalerCapabilities() const
{
	TArray<FSDKUpscalerCapability> Caps;
	const FString Adapter = GetGPUAdapterSummary();

	auto AddCap = [&](ESDKUpscalerMode Mode, bool bSupported, const FString& Reason)
	{
		FSDKUpscalerCapability Item;
		Item.Mode = Mode;
		Item.bSupported = bSupported;
		Item.StatusReason = Reason;
		Caps.Add(Item);
	};

	AddCap(ESDKUpscalerMode::Native, true, TEXT("100% Native resolution"));
	AddCap(ESDKUpscalerMode::FXAA, true, TEXT("Low-cost post AA"));
	AddCap(ESDKUpscalerMode::TAA, true, TEXT("Temporal Anti-Aliasing"));
	AddCap(ESDKUpscalerMode::TSR, true, TEXT("UE 5.8 Temporal Super Resolution"));

	const bool bHasDLSS = IsPluginEnabledOrPresent(TEXT("DLSS"));
	const bool bIsRTX = Adapter.Contains(TEXT("RTX"));
	AddCap(ESDKUpscalerMode::DLSS, bHasDLSS && bIsRTX,
		bHasDLSS ? TEXT("NVIDIA DLSS plugin active") : TEXT("Requires NVIDIA DLSS UE plugin"));
	AddCap(ESDKUpscalerMode::DLAA, bHasDLSS && bIsRTX,
		bHasDLSS ? TEXT("Native-res AI anti-aliasing (does not raise FPS)") : TEXT("Requires NVIDIA DLSS UE plugin"));

	const bool bHasFSR = IsPluginEnabledOrPresent(TEXT("FSR3")) || IsPluginEnabledOrPresent(TEXT("FSR2")) || IsPluginEnabledOrPresent(TEXT("FFX"));
	AddCap(ESDKUpscalerMode::FSR, bHasFSR,
		bHasFSR ? TEXT("AMD FSR plugin active") : TEXT("Requires AMD FSR UE plugin"));

	const bool bHasXeSS = IsPluginEnabledOrPresent(TEXT("XeSS"));
	AddCap(ESDKUpscalerMode::XeSS, bHasXeSS,
		bHasXeSS ? TEXT("Intel XeSS plugin active") : TEXT("Requires Intel XeSS UE plugin"));

	return Caps;
}

FSDKGraphicsSettingsSnapshot USDKGraphicsSettingsSubsystem::BuildPresetSnapshot(ESDKRenderingPreset Preset) const
{
	FSDKGraphicsSettingsSnapshot S = CurrentSettings;
	S.Preset = Preset;
	S.bFrameGeneration = false;
	S.bRayTracing = false;

	switch (Preset)
	{
	case ESDKRenderingPreset::Eco:
		S.Upscaler = ESDKUpscalerMode::FXAA;
		S.ScreenPercentage = 70.0f;
		S.bDynamicResolution = true;
		S.TextureQuality = 1;
		S.ShadowQuality = 1;
		S.GlobalIlluminationQuality = 0;
		S.ReflectionQuality = 0;
		S.VolumetricFogQuality = 0;
		S.AmbientOcclusionLevels = 1;
		S.EffectsQuality = 1;
		S.PostProcessQuality = 1;
		break;
	case ESDKRenderingPreset::Performance:
		S.Upscaler = ESDKUpscalerMode::TAA;
		S.ScreenPercentage = 75.0f;
		S.bDynamicResolution = true;
		S.TextureQuality = 2;
		S.ShadowQuality = 2;
		S.GlobalIlluminationQuality = 1;
		S.ReflectionQuality = 1;
		S.VolumetricFogQuality = 0;
		S.AmbientOcclusionLevels = 1;
		S.EffectsQuality = 2;
		S.PostProcessQuality = 1;
		break;
	case ESDKRenderingPreset::Balanced:
		S.Upscaler = ESDKUpscalerMode::TSR;
		S.ScreenPercentage = 77.0f;
		S.bDynamicResolution = false;
		S.TextureQuality = 2;
		S.ShadowQuality = 2;
		S.GlobalIlluminationQuality = 2;
		S.ReflectionQuality = 2;
		S.VolumetricFogQuality = 1;
		S.AmbientOcclusionLevels = 2;
		S.EffectsQuality = 2;
		S.PostProcessQuality = 2;
		break;
	case ESDKRenderingPreset::Quality:
		S.Upscaler = ESDKUpscalerMode::TSR;
		S.ScreenPercentage = 85.0f;
		S.bDynamicResolution = false;
		S.TextureQuality = 2;
		S.ShadowQuality = 3;
		S.GlobalIlluminationQuality = 2;
		S.ReflectionQuality = 2;
		S.VolumetricFogQuality = 2;
		S.AmbientOcclusionLevels = 2;
		S.EffectsQuality = 2;
		S.PostProcessQuality = 2;
		break;
	case ESDKRenderingPreset::Ultra:
	case ESDKRenderingPreset::Cinematic:
	{
		S.Upscaler = ESDKUpscalerMode::TSR;
		S.ScreenPercentage = 100.0f;
		S.bDynamicResolution = false;
		S.TextureQuality = 3;
		S.ShadowQuality = 3;
		S.GlobalIlluminationQuality = 3;
		S.ReflectionQuality = 3;
		S.VolumetricFogQuality = 3;
		S.AmbientOcclusionLevels = 3;
		S.EffectsQuality = 3;
		S.PostProcessQuality = 3;
		FString Dummy;
		S.bRayTracing = IsHardwareRayTracingSupported(Dummy);
		break;
	}
	case ESDKRenderingPreset::Adaptive:
		S.Upscaler = ESDKUpscalerMode::TSR;
		S.ScreenPercentage = 80.0f;
		S.bDynamicResolution = true;
		S.TextureQuality = 2;
		S.ShadowQuality = 2;
		S.GlobalIlluminationQuality = 2;
		S.ReflectionQuality = 2;
		S.VolumetricFogQuality = 1;
		S.AmbientOcclusionLevels = 2;
		S.EffectsQuality = 2;
		S.PostProcessQuality = 2;
		break;
	default:
		break;
	}
	return S;
}

void USDKGraphicsSettingsSubsystem::SyncFromEngineUserSettings()
{
	if (UGameUserSettings* GUS = UGameUserSettings::GetGameUserSettings())
	{
		CurrentSettings.Resolution = GUS->GetScreenResolution();
		CurrentSettings.WindowMode = static_cast<int32>(GUS->GetFullscreenMode());
		CurrentSettings.bVSync = GUS->IsVSyncEnabled();
		CurrentSettings.FrameRateLimit = GUS->GetFrameRateLimit();
		CurrentSettings.TextureQuality = GUS->GetTextureQuality();
		CurrentSettings.ShadowQuality = GUS->GetShadowQuality();
		CurrentSettings.GlobalIlluminationQuality = GUS->GetGlobalIlluminationQuality();
		CurrentSettings.ReflectionQuality = GUS->GetReflectionQuality();
		CurrentSettings.EffectsQuality = GUS->GetVisualEffectQuality();
		CurrentSettings.PostProcessQuality = GUS->GetPostProcessingQuality();
	}
	if (IConsoleVariable* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
	{
		CurrentSettings.ScreenPercentage = SP->GetFloat();
	}
	if (IConsoleVariable* AA = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod")))
	{
		const int32 Val = AA->GetInt();
		CurrentSettings.Upscaler = Val == 0 ? ESDKUpscalerMode::Native
			: (Val == 1 ? ESDKUpscalerMode::FXAA
			: (Val == 2 ? ESDKUpscalerMode::TAA : ESDKUpscalerMode::TSR));
	}
}

void USDKGraphicsSettingsSubsystem::ApplyCVars(const FSDKGraphicsSettingsSnapshot& S)
{
	auto SetIntCVar = [](const TCHAR* Name, int32 Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByConsole);
		}
	};
	auto SetFloatCVar = [](const TCHAR* Name, float Value)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Var->Set(Value, ECVF_SetByConsole);
		}
	};

	const int32 AAMethod = (S.Upscaler == ESDKUpscalerMode::Native) ? 0
		: (S.Upscaler == ESDKUpscalerMode::FXAA ? 1
		: (S.Upscaler == ESDKUpscalerMode::TAA ? 2 : 4));
	const float EffectiveSP = (S.Upscaler == ESDKUpscalerMode::Native || S.Upscaler == ESDKUpscalerMode::DLAA)
		? 100.0f
		: FMath::Clamp(S.ScreenPercentage, 50.0f, 100.0f);

	SetIntCVar(TEXT("r.AntiAliasingMethod"), AAMethod);
	SetFloatCVar(TEXT("r.ScreenPercentage"), EffectiveSP);
	SetIntCVar(TEXT("r.DynamicRes.OperationMode"), S.bDynamicResolution ? 1 : 0);
	SetIntCVar(TEXT("r.AmbientOcclusionLevels"), FMath::Clamp(S.AmbientOcclusionLevels, 0, 3));
	SetIntCVar(TEXT("r.VolumetricFog"), S.VolumetricFogQuality > 0 ? 1 : 0);
	SetIntCVar(TEXT("r.DynamicGlobalIlluminationMethod"), S.GlobalIlluminationQuality > 0 ? 1 : 0);
	SetIntCVar(TEXT("r.ReflectionMethod"), S.ReflectionQuality >= 2 ? 1 : 2);
}

bool USDKGraphicsSettingsSubsystem::ApplySettingsSnapshot(
	const FSDKGraphicsSettingsSnapshot& NewSettings,
	bool bSaveToDisk,
	bool& bOutRestartRequired,
	FString& OutStatusMessage)
{
	FSDKGraphicsSettingsSnapshot Sanitized = NewSettings;
	bOutRestartRequired = false;

	// Validate upscaler & FG hardware/plugin gating
	for (const FSDKUpscalerCapability& Cap : QueryUpscalerCapabilities())
	{
		if (Cap.Mode == Sanitized.Upscaler && !Cap.bSupported)
		{
			OutStatusMessage = FString::Printf(TEXT("Rejected unsupported upscaler: %s"), *Cap.StatusReason);
			Sanitized.Upscaler = ESDKUpscalerMode::TSR;
		}
	}

	if (Sanitized.bFrameGeneration)
	{
		FString FGReason;
		if (!IsFrameGenerationSupported(FGReason))
		{
			Sanitized.bFrameGeneration = false;
			OutStatusMessage = FGReason;
		}
	}

	if (Sanitized.bRayTracing)
	{
		FString RTReason;
		if (!IsHardwareRayTracingSupported(RTReason))
		{
			Sanitized.bRayTracing = false;
			OutStatusMessage = RTReason;
		}
	}

	PreviousSnapshot = CurrentSettings;
	bHasPreviousSnapshot = true;

	if (UGameUserSettings* GUS = UGameUserSettings::GetGameUserSettings())
	{
		GUS->SetScreenResolution(Sanitized.Resolution);
		const EWindowMode::Type WMode = Sanitized.WindowMode == 0 ? EWindowMode::Fullscreen
			: (Sanitized.WindowMode == 2 ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
		GUS->SetFullscreenMode(WMode);
		GUS->SetVSyncEnabled(Sanitized.bVSync);
		GUS->SetFrameRateLimit(Sanitized.FrameRateLimit);
		GUS->SetTextureQuality(FMath::Clamp(Sanitized.TextureQuality, 0, 3));
		GUS->SetShadowQuality(FMath::Clamp(Sanitized.ShadowQuality, 0, 3));
		GUS->SetGlobalIlluminationQuality(FMath::Clamp(Sanitized.GlobalIlluminationQuality, 0, 3));
		GUS->SetReflectionQuality(FMath::Clamp(Sanitized.ReflectionQuality, 0, 3));
		GUS->SetVisualEffectQuality(FMath::Clamp(Sanitized.EffectsQuality, 0, 3));
		GUS->SetPostProcessingQuality(FMath::Clamp(Sanitized.PostProcessQuality, 0, 3));
		GUS->ApplySettings(false);
		if (bSaveToDisk)
		{
			GUS->SaveSettings();
		}
	}

	ApplyCVars(Sanitized);
	CurrentSettings = Sanitized;
	if (OutStatusMessage.IsEmpty())
	{
		OutStatusMessage = bSaveToDisk
			? TEXT("Applied and persisted graphics settings.")
			: TEXT("Applied graphics settings.");
	}
	UE_LOG(LogSDKVisualCore, Display,
		TEXT("GRAPHICS_SETTINGS_APPLIED preset=%d upscaler=%d res=%dx%d sp=%.0f vsync=%d saved=%d"),
		static_cast<int32>(CurrentSettings.Preset),
		static_cast<int32>(CurrentSettings.Upscaler),
		CurrentSettings.Resolution.X,
		CurrentSettings.Resolution.Y,
		CurrentSettings.ScreenPercentage,
		CurrentSettings.bVSync ? 1 : 0,
		bSaveToDisk ? 1 : 0);
	return true;
}

bool USDKGraphicsSettingsSubsystem::RevertSettings()
{
	if (!bHasPreviousSnapshot)
	{
		return false;
	}
	bool bRestart = false;
	FString Msg;
	return ApplySettingsSnapshot(PreviousSnapshot, true, bRestart, Msg);
}

FSDKGraphicsSettingsSnapshot USDKGraphicsSettingsSubsystem::ResetToDefaults(bool bSaveToDisk)
{
	if (UGameUserSettings* GUS = UGameUserSettings::GetGameUserSettings())
	{
		GUS->SetToDefaults();
		GUS->ApplySettings(false);
		if (bSaveToDisk)
		{
			GUS->SaveSettings();
		}
	}
	FSDKGraphicsSettingsSnapshot Def = BuildPresetSnapshot(ESDKRenderingPreset::Balanced);
	bool bRestart = false;
	FString Msg;
	ApplySettingsSnapshot(Def, bSaveToDisk, bRestart, Msg);
	return CurrentSettings;
}
