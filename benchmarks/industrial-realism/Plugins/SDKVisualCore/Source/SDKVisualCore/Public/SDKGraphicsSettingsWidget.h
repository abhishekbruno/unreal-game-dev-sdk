#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "SDKGraphicsSettingsSubsystem.h"
#include "SDKGraphicsSettingsWidget.generated.h"

class UButton;
class UTextBlock;

UCLASS(Blueprintable, BlueprintType)
class SDKVISUALCORE_API USDKGraphicsSettingsWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "SDK|GraphicsUI")
	void RefreshFromSubsystem();

	UFUNCTION(BlueprintCallable, Category = "SDK|GraphicsUI")
	void ToggleMenuVisibility();

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeDestruct() override;

private:
	void BuildSettingsTree();
	void UpdateLabels();

	UFUNCTION() void OnPresetCycle();
	UFUNCTION() void OnResolutionCycle();
	UFUNCTION() void OnUpscalerCycle();
	UFUNCTION() void OnVSyncToggle();
	UFUNCTION() void OnDynResToggle();
	UFUNCTION() void OnApplyClicked();
	UFUNCTION() void OnRevertClicked();
	UFUNCTION() void OnResetClicked();
	UFUNCTION() void OnCloseClicked();

	FSDKGraphicsSettingsSnapshot PendingSettings;
	int32 ResolutionIndex = 2;

	UPROPERTY() TObjectPtr<UTextBlock> HardwareText;
	UPROPERTY() TObjectPtr<UTextBlock> PresetValueText;
	UPROPERTY() TObjectPtr<UTextBlock> ResolutionValueText;
	UPROPERTY() TObjectPtr<UTextBlock> UpscalerValueText;
	UPROPERTY() TObjectPtr<UTextBlock> VSyncValueText;
	UPROPERTY() TObjectPtr<UTextBlock> DynResValueText;
	UPROPERTY() TObjectPtr<UTextBlock> FrameGenStatusText;
	UPROPERTY() TObjectPtr<UTextBlock> StatusMessageText;

	UPROPERTY() TObjectPtr<UButton> PresetBtn;
	UPROPERTY() TObjectPtr<UButton> ResolutionBtn;
	UPROPERTY() TObjectPtr<UButton> UpscalerBtn;
	UPROPERTY() TObjectPtr<UButton> VSyncBtn;
	UPROPERTY() TObjectPtr<UButton> DynResBtn;
	UPROPERTY() TObjectPtr<UButton> FrameGenBtn;
	UPROPERTY() TObjectPtr<UButton> ApplyBtn;
	UPROPERTY() TObjectPtr<UButton> RevertBtn;
	UPROPERTY() TObjectPtr<UButton> ResetBtn;
	UPROPERTY() TObjectPtr<UButton> CloseBtn;
};
