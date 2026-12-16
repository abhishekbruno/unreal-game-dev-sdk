#include "RealismHUDWidget.h"
#include "RealismPlayerState.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "HAL/PlatformMemory.h"
#include "Misc/App.h"
#include "RHI.h"

void URealismHUDWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	BuildWidgetLayout();
}

void URealismHUDWidget::BuildWidgetLayout()
{
	if (!WidgetTree)
	{
		return;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("HUDRoot"));
	WidgetTree->RootWidget = Root;

	auto MakeText = [&](const TCHAR* Name, const TCHAR* Text, int32 Size, FLinearColor Color) -> UTextBlock*
	{
		UTextBlock* TB = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
		TB->SetText(FText::FromString(Text));
		TB->SetColorAndOpacity(FSlateColor(Color));
		FSlateFontInfo Font = TB->GetFont();
		Font.Size = Size;
		TB->SetFont(Font);
		return TB;
	};

	// Top-left tactical telemetry card
	UBorder* TopLeft = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("TopLeftCard"));
	TopLeft->SetBrushColor(FLinearColor(0.03f, 0.045f, 0.06f, 0.78f));
	TopLeft->SetPadding(FMargin(14.0f, 10.0f));
	UVerticalBox* VBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("TopLeftVBox"));
	TopLeft->AddChild(VBox);

	HeaderText = MakeText(TEXT("HeaderTxt"), TEXT("INDUSTRIAL REALISM // SECTOR 04"), 15, FLinearColor(0.95f, 0.72f, 0.28f));
	ZoneText = MakeText(TEXT("ZoneTxt"), TEXT("Sector: Exterior Loading Yard"), 13, FLinearColor(0.80f, 0.90f, 0.98f));
	ObjectiveText = MakeText(TEXT("ObjTxt"), TEXT("Objective: Locate 4 Diagnostic Power Cores"), 12, FLinearColor(0.92f, 0.94f, 0.96f));
	ProgressText = MakeText(TEXT("ProgTxt"), TEXT("Cores: 0 / 4   |   Time: 00:00"), 12, FLinearColor(0.65f, 0.92f, 0.75f));
	TelemetryText = MakeText(TEXT("PerfTxt"), TEXT("FPS: --   |   GPU: -- ms   |   [F10] Graphics UI"), 11, FLinearColor(0.68f, 0.75f, 0.82f));

	for (UTextBlock* Line : { HeaderText.Get(), ZoneText.Get(), ObjectiveText.Get(), ProgressText.Get(), TelemetryText.Get() })
	{
		if (UVerticalBoxSlot* VS = VBox->AddChildToVerticalBox(Line))
		{
			VS->SetPadding(FMargin(0.0f, 2.0f));
		}
	}

	if (UCanvasPanelSlot* TLSlot = Root->AddChildToCanvas(TopLeft))
	{
		TLSlot->SetPosition(FVector2D(24.0f, 20.0f));
		TLSlot->SetAutoSize(true);
	}

	// Bottom-center interaction prompt
	PromptPanel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("PromptPanel"));
	PromptPanel->SetBrushColor(FLinearColor(0.04f, 0.07f, 0.10f, 0.86f));
	PromptPanel->SetPadding(FMargin(16.0f, 8.0f));
	PromptText = MakeText(TEXT("PromptTxt"), TEXT(""), 14, FLinearColor(0.96f, 0.88f, 0.45f));
	PromptPanel->AddChild(PromptText);
	PromptPanel->SetVisibility(ESlateVisibility::Collapsed);

	if (UCanvasPanelSlot* PSlot = Root->AddChildToCanvas(PromptPanel))
	{
		PSlot->SetAnchors(FAnchors(0.5f, 1.0f, 0.5f, 1.0f));
		PSlot->SetAlignment(FVector2D(0.5f, 1.0f));
		PSlot->SetPosition(FVector2D(0.0f, -68.0f));
		PSlot->SetAutoSize(true);
	}

	// Bottom-left control strip
	UBorder* Controls = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("ControlsStrip"));
	Controls->SetBrushColor(FLinearColor(0.02f, 0.03f, 0.04f, 0.68f));
	Controls->SetPadding(FMargin(10.0f, 6.0f));
	Controls->AddChild(MakeText(TEXT("CtrlTxt"), TEXT("[WASD] Move   [E] Interact   [F10] Graphics Settings   [F9] Run GPU Benchmark   [R] Restart"), 11, FLinearColor(0.78f, 0.82f, 0.86f)));
	if (UCanvasPanelSlot* CSlot = Root->AddChildToCanvas(Controls))
	{
		CSlot->SetAnchors(FAnchors(0.5f, 1.0f, 0.5f, 1.0f));
		CSlot->SetAlignment(FVector2D(0.5f, 1.0f));
		CSlot->SetPosition(FVector2D(0.0f, -20.0f));
		CSlot->SetAutoSize(true);
	}

	// Victory modal banner
	VictoryOverlay = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("VictoryOverlay"));
	VictoryOverlay->SetBrushColor(FLinearColor(0.03f, 0.12f, 0.07f, 0.90f));
	VictoryOverlay->SetPadding(FMargin(28.0f, 20.0f));
	VictorySummaryText = MakeText(TEXT("VictoryTxt"), TEXT("FACILITY STABILIZED — ALL SYSTEMS NOMINAL\nPress [R] to Reset Simulation"), 16, FLinearColor(0.85f, 0.98f, 0.88f));
	VictoryOverlay->AddChild(VictorySummaryText);
	VictoryOverlay->SetVisibility(ESlateVisibility::Collapsed);

	if (UCanvasPanelSlot* VSlot = Root->AddChildToCanvas(VictoryOverlay))
	{
		VSlot->SetAnchors(FAnchors(0.5f, 0.35f, 0.5f, 0.35f));
		VSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		VSlot->SetAutoSize(true);
	}
}

void URealismHUDWidget::UpdateFromState(const ARealismPlayerState* State)
{
	if (!State)
	{
		return;
	}

	if (ZoneText)
	{
		ZoneText->SetText(FText::FromString(FString::Printf(TEXT("Sector: %s"), *State->CurrentZoneName)));
	}
	if (ObjectiveText)
	{
		ObjectiveText->SetText(FText::FromString(FString::Printf(TEXT("Objective: %s"), *State->ObjectiveSummary)));
	}
	if (ProgressText)
	{
		const int32 TotalSec = FMath::FloorToInt(State->ElapsedSeconds);
		ProgressText->SetText(FText::FromString(FString::Printf(
			TEXT("Cores: %d / %d   |   Doors: %d   |   Time: %02d:%02d"),
			State->CollectedCores, State->TotalCores, State->DoorsOpened, TotalSec / 60, TotalSec % 60)));
	}
	if (TelemetryText)
	{
		const float DeltaSec = FMath::Max(0.0001f, static_cast<float>(FApp::GetDeltaTime()));
		const float FPS = 1.0f / DeltaSec;
		const float GpuMs = static_cast<float>(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
		TelemetryText->SetText(FText::FromString(FString::Printf(
			TEXT("Native FPS: %.1f   |   GPU Frame: %.2f ms   |   [F10] Graphics UI"),
			FPS, GpuMs)));
	}
	if (PromptPanel && PromptText)
	{
		if (State->InteractionPrompt.IsEmpty())
		{
			PromptPanel->SetVisibility(ESlateVisibility::Collapsed);
		}
		else
		{
			PromptText->SetText(FText::FromString(State->InteractionPrompt));
			PromptPanel->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		}
	}
	if (VictoryOverlay && VictorySummaryText)
	{
		if (State->bVictoryAchieved)
		{
			const int32 TotalSec = FMath::FloorToInt(State->ElapsedSeconds);
			VictorySummaryText->SetText(FText::FromString(FString::Printf(
				TEXT("FACILITY STABILIZED — TELEMETRY VERIFIED\nCores Installed: %d/%d   |   Elapsed: %02d:%02d\nPress [R] to Reset Facility"),
				State->CollectedCores, State->TotalCores, TotalSec / 60, TotalSec % 60)));
			VictoryOverlay->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		}
		else
		{
			VictoryOverlay->SetVisibility(ESlateVisibility::Collapsed);
		}
	}
}
