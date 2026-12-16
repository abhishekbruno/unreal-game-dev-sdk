#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "RealismHUD.generated.h"

class URealismHUDWidget;
class USDKGraphicsSettingsWidget;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API ARealismHUD : public AHUD
{
	GENERATED_BODY()

public:
	ARealismHUD();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|UI")
	void ToggleGraphicsSettingsMenu();

	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|UI")
	void RefreshHUD();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleStateChanged();

	UPROPERTY()
	TObjectPtr<URealismHUDWidget> ActiveHUDWidget;

	UPROPERTY()
	TObjectPtr<USDKGraphicsSettingsWidget> GraphicsSettingsWidget;

	bool bDelegateBound = false;
	bool bGraphicsMenuOpen = false;
};
