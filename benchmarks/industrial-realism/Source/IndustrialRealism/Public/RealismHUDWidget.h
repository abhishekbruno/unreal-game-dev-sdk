#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "RealismHUDWidget.generated.h"

class ARealismPlayerState;
class UBorder;
class UTextBlock;

UCLASS(Blueprintable, BlueprintType)
class INDUSTRIALREALISM_API URealismHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "IndustrialRealism|UI")
	void UpdateFromState(const ARealismPlayerState* State);

protected:
	virtual void NativeOnInitialized() override;

private:
	void BuildWidgetLayout();

	UPROPERTY() TObjectPtr<UTextBlock> HeaderText;
	UPROPERTY() TObjectPtr<UTextBlock> ZoneText;
	UPROPERTY() TObjectPtr<UTextBlock> ObjectiveText;
	UPROPERTY() TObjectPtr<UTextBlock> ProgressText;
	UPROPERTY() TObjectPtr<UTextBlock> TelemetryText;
	UPROPERTY() TObjectPtr<UTextBlock> PromptText;
	UPROPERTY() TObjectPtr<UBorder> PromptPanel;
	UPROPERTY() TObjectPtr<UBorder> VictoryOverlay;
	UPROPERTY() TObjectPtr<UTextBlock> VictorySummaryText;
};
