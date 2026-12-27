# Extended guidance: ue-input-system

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Custom Triggers

Subclass `UInputTrigger` and override `UpdateState_Implementation`, returning `ETriggerState::None`, `Ongoing` or `Triggered`.

```cpp
// MyDoubleClickTrigger.h
#pragma once

#include "EnhancedPlayerInput.h"
#include "Engine/World.h"
#include "InputTriggers.h"
#include "MyDoubleClickTrigger.generated.h"

UCLASS(EditInlineNew, meta = (DisplayName = "Double Click"))
class MYGAME_API UMyDoubleClickTrigger : public UInputTrigger
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger Settings")
	float DoubleClickThreshold = 0.3f;

protected:
	virtual ETriggerType GetTriggerType_Implementation() const override { return ETriggerType::Explicit; }

	virtual ETriggerState UpdateState_Implementation(
		const UEnhancedPlayerInput* PlayerInput, FInputActionValue ModifiedValue, float DeltaTime) override
	{
		const bool bActuated = IsActuated(ModifiedValue);
		const float Now = PlayerInput->GetWorld()->GetTimeSeconds();

		ETriggerState Result = ETriggerState::None;
		if (bActuated && !bWasActuated)
		{
			if ((Now - LastPressTime) <= DoubleClickThreshold)
			{
				LastPressTime = 0.f;
				Result = ETriggerState::Triggered;
			}
			else
			{
				LastPressTime = Now;
			}
		}

		bWasActuated = bActuated;
		return Result;
	}

private:
	float LastPressTime = 0.f;
	bool bWasActuated = false;
};
```

`IsActuated(Value)` is `Value.GetMagnitudeSq() >= ActuationThreshold * ActuationThreshold`. For time-based triggers derive from `UInputTriggerTimedBase`, which transitions to `Ongoing` on actuation and gives you `HeldDuration` plus `CalculateHeldDuration(PlayerInput, DeltaTime)` and `bAffectedByTimeDilation`. Override `IsBlocking(const ETriggerState State) const` for blockers and `GetDebugState() const` for the debug HUD. If your trigger keeps state across mapping rebuilds, override `ReceiveTriggerReinstanced_Implementation(const UInputTrigger* OldTrigger)` and call `Super`.

## Custom Modifiers

Subclass `UInputModifier` and override:
```cpp
virtual FInputActionValue ModifyRaw_Implementation(
	const UEnhancedPlayerInput* PlayerInput, FInputActionValue CurrentValue, float DeltaTime) override;
```

The returned value is converted back to the action's `ValueType` before further processing, so you may return any shape internally — `FInputActionValue(CurrentValue.GetValueType(), Vector)` preserves it. Override `GetVisualizationColor_Implementation(FInputActionValue SampleValue, FInputActionValue FinalValue) const` to control the debug overlay colour. Worked example: [references/input-action-reference.md](../references/input-action-reference.md).

## UI Input Mode

Without CommonUI, switch modes on the PlayerController with `SetInputMode(FInputModeUIOnly())`, `SetInputMode(FInputModeGameAndUI())` or `SetInputMode(FInputModeGameOnly())`.

CommonUI routes input through `UCommonActivatableWidget` stacks and removes most manual `SetInputMode` calls. Enhanced Input and Common Input are unified: turn on `UCommonInputSettings::bEnableEnhancedInputSupport` (Project Settings → Game → Common Input; requires a restart) and CommonUI's click and back actions become `UInputAction` assets — `UCommonUIInputData::EnhancedInputClickAction` and `EnhancedInputBackAction` — instead of data-table rows. Widget stacks, activatable widgets and input configs belong to `ue-ui-umg-slate`.

## Debugging

`ShowDebug EnhancedInput` prints the applied mapping contexts, each action's value and trigger state, and each trigger's `GetDebugState()`. `ShowDebug WorldSubsystemInput` does the same for `UEnhancedInputWorldSubsystem`; `ShowDebug InputSettings` dumps the developer settings; `LogWorldSubsystemInput` at `VeryVerbose` logs every key the world subsystem processes.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `UInputTriggerCombo` | No replacement — build the sequence from `UInputTriggerChordAction`, timers, or a state machine | `UE_DEPRECATED(5.8)` in `InputTriggers.h:571` |
| `FInputComboStepData`, `FInputCancelAction` | No replacement | `UE_DEPRECATED(5.8)` in `InputTriggers.h:530,551` |
| `FEnhancedInputKeys::ComboKey` | No replacement | `UE_DEPRECATED(5.8)` in `EnhancedInputModule.h:20` |
| `UInputMappingContext::Mappings` | `DefaultKeyMappings` / `GetMappings()` | `UE_DEPRECATED(5.7)` in `InputMappingContext.h:93` |
| `UEnhancedInputPlatformSettings::LoadInputDataClasses()`, `InputDataClasses` | `GetInputData()` / `ForEachInputData()` | `UE_DEPRECATED(5.7)` in `EnhancedInputPlatformSettings.h:77,88` |
| `UEnhancedPlayerInput::GetAppliedInputContexts()` | `GetAppliedInputContextData()` | `UE_DEPRECATED(5.6)` in `EnhancedPlayerInput.h:175` |
| `FMapPlayerKeyArgs::ProfileId` (`FGameplayTag`), `SetKeyProfile(FGameplayTag)`, `GetCurrentKeyProfile()`, `GetCurrentKeyProfileIdentifier()`, `GetAllSavedKeyProfiles()`, `GetKeyProfileWithIdentifier()`, `ResetKeyProfileToDefault(FGameplayTag)`, `GetProfileIdentifer()` | `ProfileIdString` (`FString`), `SetActiveKeyProfile(FString)`, `GetActiveKeyProfile()`, `GetActiveKeyProfileId()`, `GetAllAvailableKeyProfiles()`, `GetKeyProfileWithId()`, `ResetKeyProfileIdToDefault(FString)`, `GetProfileIdString()` | `UE_DEPRECATED(5.6)` in `UserSettings/EnhancedInputUserSettings.h:86,706,730,722,754,776,673,327` |
| `UPlayerMappableKeySettings::SupportedKeyProfiles` | `SupportedKeyProfileIds` (`TArray<FString>`) | `UE_DEPRECATED(5.6)` in `PlayerMappableKeySettings.h:62` |
| `UEnhancedInputDeveloperSettings::bShouldLogAllWorldSubsystemInputs` | `LogWorldSubsystemInput` at `VeryVerbose` | `UE_DEPRECATED(5.6)` in `EnhancedInputDeveloperSettings.h:150` |
| `UPlayerMappableInputConfig` | `UEnhancedInputUserSettings` | `UE_DEPRECATED(5.3)` in `PlayerMappableInputConfig.h:23` |
| `UInputComponent::BindAxis`, `BindAction(FName, EInputEvent, Object, Func)`, `BindAxisKey`, `BindVectorAxis`, `BindKey`, `BindTouch`, `BindGesture` | `UEnhancedInputComponent::BindAction(UInputAction*, ETriggerEvent, Object, Func)` | `= delete` on `UEnhancedInputComponent`, `EnhancedInputComponent.h:613-634` |

## Common Mistakes

**Adding the mapping context in `SetupPlayerInputComponent`:** that call can run before the controller and local player are resolved. Add contexts in `BeginPlay`, `OnPossess`/`PossessedBy`, or a `PlayerControllerChanged` handler.

**Setting `bIgnoreAllPressedKeysUntilRelease = true` "to be safe":** it is already the default on `FModifyContextOptions`. Only touch it to set `false`.

**Binding `Triggered` for a button press:** `Triggered` fires every active frame. Use `Started` for press-once and `Completed` for release.

**Expecting `Completed` alongside `Ongoing`:** `Completed` is suppressed on any tick where a trigger reports `Ongoing`. Split into two actions with their own triggers.

**No dead zone on sticks:** analog sticks rest at non-zero. Add `Dead Zone (Radial)` to every stick mapping.

**Missing swizzle for WASD:** a keyboard key produces a 1D value on X. Without `Swizzle Input Axis Values (YXZ)` on W and S, forward/back never reaches the Y component of an `Axis2D` action.

**Calling `MapKey`/`UnmapKey` for player rebinding:** those mutate the IMC asset and are editor/config helpers. Use `UEnhancedInputUserSettings::MapPlayerKey` instead, and pass `bNotifyUserSettings = true` when adding contexts you want listed in a rebinding UI.

**Replicating trigger events:** input is client-local. Replicate the result — movement input, ability activation — never the `ETriggerEvent`.

**Legacy binding on a `UEnhancedInputComponent`:** `BindAxis` and the `FName` `BindAction` overloads are `= delete` and fail to compile. Migrate them rather than defining `ENHANCED_INPUT_ALLOW_LEGACY_BINDING=1`.

## Related Skills

- `ue-gameplay-framework` — `APlayerController`, possession, `SetupPlayerInputComponent` lifecycle
- `ue-ui-umg-slate` — CommonUI activatable-widget stacks, input configs, cursor and focus
- `ue-character-movement` — consuming `FInputActionValue` through `AddMovementInput`
- `ue-gameplay-abilities` — activating abilities from input, `UAbilitySystemComponent` input IDs
- `ue-actor-component-architecture` — `UActorComponent`/`UInputComponent` ownership, `EnableInput`, component-owned input
- Also relevant: `ue-cpp-foundations`, `ue-game-features`, `ue-gameplay-cameras`, `ue-mover`
