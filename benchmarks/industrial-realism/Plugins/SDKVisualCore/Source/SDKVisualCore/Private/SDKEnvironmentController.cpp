#include "SDKEnvironmentController.h"
#include "SDKVisualCore.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LocalFogVolumeComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/LocalFogVolume.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "EngineUtils.h"

ASDKEnvironmentController::ASDKEnvironmentController()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
}

void ASDKEnvironmentController::BeginPlay()
{
	Super::BeginPlay();
	FString Summary;
	ApplyEnvironmentPreset(TimeOfDayHours, WeatherState, Summary);
}

bool ASDKEnvironmentController::ApplyEnvironmentPreset(float InTimeHours, ESDKWeatherState InWeather, FString& OutSummary)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		OutSummary = TEXT("No active UWorld");
		return false;
	}

	TimeOfDayHours = FMath::Fmod(FMath::Max(0.0f, InTimeHours), 24.0f);
	WeatherState = InWeather;

	// Astronomical solar elevation approximation: 12:00h = peak 64 deg, 6:00/18:00 = horizon
	const float HourAngleRad = FMath::DegreesToRadians((TimeOfDayHours - 12.0f) * 15.0f);
	float ElevationDeg = 64.0f * FMath::Cos(HourAngleRad);
	float PitchDeg = -FMath::Max(ElevationDeg, 18.0f);
	if (ElevationDeg < 0.0f)
	{
		// Night moonlight angle
		PitchDeg = -34.0f;
	}

	// Physical Kelvin and weather modifiers
	float TempKelvin = (ElevationDeg > 15.0f) ? 5600.0f
		: (ElevationDeg > 0.0f ? 3650.0f : 6800.0f);
	float BaseLux = (ElevationDeg > 15.0f) ? 8.0f
		: (ElevationDeg > 0.0f ? 3.8f : 0.95f);

	float FogDensity = 0.005f;
	float FogExtinctionScale = 0.35f;
	float LocalFogExt = 0.22f;
	float ExposureBias = 0.55f;
	float CloudLayerHeight = 5.0f;
	FVector4 Saturation(0.96, 0.97, 0.99, 1.0);
	FVector4 Contrast(1.03, 1.03, 1.04, 1.0);

	switch (WeatherState)
	{
	case ESDKWeatherState::Clear:
		BaseLux *= 1.15f;
		FogDensity = 0.003f;
		LocalFogExt = 0.10f;
		ExposureBias = 0.45f;
		CloudLayerHeight = 3.5f;
		break;
	case ESDKWeatherState::OvercastHaze:
		FogDensity = 0.005f;
		LocalFogExt = 0.22f;
		ExposureBias = 0.55f;
		CloudLayerHeight = 5.5f;
		break;
	case ESDKWeatherState::RainStorm:
		BaseLux *= 0.48f;
		TempKelvin = FMath::Max(TempKelvin, 6200.0f);
		FogDensity = 0.011f;
		FogExtinctionScale = 0.65f;
		LocalFogExt = 0.42f;
		ExposureBias = 0.28f;
		CloudLayerHeight = 7.5f;
		Saturation = FVector4(0.88, 0.91, 0.96, 1.0);
		Contrast = FVector4(1.06, 1.06, 1.07, 1.0);
		break;
	case ESDKWeatherState::NightShift:
		PitchDeg = -34.0f;
		TempKelvin = 6800.0f;
		BaseLux = 0.90f;
		FogDensity = 0.006f;
		LocalFogExt = 0.30f;
		ExposureBias = 0.20f;
		break;
	}

	int32 UpdatedLights = 0;
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		if (UDirectionalLightComponent* Dir = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			Dir->SetWorldRotation(FRotator(PitchDeg, SolarAzimuthDegrees, 0.0f));
			Dir->SetUseTemperature(true);
			Dir->SetTemperature(TempKelvin);
			Dir->SetIntensity(BaseLux);
			++UpdatedLights;
		}
	}

	for (TActorIterator<ASkyLight> It(World); It; ++It)
	{
		if (USkyLightComponent* Sky = It->GetLightComponent())
		{
			Sky->RecaptureSky();
		}
	}

	int32 UpdatedFog = 0;
	for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
	{
		if (UExponentialHeightFogComponent* Fog = It->GetComponent())
		{
			Fog->SetFogDensity(FogDensity);
			Fog->SetVolumetricFogExtinctionScale(FogExtinctionScale);
			++UpdatedFog;
		}
	}

	int32 UpdatedLocalFog = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (ULocalFogVolumeComponent* LF = It->FindComponentByClass<ULocalFogVolumeComponent>())
		{
			LF->SetRadialFogExtinction(LocalFogExt);
			++UpdatedLocalFog;
		}
		if (UVolumetricCloudComponent* Cloud = It->FindComponentByClass<UVolumetricCloudComponent>())
		{
			Cloud->LayerHeight = CloudLayerHeight;
		}
	}

	if (bDrivePostProcessColorGrading)
	{
		for (TActorIterator<APostProcessVolume> It(World); It; ++It)
		{
			It->Settings.bOverride_AutoExposureBias = true;
			It->Settings.AutoExposureBias = ExposureBias;
			It->Settings.bOverride_ColorSaturation = true;
			It->Settings.ColorSaturation = Saturation;
			It->Settings.bOverride_ColorContrast = true;
			It->Settings.ColorContrast = Contrast;
			It->Settings.bOverride_WhiteTemp = true;
			It->Settings.WhiteTemp = FMath::Clamp(TempKelvin, 4500.0f, 6800.0f);
		}
	}

	OutSummary = FString::Printf(
		TEXT("time=%.2fh pitch=%.1f kelvin=%.0fK lux=%.2f fog=%.4f lights=%d fog_vols=%d"),
		TimeOfDayHours, PitchDeg, TempKelvin, BaseLux, FogDensity, UpdatedLights, UpdatedLocalFog);
	UE_LOG(LogSDKVisualCore, Display, TEXT("ENV_CONTROLLER_APPLIED %s"), *OutSummary);
	return true;
}
