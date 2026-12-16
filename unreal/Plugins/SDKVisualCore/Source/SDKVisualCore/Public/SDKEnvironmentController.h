#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SDKEnvironmentController.generated.h"

UENUM(BlueprintType)
enum class ESDKWeatherState : uint8
{
	Clear,
	OvercastHaze,
	RainStorm,
	NightShift
};

/**
 * Native UE 5.8 atmospheric scattering, day/night solar azimuth/Kelvin,
 * ExponentialHeightFog, LocalFogVolume, VolumetricCloud, and Filmic color-grading controller.
 * Operates with zero paid third-party plugins (Ultra Dynamic Sky / Weather optional).
 */
UCLASS(Blueprintable, BlueprintType)
class SDKVISUALCORE_API ASDKEnvironmentController : public AActor
{
	GENERATED_BODY()

public:
	ASDKEnvironmentController();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Environment", meta = (ClampMin = "0.0", ClampMax = "24.0"))
	float TimeOfDayHours = 15.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Environment")
	float SolarAzimuthDegrees = -35.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Environment")
	ESDKWeatherState WeatherState = ESDKWeatherState::OvercastHaze;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SDK|Environment")
	bool bDrivePostProcessColorGrading = true;

	UFUNCTION(BlueprintCallable, Category = "SDK|Environment")
	bool ApplyEnvironmentPreset(float InTimeHours, ESDKWeatherState InWeather, FString& OutSummary);

protected:
	virtual void BeginPlay() override;
};
