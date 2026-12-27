# Extended guidance: ue-data-assets-tables

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Asset Registry Queries

`IAssetRegistry` reads asset metadata without loading the assets.

```cpp
#include "AssetRegistry/ARFilter.h"
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"

IAssetRegistry& AR = IAssetRegistry::GetChecked();   // AssetRegistry/IAssetRegistry.h:272

FARFilter Filter;
Filter.PackagePaths.Add(FName(TEXT("/Game/Data/Weapons")));
Filter.bRecursivePaths = true;
Filter.ClassPaths.Add(FTopLevelAssetPath(TEXT("/Script/MyGame"), TEXT("MyWeaponDefinition")));
Filter.bRecursiveClasses = true;

TArray<FAssetData> Found;
AR.GetAssets(Filter, Found);

// Direct call; the class argument is FTopLevelAssetPath, never FName.
AR.GetAssetsByClass(FTopLevelAssetPath(TEXT("/Script/MyGame"), TEXT("MyWeaponDefinition")), Found, /*bSearchSubClasses=*/true);

for (const FAssetData& Data : Found)
{
    const FTopLevelAssetPath ClassPath = Data.AssetClassPath;   // Data.AssetName for the short name.

    FString TagValue;
    Data.GetTagValue(FName(TEXT("WeaponClassTag")), TagValue);  // Registry read, still no load.

    UObject* Asset = Data.GetAsset();                           // This one does load.
}
```

`IAssetRegistry::Get()` returns a pointer that can be null before the module is up; `GetChecked()` asserts instead, and `FAssetRegistryModule::GetRegistry()` is the module-level equivalent. `AssetRegistrySearchable` on a UPROPERTY writes that property into the registry so `FARFilter::TagsAndValues` and `GetAssetsByTagValues` can filter on it without loading. Use `ScanPathsSynchronous()` when assets may not have been discovered yet.

## Data Registry

DataRegistry (Beta in 5.8; plugin off by default, module `DataRegistry`) resolves one `FDataRegistryId` against a chain of sources — data tables, curve tables or custom ones — so gameplay code asks for an item by id without knowing which table or DLC provides it.

```cpp
#include "DataRegistryId.h"
#include "DataRegistrySubsystem.h"

UDataRegistrySubsystem* Registry = UDataRegistrySubsystem::Get();
const FDataRegistryId ItemId(FName(TEXT("ItemRegistry")), FName(TEXT("Sword")));

// Cached read: non-null only if the source is already resident.
const FMyItemTableRow* Row = Registry->GetCachedItem<FMyItemTableRow>(ItemId);

// Otherwise request it, then re-query the cache in the callback.
Registry->AcquireItem(ItemId, FDataRegistryItemAcquiredCallback::CreateWeakLambda(this,
    [ItemId](const FDataRegistryAcquireResult& Result)
    {
        const FMyItemTableRow* Acquired =
            UDataRegistrySubsystem::Get()->GetCachedItem<FMyItemTableRow>(ItemId);
    }));
```

`UDataRegistrySource_DataTable` points a registry at a `TSoftObjectPtr<UDataTable> SourceTable` with `FDataRegistrySource_DataTableRules` (`bPrecacheTable`, `CachedTableKeepSeconds`); `UDataRegistrySource_CurveTable` does the same for curves. Registry assets are configured through `UDataRegistrySettings`.

## Project Settings

`UDeveloperSettings` (module `DeveloperSettings`) auto-registers a class in Project Settings and reads from an ini section named after the class.

Declare the class `UCLASS(config = Game, defaultconfig, meta = (DisplayName = "My Game"))` deriving `UDeveloperSettings`, mark each field `UPROPERTY(config, EditAnywhere, Category = "Economy")`, and read it with `GetDefault<UMyGameSettings>()`. `config = Game` plus `defaultconfig` writes to `DefaultGame.ini` under `[/Script/MyGame.MyGameSettings]`; override `GetContainerName()`, `GetCategoryName()` or `GetSectionName()` to place the page. Use this for a handful of global tunables and data assets for anything designers iterate on per entry — the full class, with includes and the Build.cs dependency, is in [data-driven design patterns](../references/data-driven-design.md).

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `TAssetPtr<T>`, `TAssetSubclassOf<T>` | `TSoftObjectPtr<T>`, `TSoftClassPtr<T>` | Absent from 5.8 headers; `UObject/SoftObjectPtr.h:173,795` |
| `FStringAssetReference` | `FSoftObjectPath` | Absent from 5.8 headers; `UObject/SoftObjectPath.h` |
| `UAssetManager::IsValid()`, `GetIfValid()` | `IsInitialized()`, `GetIfInitialized()` | `UE_DEPRECATED(5.3)` in `Engine/AssetManager.h:91,99` |
| `OnAssetStateChangeCompleted(...)` override | `NotifyOnAssetStateChangeCompleted` | `UE_DEPRECATED(5.6)` in `Engine/AssetManager.h:1035` |
| `LoadAssetListInternal(...)` | `LoadAssetList(...)` taking `FAssetManagerLoadParams` | `UE_DEPRECATED(5.6)` in `Engine/AssetManager.h:1072` |
| `ShouldSetManager(Manager, Source, Target, ...)` | `ShouldSetManager(UE::AssetRegistry::FShouldSetManagerContext&)` | `UE_DEPRECATED(5.6)` in `Engine/AssetManager.h:1082` |
| `UpdateManagementDatabase(bool)` | `UpdateManagementDatabase(EUpdateManagementDatabaseFlags)` | `UE_DEPRECATED(5.6)` in `Engine/AssetManager.h:924` |
| `BuildChunkMap(PackagesToUpdateChunksFor)` | the 3-argument `BuildChunkMap` | `UE_DEPRECATED(5.6)` in `Engine/AssetManager.h:1129` |
| `FAssetData::AssetClass` (short name) | `FAssetData::AssetClassPath` (`FTopLevelAssetPath`) | `UE_DEPRECATED(5.1)` in `AssetRegistry/AssetData.h:198` |
| `GetAssetsByClass(FName ClassName, ...)` | `GetAssetsByClass(FTopLevelAssetPath, ...)` | `AssetRegistry/IAssetRegistry.h:335` |
| `UCurveTable::GetCurves()` returning an array | `GetCurves(TAdderReserverRef<FRichCurveEditInfoConst>)` | `UE_DEPRECATED(5.6)` in `Engine/CurveTable.h:106` |
| `UDataTable::RowStructName` | `GetRowStruct()` at runtime; `RowStructPathName` is `WITH_EDITORONLY_DATA` | `RowStructName_DEPRECATED` in `Engine/DataTable.h:168`; `GetRowStruct()` at `:110` |
| `GENERATED_USTRUCT_BODY()` in row structs | `GENERATED_BODY()` | Both compile; only one is current house style |
| `"AssetManager"` in a `Build.cs` dependency list | `"Engine"` | No such module; `Engine/Classes/Engine/AssetManager.h` |

## Common Mistakes

**Letting the streamable handle die:** loaded assets are referenced by the handle, not by the soft pointer. Store `TSharedPtr<FStreamableHandle>` as a member until a hard reference (component, `TObjectPtr`, array) owns the asset, then reset it.

**Hard-referencing content from a data asset:** `TObjectPtr<UNiagaraSystem>` in a `UPrimaryDataAsset` loads the effect with the definition. Use `TSoftObjectPtr` plus an asset bundle.

**`LoadSynchronous()` in `Tick` or on gameplay-critical paths:** it stalls the game thread whenever the asset is not already resident. Start one async load and act in the callback.

**Passing `FName` to `GetAssetsByClass`:** 5.8 takes `FTopLevelAssetPath(TEXT("/Script/Module"), TEXT("ClassName"))`. A short class name will not compile.

**Forgetting `PrimaryAssetTypesToScan`:** without a registered type, `GetPrimaryAssetIdList` returns nothing and `LoadPrimaryAsset` silently does nothing. Register the type in `DefaultGame.ini` or call `ScanPathsForPrimaryAssets`.

**Capturing `this` in a bare `CreateLambda`:** the callback can fire after the object is gone. Use `CreateUObject` or `CreateWeakLambda(this, Lambda)`.

**Calling `GetTableAsCSV()` at runtime:** it is `WITH_EDITOR` only and will not link in a cooked build. Serialise the rows yourself instead. Likewise, renaming or removing a row-struct property makes existing rows lose that column on the next import — export the table to CSV before changing the struct, then re-import.

## Related Skills

- `ue-cpp-foundations` — `UPROPERTY`/`USTRUCT` specifiers, `TObjectPtr`, UObject lifecycle, the subsystem table
- `ue-async-threading` — general async idioms (`UE::Tasks`, `Async`, `FTSTicker`) beyond streamable loading
- `ue-serialization-savegames` — persisting soft object paths and primary asset ids across sessions
- `ue-game-features` — shipping data assets inside plugins and game feature asset scanning
- `ue-gameplay-abilities` — ability and effect definitions that consume these data assets
- `ue-world-level-streaming` — level streaming, World Partition and Data Layers
- `ue-module-build-system` — adding `AssetRegistry`, `DeveloperSettings` and plugin modules to `Build.cs`
- `ue-audio-system` — UAudioComponent, MetaSounds, submixes, attenuation and concurrency
- `ue-blueprint-cpp-interop` — exposing C++ to Blueprint: UFUNCTION/UPROPERTY meta keys, latent actions and async nodes
- `ue-editor-tools` — detail customizations, editor utility widgets, UToolMenus and editor subsystems
- `ue-gameplay-tags-messaging` — native and ini gameplay tags, containers, queries and the async message system
- `ue-materials-rendering` — material instances, parameter collections, render targets and post process
- `ue-procedural-generation` — PCG graphs, procedural and dynamic meshes, instancing and splines
- `ue-ui-umg-slate` — UMG widgets, Slate, Common UI and MVVM
