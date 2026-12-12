#include "Blueprint/UserWidget.h"
#include "Components/ActorComponent.h"
#include "Components/TextBlock.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"
#include "UObject/StructOnScope.h"

DEFINE_LOG_CATEGORY_STATIC(LogSDKPickupHUD, Log, All);

class FSDKPickupHUDModule final : public IModuleInterface
{
    FTSTicker::FDelegateHandle TickHandle;
    TWeakObjectPtr<UWorld> ActiveWorld;
    TWeakObjectPtr<UUserWidget> Hud;
    int32 LastCollected = INDEX_NONE;
    TWeakObjectPtr<UActorComponent> HealthComponent;
    float LastHealth = -1.0f;
    double NextHazardDamage = 0.0;

    void UpdateHealth(UWorld* World, APawn* Pawn, AActor* Hazard)
    {
        if (!Pawn || !Hud.IsValid())
        {
            return;
        }
        if (!HealthComponent.IsValid() || HealthComponent->GetOwner() != Pawn)
        {
            UClass* HealthClass = LoadClass<UActorComponent>(nullptr,
                TEXT("/Game/SDKVerticalSlice/Blueprints/AC_Health.AC_Health_C"));
            if (!HealthClass)
            {
                return;
            }
            UActorComponent* Component = Pawn->FindComponentByClass(HealthClass);
            if (!Component)
            {
                Component = NewObject<UActorComponent>(Pawn, HealthClass);
                Pawn->AddInstanceComponent(Component);
                Component->RegisterComponent();
            }
            HealthComponent = Component;
            LastHealth = -1.0f;
            NextHazardDamage = World->GetTimeSeconds() + 0.75;
        }
        UActorComponent* Health = HealthComponent.Get();
        const FNumericProperty* Current = FindFProperty<FNumericProperty>(Health->GetClass(), TEXT("CurrentHealth"));
        const FNumericProperty* Max = FindFProperty<FNumericProperty>(Health->GetClass(), TEXT("MaxHealth"));
        if (!Current || !Max || !Current->IsFloatingPoint() || !Max->IsFloatingPoint())
        {
            return;
        }
        auto Read = [Health](const FNumericProperty* Property)
        {
            return static_cast<float>(Property->GetFloatingPointPropertyValue(
                Property->ContainerPtrToValuePtr<void>(Health)));
        };
        const double Now = World->GetTimeSeconds();
        FVector Feet = Pawn->GetActorLocation();
        Feet.Z -= Pawn->GetSimpleCollisionHalfHeight();
        const bool bOnHazard = Hazard &&
            Hazard->GetComponentsBoundingBox().ExpandBy(FVector(0.0, 0.0, 30.0)).IsInsideOrOn(Feet);
        if (!bOnHazard)
        {
            NextHazardDamage = Now + 0.75;
        }
        else if (Now >= NextHazardDamage && Read(Current) > 0.0f)
        {
            NextHazardDamage = Now + 0.75;
            UFunction* ApplyDamage = Health->FindFunction(TEXT("ApplyDamage"));
            const FNumericProperty* Amount = ApplyDamage
                ? FindFProperty<FNumericProperty>(ApplyDamage, TEXT("Amount")) : nullptr;
            if (Amount && Amount->IsFloatingPoint())
            {
                FStructOnScope Parameters(ApplyDamage);
                Amount->SetFloatingPointPropertyValue(
                    Amount->ContainerPtrToValuePtr<void>(Parameters.GetStructMemory()), 35.0);
                Health->ProcessEvent(ApplyDamage, Parameters.GetStructMemory());
            }
        }
        const float Value = Read(Current);
        if (Value != LastHealth)
        {
            if (UTextBlock* Text = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("HealthText"))))
            {
                Text->SetText(FText::FromString(FString::Printf(TEXT("HP: %.0f / %.0f"), Value, Read(Max))));
                LastHealth = Value;
                if (Value == 0.0f)
                {
                    if (UTextBlock* State = Cast<UTextBlock>(Hud->GetWidgetFromName(TEXT("StateText"))))
                    {
                        State->SetText(FText::FromString(TEXT("STATE: LOST")));
                    }
                }
                UE_LOG(LogSDKPickupHUD, Display, TEXT("SDK_HEALTH_HUD health=%.0f text=%s"),
                    Value, *Text->GetText().ToString());
            }
        }
    }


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
            HealthComponent.Reset();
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
        AActor* Hazard = nullptr;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
#if WITH_EDITOR
            if (It->GetActorLabel() == TEXT("Sentinel_HazardZone"))
            {
                Hazard = *It;
            }
#endif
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
        UpdateHealth(World, Controller->GetPawn(), Hazard);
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
