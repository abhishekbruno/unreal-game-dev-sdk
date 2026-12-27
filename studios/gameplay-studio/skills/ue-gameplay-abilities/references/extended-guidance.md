# Extended guidance: ue-gameplay-abilities

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `AGameplayCueNotify_Static` | `UGameplayCueNotify_Static` (a `UObject`) | Class never existed; `GameplayCueNotify_Static.h:19` |
| `EGameplayModOp::Multiplicative` | `EGameplayModOp::MultiplyAdditive` (legacy alias is spelled `Multiplicitive`) | `GameplayEffectTypes.h:112-148` |
| `EGameplayModOp::Additive` / `Division` | `AddBase` / `DivideAdditive` | Hidden back-compat aliases, `GameplayEffectTypes.h:141-143` |
| `EGameplayAbilityInstancingPolicy::NonInstanced` | `InstancedPerActor` | `UE_DEPRECATED_FORGAME(5.5)` in `Abilities/GameplayAbilityTypes.h:46` |
| `UGameplayAbility::AbilityTags` | `GetAssetTags()` / `SetAssetTags()` | `UE_DEPRECATED_FORGAME(5.5)` in `Abilities/GameplayAbility.h:474` |
| `GetAbilitySystemComponentFromActorInfo_Checked()` | `GetAbilitySystemComponentFromActorInfo_Ensured()` | `UE_DEPRECATED(5.5)` in `Abilities/GameplayAbility.h:168` |
| `NetUpdateFrequency` assignment on an actor | `SetNetUpdateFrequency(100.f)` | `UE_DEPRECATED(5.5)` in `GameFramework/Actor.h:903` |
| `UGameplayEffect::StackingType` (public read) | `GetStackingType()` | `UE_DEPRECATED(5.7)` in `GameplayEffect.h:2407` |
| `UGameplayEffect::GrantedApplicationImmunityTags` | `UImmunityGameplayEffectComponent` | `UE_DEPRECATED(5.3)` in `GameplayEffect.h:2379` |
| `AddReplicatedLooseGameplayTag` | `AddLooseGameplayTag(Tag, Count, EGameplayTagReplicationState::CountToOwner)` (the deprecation message's replacement; `TagOnly` if no client needs the count) | Function removed (no declaration in 5.8); the backing `ReplicatedLooseTags` member is `UE_DEPRECATED(5.7)` at `AbilitySystemComponent.h:1941` |
| `FGameplayAbilitySpec::DynamicAbilityTags` | `GetDynamicSpecSourceTags()` | `UE_DEPRECATED(5.5)` in `GameplayAbilitySpec.h:242` |
| `UAbilitySystemBlueprintLibrary::MakeSpecHandle` | `MakeSpecHandleByClass` | `UE_DEPRECATED(5.5)` in `AbilitySystemBlueprintLibrary.h:249` |
| `UAbilitySystemGlobals` config members | `GetDefault<UGameplayAbilitiesDeveloperSettings>()` | `UE_DEPRECATED(5.5)` throughout `AbilitySystemGlobals.h` |
| `FGameplayEffectSpec::GetModifierMagnitude(ModifierIdx, bFactorInStackCount)` | `GetModifierMagnitude(int32 ModifierIdx)` | `UE_DEPRECATED(5.6)` in `GameplayEffect.h:1153` |
| `FActiveGameplayEffectHandle(int32)`, `ResetGlobalHandleMap()`, `RemoveFromGlobalMap()` | `FActiveGameplayEffectHandle::GenerateNewHandle()` or `GetInstantExecutedHandle()`; the global map is gone | `UE_DEPRECATED(5.8)` in `ActiveGameplayEffectHandle.h:30,66,69` |

## Common Mistakes

**Implementing `IAbilitySystemInterface` only on the pawn:** when the ASC lives on the PlayerState, the PlayerState must implement the interface too, otherwise `UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent` fails on the owner.

**Calling `InitAbilityActorInfo` only on the server:** clients need it as well. Server path is `PossessedBy`, client path is `OnRep_PlayerState`. Without the client call, attribute change delegates never fire on the owning client.

**Applying GEs before init:** granting abilities or applying effects before `InitAbilityActorInfo` runs leaves the ASC without actor info and the attribute sets unregistered.

**Clamping in the wrong hook:** `PreAttributeChange` fires on every aggregator recompute, so it may only clamp `NewValue`. Death, hit reactions and gameplay events belong in `PostGameplayEffectExecute`, which only runs for executions (instant GEs and periodic ticks).

**Forgetting `CommitAbility`:** the ability runs, but no cost is paid and no cooldown starts.

**Assuming loose tags replicate:** `AddLooseGameplayTag(Tag)` defaults to `EGameplayTagReplicationState::None`. Pass `TagOnly` or `CountToOwner` from the server, or grant the tag through a GE.

**Stacks silently capped:** applications beyond `GetStackLimitCount()` are rejected without an error. Check `GetCurrentStackCount(Handle)` before assuming a stack landed.

**Startup effects in `BeginPlay` without an authority check:** late joiners re-apply them. Gate every `GiveAbility` and startup GE behind `HasAuthority()`.

**AI with no PlayerState:** put the ASC on the AI character, call `InitAbilityActorInfo(this, this)` and set `Minimal` replication.

## Related Skills

- `ue-gameplay-tags-messaging` — tag definition (native tag macros, ini tag sources), containers, `FGameplayTagQuery` and gameplay messaging
- `ue-networking-replication` — `DOREPLIFETIME` variants, RPCs, prediction keys, push model
- `ue-animation-system` — montage assets, notifies and slots that the montage ability tasks drive
- `ue-character-movement` — movement modes that root-motion ability tasks manipulate
- `ue-cpp-foundations` — `UPROPERTY`/`UFUNCTION` specifiers, delegates, `TSubclassOf`, subsystems
- `ue-data-assets-tables` — `UCurveTable` and `UDataTable` assets behind attribute initialisation and `FScalableFloat`
- `ue-state-trees` — running abilities from State Tree tasks
- `ue-actor-component-architecture` — component creation, subobject registration, replication of subobjects
- `ue-gameplay-framework` — PlayerState and Pawn lifecycle, and damage without GAS (`TakeDamage`, `UDamageType`)
- `ue-input-system` — Enhanced Input actions bound to ability input ids
- `ue-game-features` — granting abilities and attribute sets from a game feature plugin
- `ue-niagara-effects` — Niagara systems, user parameters, data interfaces and data channels
- `ue-ui-umg-slate` — UMG widgets, Slate, Common UI and MVVM
