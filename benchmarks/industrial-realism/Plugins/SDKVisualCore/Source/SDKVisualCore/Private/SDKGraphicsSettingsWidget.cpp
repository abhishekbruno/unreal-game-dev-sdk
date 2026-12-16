#include "SDKGraphicsSettingsWidget.h"
#include "SDKVisualCore.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Widgets/Layout/Anchors.h"

namespace
{
	const TCHAR* PresetName(ESDKRenderingPreset P)
	{
		switch (P)
		{
		case ESDKRenderingPreset::Eco: return TEXT("Eco");
		case ESDKRenderingPreset::Performance: return TEXT("Performance");
		case ESDKRenderingPreset::Balanced: return TEXT("Balanced");
		case ESDKRenderingPreset::Quality: return TEXT("Quality");
		case ESDKRenderingPreset::Ultra: return TEXT("Ultra");
		case ESDKRenderingPreset::Cinematic: return TEXT("Cinematic");
		case ESDKRenderingPreset::Adaptive: return TEXT("Adaptive");
		default: return TEXT("Custom");
		}
	}

	const TCHAR* UpscalerName(ESDKUpscalerMode M)
	{
		switch (M)
		{
		case ESDKUpscalerMode::Native: return TEXT("Native (100%)");
		case ESDKUpscalerMode::FXAA: return TEXT("FXAA");
		case ESDKUpscalerMode::TAA: return TEXT("TAA");
		case ESDKUpscalerMode::TSR: return TEXT("Unreal TSR");
		case ESDKUpscalerMode::DLSS: return TEXT("NVIDIA DLSS");
		case ESDKUpscalerMode::DLAA: return TEXT("NVIDIA DLAA");
		case ESDKUpscalerMode::FSR: return TEXT("AMD FSR");
		case ESDKUpscalerMode::XeSS: return TEXT("Intel XeSS");
		default: return TEXT("TSR");
		}
	}
}

void USDKGraphicsSettingsWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildSettingsTree();
	}
	RefreshFromSubsystem();
}

void USDKGraphicsSettingsWidget::NativeDestruct()
{
	Super::NativeDestruct();
}

void USDKGraphicsSettingsWidget::BuildSettingsTree()
{
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("SettingsCanvas"));
	WidgetTree->RootWidget = Root;

	UBorder* Frame = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("SettingsFrame"));
	Frame->SetBrushColor(FLinearColor(0.03f, 0.04f, 0.06f, 0.94f));
	Frame->SetPadding(FMargin(24.0f, 20.0f));
	if (UCanvasPanelSlot* CSlot = Root->AddChildToCanvas(Frame))
	{
		CSlot->SetAnchors(FAnchors(0.5f, 0.5f, 0.5f, 0.5f));
		CSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		CSlot->SetAutoSize(true);
	}

	UVerticalBox* VBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("SettingsRows"));
	Frame->SetContent(VBox);

	auto MakeText = [&](const TCHAR* Name, const FString& Text, int32 Size, FLinearColor Color) -> UTextBlock*
	{
		UTextBlock* TB = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
		TB->SetText(FText::FromString(Text));
		TB->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo F = TB->GetFont();
		F.Size = Size;
		TB->SetFont(F);
		return TB;
	};

	VBox->AddChildToVerticalBox(MakeText(TEXT("Title"), TEXT("GRAPHICS & RENDERING SETTINGS [F10]"), 18, FLinearColor(0.3f, 0.85f, 1.0f)));
	HardwareText = MakeText(TEXT("HardwareText"), TEXT("GPU: Detecting..."), 11, FLinearColor(0.72f, 0.78f, 0.84f));
	VBox->AddChildToVerticalBox(HardwareText);

	auto AddButtonRow = [&](const TCHAR* RowName, const TCHAR* Label, TObjectPtr<UButton>& OutBtn, TObjectPtr<UTextBlock>& OutVal)
	{
		UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), RowName);
		UTextBlock* Lbl = MakeText(*FString::Printf(TEXT("%s_Lbl"), RowName), Label, 13, FLinearColor(0.9f, 0.92f, 0.95f));
		if (UHorizontalBoxSlot* S1 = Row->AddChildToHorizontalBox(Lbl))
		{
			S1->SetPadding(FMargin(0.0f, 6.0f, 18.0f, 6.0f));
		}
		OutBtn = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), *FString::Printf(TEXT("%s_Btn"), RowName));
		OutBtn->SetBackgroundColor(FLinearColor(0.14f, 0.22f, 0.30f, 1.0f));
		OutVal = MakeText(*FString::Printf(TEXT("%s_Val"), RowName), TEXT("..."), 13, FLinearColor::White);
		OutBtn->AddChild(OutVal);
		if (UHorizontalBoxSlot* S2 = Row->AddChildToHorizontalBox(OutBtn))
		{
			S2->SetPadding(FMargin(0.0f, 4.0f));
		}
		if (UVerticalBoxSlot* VS = VBox->AddChildToVerticalBox(Row))
		{
			VS->SetPadding(FMargin(0.0f, 4.0f));
		}
	};

	AddButtonRow(TEXT("RowPreset"), TEXT("Quality Preset"), PresetBtn, PresetValueText);
	AddButtonRow(TEXT("RowRes"), TEXT("Resolution"), ResolutionBtn, ResolutionValueText);
	AddButtonRow(TEXT("RowUpscaler"), TEXT("Upscaling / AA"), UpscalerBtn, UpscalerValueText);
	AddButtonRow(TEXT("RowVSync"), TEXT("VSync"), VSyncBtn, VSyncValueText);
	AddButtonRow(TEXT("RowDynRes"), TEXT("Dynamic Resolution"), DynResBtn, DynResValueText);
	AddButtonRow(TEXT("RowFG"), TEXT("Frame Generation"), FrameGenBtn, FrameGenStatusText);
	FrameGenBtn->SetIsEnabled(false);

	StatusMessageText = MakeText(TEXT("StatusMsg"), TEXT("Ready"), 12, FLinearColor(0.55f, 0.95f, 0.65f));
	if (UVerticalBoxSlot* SS = VBox->AddChildToVerticalBox(StatusMessageText))
	{
		SS->SetPadding(FMargin(0.0f, 8.0f));
	}

	UHorizontalBox* Actions = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), TEXT("ActionRow"));
	auto AddActionBtn = [&](const TCHAR* Name, const TCHAR* Caption, TObjectPtr<UButton>& OutBtn)
	{
		OutBtn = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
		OutBtn->SetBackgroundColor(FLinearColor(0.16f, 0.32f, 0.44f, 1.0f));
		OutBtn->AddChild(MakeText(*FString::Printf(TEXT("%s_Txt"), Name), Caption, 12, FLinearColor::White));
		if (UHorizontalBoxSlot* HS = Actions->AddChildToHorizontalBox(OutBtn))
		{
			HS->SetPadding(FMargin(0.0f, 0.0f, 8.0f, 0.0f));
		}
	};
	AddActionBtn(TEXT("ApplyBtn"), TEXT("Apply & Save"), ApplyBtn);
	AddActionBtn(TEXT("RevertBtn"), TEXT("Revert"), RevertBtn);
	AddActionBtn(TEXT("ResetBtn"), TEXT("Reset Defaults"), ResetBtn);
	AddActionBtn(TEXT("CloseBtn"), TEXT("Close"), CloseBtn);
	VBox->AddChildToVerticalBox(Actions);

	PresetBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnPresetCycle);
	ResolutionBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnResolutionCycle);
	UpscalerBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnUpscalerCycle);
	VSyncBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnVSyncToggle);
	DynResBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnDynResToggle);
	ApplyBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnApplyClicked);
	RevertBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnRevertClicked);
	ResetBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnResetClicked);
	CloseBtn->OnClicked.AddDynamic(this, &USDKGraphicsSettingsWidget::OnCloseClicked);
}

void USDKGraphicsSettingsWidget::RefreshFromSubsystem()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			PendingSettings = Sub->GetCurrentSettings();
			if (HardwareText)
			{
				HardwareText->SetText(FText::FromString(FString::Printf(TEXT("GPU Adapter: %s"), *Sub->GetGPUAdapterSummary())));
			}
			FString FGReason;
			const bool bFG = Sub->IsFrameGenerationSupported(FGReason);
			if (FrameGenBtn)
			{
				FrameGenBtn->SetIsEnabled(bFG);
			}
			if (FrameGenStatusText)
			{
				FrameGenStatusText->SetText(FText::FromString(bFG ? (PendingSettings.bFrameGeneration ? TEXT("Enabled") : TEXT("Off")) : FGReason));
			}
		}
	}
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::UpdateLabels()
{
	if (PresetValueText)
	{
		PresetValueText->SetText(FText::FromString(FString::Printf(TEXT("%s (%.0f%%)"), PresetName(PendingSettings.Preset), PendingSettings.ScreenPercentage)));
	}
	if (ResolutionValueText)
	{
		ResolutionValueText->SetText(FText::FromString(FString::Printf(TEXT("%dx%d"), PendingSettings.Resolution.X, PendingSettings.Resolution.Y)));
	}
	if (UpscalerValueText)
	{
		UpscalerValueText->SetText(FText::FromString(UpscalerName(PendingSettings.Upscaler)));
	}
	if (VSyncValueText)
	{
		VSyncValueText->SetText(FText::FromString(PendingSettings.bVSync ? TEXT("On") : TEXT("Off")));
	}
	if (DynResValueText)
	{
		DynResValueText->SetText(FText::FromString(PendingSettings.bDynamicResolution ? TEXT("On") : TEXT("Off")));
	}
}

void USDKGraphicsSettingsWidget::ToggleMenuVisibility()
{
	const bool bOpening = (GetVisibility() != ESlateVisibility::Visible);
	SetVisibility(bOpening ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	if (APlayerController* PC = GetOwningPlayer())
	{
		PC->SetShowMouseCursor(bOpening);
		if (bOpening)
		{
			FInputModeGameAndUI Mode;
			Mode.SetWidgetToFocus(TakeWidget());
			PC->SetInputMode(Mode);
		}
		else
		{
			FInputModeGameOnly Mode;
			PC->SetInputMode(Mode);
		}
	}
}

void USDKGraphicsSettingsWidget::OnPresetCycle()
{
	const int32 NextIdx = (static_cast<int32>(PendingSettings.Preset) + 1) % 7;
	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			PendingSettings = Sub->BuildPresetSnapshot(static_cast<ESDKRenderingPreset>(NextIdx));
		}
	}
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::OnResolutionCycle()
{
	static const FIntPoint ResList[] = { FIntPoint(1280, 720), FIntPoint(1600, 900), FIntPoint(1920, 1080), FIntPoint(2560, 1440) };
	ResolutionIndex = (ResolutionIndex + 1) % 4;
	PendingSettings.Resolution = ResList[ResolutionIndex];
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::OnUpscalerCycle()
{
	static const ESDKUpscalerMode Modes[] = { ESDKUpscalerMode::Native, ESDKUpscalerMode::FXAA, ESDKUpscalerMode::TAA, ESDKUpscalerMode::TSR };
	int32 Found = 0;
	for (int32 i = 0; i < 4; ++i)
	{
		if (Modes[i] == PendingSettings.Upscaler)
		{
			Found = i;
			break;
		}
	}
	PendingSettings.Upscaler = Modes[(Found + 1) % 4];
	PendingSettings.Preset = ESDKRenderingPreset::Custom;
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::OnVSyncToggle()
{
	PendingSettings.bVSync = !PendingSettings.bVSync;
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::OnDynResToggle()
{
	PendingSettings.bDynamicResolution = !PendingSettings.bDynamicResolution;
	UpdateLabels();
}

void USDKGraphicsSettingsWidget::OnApplyClicked()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			bool bRestart = false;
			FString Msg;
			Sub->ApplySettingsSnapshot(PendingSettings, true, bRestart, Msg);
			if (StatusMessageText)
			{
				StatusMessageText->SetText(FText::FromString(Msg));
			}
		}
	}
}

void USDKGraphicsSettingsWidget::OnRevertClicked()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			Sub->RevertSettings();
			RefreshFromSubsystem();
			if (StatusMessageText)
			{
				StatusMessageText->SetText(FText::FromString(TEXT("Reverted to previous settings.")));
			}
		}
	}
}

void USDKGraphicsSettingsWidget::OnResetClicked()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (USDKGraphicsSettingsSubsystem* Sub = GI->GetSubsystem<USDKGraphicsSettingsSubsystem>())
		{
			PendingSettings = Sub->ResetToDefaults(true);
			UpdateLabels();
			if (StatusMessageText)
			{
				StatusMessageText->SetText(FText::FromString(TEXT("Reset to hardware-balanced defaults.")));
			}
		}
	}
}

void USDKGraphicsSettingsWidget::OnCloseClicked()
{
	ToggleMenuVisibility();
}
