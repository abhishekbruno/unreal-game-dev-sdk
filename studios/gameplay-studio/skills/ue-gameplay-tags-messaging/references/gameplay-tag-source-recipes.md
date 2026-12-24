# Gameplay tag definitions, loading, and matching

## Native Tag Definitions

Declare in a public header, define in exactly one `.cpp` of the same module. The macros `static_assert` that they are used from a `.cpp`.

```cpp
// MyGameplayTags.h
#pragma once

#include "NativeGameplayTags.h"

MYGAME_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_MyGame_State_Stunned);
MYGAME_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_MyGame_Damage_Fire);
MYGAME_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(TAG_MyGame_Message_ScoreChanged);
```

```cpp
// MyGameplayTags.cpp
#include "MyGameplayTags.h"

UE_DEFINE_GAMEPLAY_TAG_COMMENT(TAG_MyGame_State_Stunned, "MyGame.State.Stunned", "Character cannot act");
UE_DEFINE_GAMEPLAY_TAG_COMMENT(TAG_MyGame_Damage_Fire, "MyGame.Damage.Fire", "Fire damage channel");
UE_DEFINE_GAMEPLAY_TAG_COMMENT(TAG_MyGame_Message_ScoreChanged, "MyGame.Message.ScoreChanged", "Score changed broadcast");
```

| Macro | Parameters | Effect |
|---|---|---|
| `UE_DECLARE_GAMEPLAY_TAG_EXTERN` | `(TagName)` | `extern FNativeGameplayTag TagName;` — goes in the header, prefixed with your `_API` macro |
| `UE_DEFINE_GAMEPLAY_TAG` | `(TagName, Tag)` | Defines the variable with an empty dev comment |
| `UE_DEFINE_GAMEPLAY_TAG_COMMENT` | `(TagName, Tag, Comment)` | Same plus a developer comment shown in the editor |
| `UE_DEFINE_GAMEPLAY_TAG_STATIC` | `(TagName, Tag)` | `static` — visible only inside that one `.cpp`, with no matching declaration in a header |

`Tag` and `Comment` are bare string literals: the macro wraps `Comment` in `TEXT()` itself. Writing `TEXT("…")` there does not compile.

`FNativeGameplayTag` registers on static construction and unregisters when the module unloads, so tags from a plugin disappear cleanly with the plugin. It converts implicitly to `FGameplayTag` and also exposes `GetTag()`:

```cpp
const FGameplayTag Stunned = TAG_MyGame_State_Stunned.GetTag();
if (OwnedTags.HasTag(TAG_MyGame_State_Stunned))
{
    return;
}
```

**One definition rule:** exactly one `UE_DEFINE_GAMEPLAY_TAG` (or `_COMMENT` / `_STATIC`) per tag variable per binary. Two modules defining the same tag string is fine (the manager reference-counts registrations), but two definitions of the same *variable* is a link error, and a definition in a header breaks every translation unit that includes it.

To register a tag whose name is only known at runtime, call the manager directly:

```cpp
const FGameplayTag Runtime = UGameplayTagsManager::Get().AddNativeGameplayTag(
    FName(TEXT("MyGame.Generated.Slot01")), TEXT("Generated at startup"));
```

`AddNativeGameplayTag` after startup invalidates fast replication (see [Replication and Performance](#replication-and-performance)). Register from `CallOrRegister_OnAddNativeTagsDelegate`, and run code that *consumes* tags from `CallOrRegister_OnDoneAddingNativeTagsDelegate`:

```cpp
// MyGameModule.cpp — FDelegateHandle NativeTagsHandle; is a member of FMyGameModule.
#include "MyGameModule.h"
#include "GameplayTagsManager.h"

void FMyGameModule::StartupModule()
{
    NativeTagsHandle = UGameplayTagsManager::CallOrRegister_OnDoneAddingNativeTagsDelegate(
        FSimpleMulticastDelegate::FDelegate::CreateRaw(this, &FMyGameModule::OnTagsReady));
}

void FMyGameModule::ShutdownModule()
{
    UGameplayTagsManager::UnregisterNativeTagDelegate(NativeTagsHandle);
}
```

If registration already finished, `CallOrRegister_OnDoneAddingNativeTagsDelegate` runs the delegate immediately and `CallOrRegister_OnAddNativeTagsDelegate` runs it at the end of the current module load (`GameplayTagsManager.h:419-427`), so there is no ordering hazard in calling them late.

## Ini and Data Table Tag Sources

`UGameplayTagsSettings` is `UCLASS(config=GameplayTags, defaultconfig)` deriving from `UGameplayTagsList`, so Project Settings → Gameplay Tags writes `Config/DefaultGameplayTags.ini`:

```ini
[/Script/GameplayTags.GameplayTagsSettings]
ImportTagsFromConfig=True
FastReplication=False
NumBitsForContainerSize=6
NetIndexFirstBitSegment=16
+GameplayTagList=(Tag="MyGame.State.Stunned",DevComment="Character cannot act")
+GameplayTagList=(Tag="MyGame.Damage.Fire",DevComment="Fire damage channel")
+GameplayTagTableList=/Game/Data/DT_MyGameTags.DT_MyGameTags
+GameplayTagRedirects=(OldTagName="MyGame.State.Stun",NewTagName="MyGame.State.Stunned")
```

| Key | Type | Meaning |
|---|---|---|
| `ImportTagsFromConfig` | `bool` | Master switch for ini-defined tags; read back through `UGameplayTagsManager::ShouldImportTagsFromINI()` |
| `GameplayTagList` | `TArray<FGameplayTagTableRow>` | `Tag` (`FName`) plus `DevComment` (`FString`) |
| `GameplayTagTableList` | `TArray<FSoftObjectPath>` | Data tables of `FGameplayTagTableRow`, loaded by `LoadGameplayTagTables` |
| `GameplayTagRedirects` | `TArray<FGameplayTagRedirect>` | `OldTagName` → `NewTagName`; inherited from `UGameplayTagsList` |
| `CategoryRemapping` | `TArray<FGameplayTagCategoryRemap>` | Remaps an engine `Categories` filter onto project categories |
| `RestrictedConfigFiles` | `TArray<FRestrictedConfigInfo>` | Top-level tags only a named owner may edit |
| `InvalidTagCharacters` | `FString` | Characters rejected in tag names, beyond newline and friends |

Extra ini sources live in `Config/Tags/` (added automatically) and in any directory passed to `UGameplayTagsManager::Get().AddTagIniSearchPath(RootDir)`; `RemoveTagIniSearchPath` takes them away again. A Game Feature plugin's config directory is registered this way, which is why its tags appear only while the plugin is active.

**Renaming a tag requires a redirect.** `FGameplayTagRedirect` is `{ OldTagName, NewTagName }`; `FGameplayTagRedirectors::Get().RedirectTag(OldName, OutTag)` is what serialization uses (engine-internal: the class is not exported). Without a redirect, every asset that referenced the old name silently loads an invalid tag.

Full ini and data-table details are in [gameplay-tag-reference.md](gameplay-tag-reference.md).

## Matching Semantics

`FGameplayTag` is one `FName`. A container keeps the explicitly added tags plus a transient expanded parent list, so parent-aware checks are array lookups, not string parsing.

| Call | Receiver | Semantics | `{"A.1"}` vs `A` |
|---|---|---|---|
| `MatchesTag(TagToCheck)` | `FGameplayTag` | This tag or any parent equals `TagToCheck` | `A.1.MatchesTag(A)` → true; `A.MatchesTag(A.1)` → false |
| `MatchesTagExact(TagToCheck)` | `FGameplayTag` | Names equal | `A.1.MatchesTagExact(A)` → false |
| `MatchesAny(ContainerToCheck)` | `FGameplayTag` | Parent-expanded match against any tag in the container | `A.1.MatchesAny({A,B})` → true |
| `MatchesAnyExact(ContainerToCheck)` | `FGameplayTag` | Container explicitly holds this tag | `A.1.MatchesAnyExact({A,B})` → false |
| `HasTag(TagToCheck)` | `FGameplayTagContainer` | Explicit or parent list contains it | `{A.1}.HasTag(A)` → true |
| `HasTagExact(TagToCheck)` | `FGameplayTagContainer` | Explicit list only | `{A.1}.HasTagExact(A)` → false |
| `HasAny` / `HasAnyExact` | `FGameplayTagContainer` | At least one; **false for an empty argument** | `{A.1}.HasAny({A,B})` → true |
| `HasAll` / `HasAllExact` | `FGameplayTagContainer` | All; **true for an empty argument** | `{A.1,B.1}.HasAll({A,B})` → true |
| `Filter(OtherContainer)` | `FGameplayTagContainer` | New container of tags matching any tag in `OtherContainer`, parents expanded | `{A.1,C}.Filter({A})` → `{A.1}` |
| `FilterExact(OtherContainer)` | `FGameplayTagContainer` | True intersection, exact names | `{A.1,C}.FilterExact({A})` → `{}` |

The empty-argument asymmetry is deliberate: "any of nothing" is false, "all of nothing" is true. Gates written as `RequiredTags.IsEmpty() || Owned.HasAll(RequiredTags)` are redundant.

```cpp
FGameplayTagContainer MakeStateTags(const FGameplayTagContainer& ExtraTags)
{
    FGameplayTagContainer Owned;
    Owned.AddTag(TAG_MyGame_State_Stunned);    // checks uniqueness and refills parents
    Owned.AddTagFast(TAG_MyGame_Damage_Fire);  // no uniqueness check — only when the tag is known to be new
    Owned.AppendTags(ExtraTags);
    Owned.RemoveTag(TAG_MyGame_State_Stunned);

    if (!Owned.IsEmpty())
    {
        UE_LOG(LogMyGame, Log, TEXT("%d tags, first %s, last %s: %s"),
            Owned.Num(), *Owned.First().ToString(), *Owned.Last().ToString(), *Owned.ToStringSimple());
    }

    return Owned;
}
```

Parent navigation: `FGameplayTag::RequestDirectParent()` returns `x` for `x.y`, `FGameplayTag::GetGameplayTagParents()` returns a container holding the tag plus every parent, and `FGameplayTagContainer::GetGameplayTagParents()` does the same for a whole container. `ParseParentTags(TArray<FGameplayTag>&)` does it without touching the manager.

`AddTagFast` skips the `Contains` check but still fills parents; use it when building a container from data you already know is unique, never in place of `AddTag` on user input.

