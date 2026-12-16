#include "RealismHUD.h"
#include "IndustrialRealism.h"
#include "RealismHUDWidget.h"
#include "RealismPlayerState.h"
#include "SDKGraphicsSettingsWidget.h"
#include "Blueprint/UserWidget.h"
#include "GameFramework/PlayerController.h"

ARealismHUD::ARealismHUD()
{
	PrimaryActorTick.bCanEverTick = true;
}

void ARealismHUD::BeginPlay()
{
	Super::BeginPlay();

	if (APlayerController* PC = GetOwningPlayerController())
	{
		ActiveHUDWidget = CreateWidget<URealismHUDWidget>(PC, URealismHUDWidget::StaticClass());
		if (ActiveHUDWidget)
		{
			ActiveHUDWidget->AddToViewport(10);
			UE_LOG(LogIndustrialRealism, Display, TEXT("REALISM_HUD_CREATED"));
		}
		GraphicsSettingsWidget = CreateWidget<USDKGraphicsSettingsWidget>(PC, USDKGraphicsSettingsWidget::StaticClass());
		if (GraphicsSettingsWidget)
		{
			GraphicsSettingsWidget->AddToViewport(25);
			GraphicsSettingsWidget->SetVisibility(ESlateVisibility::Collapsed);
			UE_LOG(LogIndustrialRealism, Display, TEXT("SDK_GRAPHICS_SETTINGS_WIDGET_READY"));
		}
	}
	RefreshHUD();
}

void ARealismHUD::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetOwningPlayerController();
	ARealismPlayerState* PS = PC ? PC->GetPlayerState<ARealismPlayerState>() : nullptr;
	if (PS)
	{
		if (!bDelegateBound)
		{
			PS->OnStateChanged.AddDynamic(this, &ARealismHUD::HandleStateChanged);
			bDelegateBound = true;
		}
		if (ActiveHUDWidget)
		{
			ActiveHUDWidget->UpdateFromState(PS);
		}
	}
}

void ARealismHUD::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bDelegateBound)
	{
		if (APlayerController* PC = GetOwningPlayerController())
		{
			if (ARealismPlayerState* PS = PC->GetPlayerState<ARealismPlayerState>())
			{
				PS->OnStateChanged.RemoveDynamic(this, &ARealismHUD::HandleStateChanged);
			}
		}
		bDelegateBound = false;
	}
	Super::EndPlay(EndPlayReason);
}

void ARealismHUD::ToggleGraphicsSettingsMenu()
{
	APlayerController* PC = GetOwningPlayerController();
	if (!PC || !GraphicsSettingsWidget)
	{
		return;
	}
	GraphicsSettingsWidget->ToggleMenuVisibility();
	bGraphicsMenuOpen = (GraphicsSettingsWidget->GetVisibility() == ESlateVisibility::Visible);
	PC->SetShowMouseCursor(bGraphicsMenuOpen);
	if (bGraphicsMenuOpen)
	{
		FInputModeGameAndUI Mode;
		Mode.SetWidgetToFocus(GraphicsSettingsWidget->TakeWidget());
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
	}
	else
	{
		PC->SetInputMode(FInputModeGameOnly());
	}
	UE_LOG(LogIndustrialRealism, Display, TEXT("GRAPHICS_UI_TOGGLED open=%s"), bGraphicsMenuOpen ? TEXT("true") : TEXT("false"));
}

void ARealismHUD::HandleStateChanged()
{
	RefreshHUD();
}

void ARealismHUD::RefreshHUD()
{
	APlayerController* PC = GetOwningPlayerController();
	ARealismPlayerState* PS = PC ? PC->GetPlayerState<ARealismPlayerState>() : nullptr;
	if (ActiveHUDWidget && PS)
	{
		ActiveHUDWidget->UpdateFromState(PS);
	}
}
