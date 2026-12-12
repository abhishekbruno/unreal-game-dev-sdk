#include "Blueprint/UserWidget.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"

DEFINE_LOG_CATEGORY_STATIC(LogSDKPickupHUD, Log, All);

class FSDKPickupHUDModule final : public IModuleInterface
{
    FTSTicker::FDelegateHandle TickHandle;
    TWeakObjectPtr<UWorld> ActiveWorld;
    TWeakObjectPtr<UUserWidget> Hud;
    int32 LastCollected = INDEX_NONE;

    bool Tick(float)
    {
        if (!GEngine)
        {
            return true;
        }

        UWorld* World = nullptr;
        for (const FWorldContext& Context : GEngine->GetWorldContexts())
        {
            UWorld* Candidate = Context.World();
            if (Context.WorldType == EWorldType::PIE && Candidate && Candidate->HasBegunPlay()
                && UWorld::RemovePIEPrefix(Candidate->GetPackage()->GetName())
                    == TEXT("/Game/SDKVerticalSlice/Maps/SentinelArena"))
            {
                World = Candidate;
                break;
            }
        }
        if (ActiveWorld.Get() != World)
        {
            ActiveWorld = World;
            Hud.Reset();
            LastCollected = INDEX_NONE;
        }
        if (!World)
        {
            return true;
        }

        APlayerController* Controller = World->GetFirstPlayerController();
        APlayerState* PlayerState = Controller ? Controller->GetPlayerState<APlayerState>() : nullptr;
        if (!PlayerState || !Controller->IsLocalController())
        {
            return true;
        }
        if (!Hud.IsValid())
        {
            UClass* HudClass = LoadClass<UUserWidget>(nullptr,
                TEXT("/Game/SDKVerticalSlice/UI/WBP_SentinelHUD.WBP_SentinelHUD_C"));
            if (!HudClass)
            {
                return true;
            }
            UUserWidget* Widget = CreateWidget<UUserWidget>(Controller, HudClass);
            if (!Widget || !Cast<UTextBlock>(Widget->GetWidgetFromName(TEXT("CoresText"))))
            {
                return true;
            }
            Widget->AddToViewport();
            Hud = Widget;
            LastCollected = INDEX_NONE;
        }

        int32 Total = 0;
        int32 Collected = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (It->GetClass()->GetFName() != FName(TEXT("BP_EnergyCore_C")))
            {
                continue;
            }
            const FBoolProperty* Flag = FindFProperty<FBoolProperty>(It->GetClass(), TEXT("IsCollected"));
            if (Flag)
            {
                ++Total;
                Collected += Flag->GetPropertyValue_InContainer(*It) ? 1 : 0;
            }
        }
        if (Total != 3 || Collected == LastCollected)
        {
            return true;
        }
        if (UTextBlock* Text = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("CoresText"))))
        {
            PlayerState->SetScore(static_cast<float>(Collected));
            Text->SetText(FText::FromString(FString::Printf(TEXT("Cores: %d / %d"), Collected, Total)));
            LastCollected = Collected;
            UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_SCORE_HUD cores=%d score=%.0f text=%s"),
                Collected, PlayerState->GetScore(), *Text->GetText().ToString());
        }
        return true;
    }

public:
    void StartupModule() override
    {
        TickHandle = FTSTicker::GetCoreTicker().AddTicker(
            FTickerDelegate::CreateRaw(this, &FSDKPickupHUDModule::Tick), 0.05f);
    }

    void ShutdownModule() override
    {
        FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
    }
};

IMPLEMENT_MODULE(FSDKPickupHUDModule, SDKPickupHUD)
