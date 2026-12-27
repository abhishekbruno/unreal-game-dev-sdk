---
name: ue-editor-tools
description: "Use when extending the Unreal Editor from C++ with detail customizations, editor utility widgets, menus, editor modes, asset definitions or editor subsystems. Also use when the user mentions 'IDetailCustomization', 'IPropertyTypeCustomization', 'CustomizeDetails', 'RegisterCustomClassLayout', 'IDetailLayoutBuilder', 'AddCustomRow', 'IPropertyHandle', 'UToolMenus', 'ExtendMenu', 'FToolMenuEntry', 'UEditorUtilityWidget', 'Blutility', 'UAssetActionUtility', 'UEditorSubsystem', 'UEdMode', 'UAssetDefinition', 'UFactory', 'FScopedTransaction', or 'editor module'. For Slate fundamentals, see ue-ui-umg-slate; for Build.cs wiring, see ue-module-build-system."
---
## Antigravity & SDK V2 Execution Contract

- **Studio:** `unreal-core`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Adapted from `quodsoler/unreal-engine-skills` (`MIT License`, Copyright (c) 2025 quodsoler)
- **Associated Capability IDs:** `editor-python-automation`, `editor-utility-widgets`
- **Discovery & Invocation:** Discover capabilities before execution via `uesdk capabilities list` or the `sdk-mcp` gateway (`list_capabilities`, `inspect_capability`). Do not assume live Unreal write execution for `KNOWLEDGE_ONLY` capabilities.
- **Safety & Approval:** Never issue unguarded Unreal mutations. Route scene, asset, and Blueprint writes through the Rust `sdk-mcp` execution gateway and `unreal-antigravity-bridge` with project identity verification, dirty-package checks, and explicit operator approval.
- **Verification & Failure Handling:** After any mutation or C++/Python build step, verify saved packages on disk, editor readback, or bounded PIE telemetry. On identity mismatch, dirty-world block, or timeout, abort cleanly without replaying uncertain writes.

# UE Editor Tools

Target engine: **UE 5.8**. APIs below are verified against the 5.8 headers; older forms are listed under "Deprecated — do not use".

Editor extensions live in a module with `"Type": "Editor"` and depend on `UnrealEd`, `Slate`, `SlateCore`, `PropertyEditor` (detail panels), `ToolMenus` (menus and toolbars), `EditorSubsystem` (`UEditorSubsystem`), `Blutility` (editor utility widgets and scripted actions), `AssetTools` and `AssetDefinition` (Content Browser asset types). None of these may be referenced unconditionally from a Runtime module (engine runtime modules add them only under `if (Target.bBuildEditor)` plus `#if WITH_EDITOR`, e.g. `AIModule.Build.cs:31-34`).
## Context

Read `.agents/ue-project-context.md` if it exists (module names, conventions, enabled plugins, GAS/networking setup). Do not stop if it is missing.

Identify the area from the request and the codebase. Ask only when two plausible readings would produce different code.

| Request is about… | Go to |
|---|---|
| Creating the editor module, Build.cs, registration lifecycle | [Editor Module Setup](#editor-module-setup) |
| Custom property panel for a class or struct | [Detail Customizations](#detail-customizations) |
| UMG panel run inside the editor, right-click asset/actor actions | [Editor Utility Widgets and Scripted Actions](#editor-utility-widgets-and-scripted-actions) |
| Main menu, toolbar, context-menu entries, commands | [Menus and Toolbars](#menus-and-toolbars) |
| Editor-lifetime singleton, `GEditor->GetEditorSubsystem<T>()` | [Editor Subsystems](#editor-subsystems) |
| Undo/redo, marking objects dirty, reacting to editor events | [Transactions and Editor Delegates](#transactions-and-editor-delegates) |
| Viewport mode with custom interaction or tools | [Editor Modes](#editor-modes) |
| Content Browser type colour, category, factory, thumbnail | [Asset Types Factories and Thumbnails](#asset-types-factories-and-thumbnails) |
| Tabbed asset editor window | [Asset Editor Toolkits](#asset-editor-toolkits) |
| Validating assets on save or in CI | [Data Validation](#data-validation) |
## Editor Module Setup

`.uproject` (or `.uplugin`) module entry — `Default` is enough for detail customizations and `UToolMenus::RegisterStartupCallback` menus (`CommonUIEditor` registers its detail customizations at `Default`); use `PostEngineInit` when `StartupModule` itself needs `GEditor` or other engine-initialised state:

```json
{ "Name": "MyGameEditor", "Type": "Editor", "LoadingPhase": "PostEngineInit" }
```

```csharp
// MyGameEditor.Build.cs
PrivateDependencyModuleNames.AddRange(new string[] {
    "Core", "CoreUObject", "Engine", "UnrealEd",
    "Slate", "SlateCore", "InputCore",
    "PropertyEditor",   // IDetailCustomization, IPropertyTypeCustomization
    "EditorSubsystem",  // UEditorSubsystem
    "Blutility",        // UEditorUtilityWidget, UAssetActionUtility
    "UMG", "UMGEditor",  // EditorUtilityWidget(Blueprint).h include UMG headers; Blutility links them privately
    "ToolMenus",        // UToolMenus
    "AssetTools",       // IAssetTools
    "AssetDefinition",  // UAssetDefinition
    "MyGame"            // your runtime module
});
```

Declare the module class, define both lifecycle functions, then place `IMPLEMENT_MODULE` last:

```cpp
// MyGameEditor.h
#pragma once
#include "Modules/ModuleManager.h"

class FMyGameEditorModule : public IModuleInterface
{
public:
    virtual void StartupModule() override;
    virtual void ShutdownModule() override;

private:
    void RegisterMenus();
    static void OpenMyPanel();
};

// MyGameEditorModule.cpp — includes MyDataAsset.h, MyRange.h, the two customization
// headers, PropertyEditorModule.h and ToolMenus.h
void FMyGameEditorModule::StartupModule()
{
    FPropertyEditorModule& PropertyModule =
        FModuleManager::LoadModuleChecked<FPropertyEditorModule>("PropertyEditor");

    PropertyModule.RegisterCustomClassLayout(
        UMyDataAsset::StaticClass()->GetFName(),
        FOnGetDetailCustomizationInstance::CreateStatic(&FMyDataAssetCustomization::MakeInstance),
        FRegisterCustomClassLayoutParams());

    PropertyModule.RegisterCustomPropertyTypeLayout(
        FMyRange::StaticStruct()->GetFName(),
        FOnGetPropertyTypeCustomizationInstance::CreateStatic(&FMyRangeCustomization::MakeInstance));

    PropertyModule.NotifyCustomizationModuleChanged();

    UToolMenus::RegisterStartupCallback(
        FSimpleMulticastDelegate::FDelegate::CreateRaw(this, &FMyGameEditorModule::RegisterMenus));
}

void FMyGameEditorModule::ShutdownModule()
{
    UToolMenus::UnRegisterStartupCallback(this);
    UToolMenus::UnregisterOwner(this);

    if (FModuleManager::Get().IsModuleLoaded("PropertyEditor"))
    {
        FPropertyEditorModule& PropertyModule =
            FModuleManager::GetModuleChecked<FPropertyEditorModule>("PropertyEditor");
        PropertyModule.UnregisterCustomClassLayout(UMyDataAsset::StaticClass()->GetFName());
        PropertyModule.UnregisterCustomPropertyTypeLayout(FMyRange::StaticStruct()->GetFName());
        PropertyModule.NotifyCustomizationModuleChanged();
    }
}

IMPLEMENT_MODULE(FMyGameEditorModule, MyGameEditor)
```

`RegisterMenus` and `OpenMyPanel` are defined under [Menus and Toolbars](#menus-and-toolbars). `FRegisterCustomClassLayoutParams` carries `TOptional<int32> OptionalOrder`; set it when two modules customize the same class and the order matters, otherwise pass a default-constructed struct.

Directory layout, `WITH_EDITOR` guards, factories, thumbnails, toolkits and the full mode boilerplate: [editor-module-setup.md](references/editor-module-setup.md).
## Detail Customizations

`IDetailCustomization` replaces the whole details panel layout for a `UClass`. `IPropertyTypeCustomization` replaces the row for a `USTRUCT` or instanced object property. Both are registered from `StartupModule` as shown above.

```cpp
// MyDataAssetCustomization.h
#pragma once
#include "IDetailCustomization.h"
#include "Templates/SharedPointer.h"

class FMyDataAssetCustomization : public IDetailCustomization
{
public:
    static TSharedRef<IDetailCustomization> MakeInstance();

    virtual void CustomizeDetails(IDetailLayoutBuilder& DetailBuilder) override;
    virtual void CustomizeDetails(const TSharedPtr<IDetailLayoutBuilder>& DetailBuilder) override;

private:
    TWeakPtr<IDetailLayoutBuilder> WeakBuilder;
};

// MyDataAssetCustomization.cpp
void FMyDataAssetCustomization::CustomizeDetails(const TSharedPtr<IDetailLayoutBuilder>& DetailBuilder)
{
    WeakBuilder = DetailBuilder;   // store it before calling ForceRefreshDetails() later
    CustomizeDetails(*DetailBuilder);
}
```

The single-argument override does the layout work: `EditCategory`, `GetProperty`, `AddProperty`, `AddCustomRow`, `HideProperty`, `GetObjectsBeingCustomized` — full bodies in the reference below.

The `USTRUCT` counterpart, `FMyRangeCustomization : public IPropertyTypeCustomization`, overrides `CustomizeHeader(TSharedRef<IPropertyHandle> PropertyHandle, FDetailWidgetRow& HeaderRow, IPropertyTypeCustomizationUtils& CustomizationUtils)` and `CustomizeChildren(TSharedRef<IPropertyHandle> PropertyHandle, IDetailChildrenBuilder& ChildBuilder, IPropertyTypeCustomizationUtils& CustomizationUtils)`.

Key interfaces (all in `Engine/Source/Editor/PropertyEditor/Public`):

| Type | Header | What you call |
|---|---|---|
| `IDetailLayoutBuilder` | `DetailLayoutBuilder.h` | `EditCategory`, `HideCategory`, `GetProperty`, `HideProperty`, `AddPropertyToCategory`, `GetObjectsBeingCustomized`, `GetSelectedObjects`, `ForceRefreshDetails`, `RegisterInstancedCustomPropertyTypeLayout` |
| `IDetailCategoryBuilder` | `DetailCategoryBuilder.h` | `AddProperty`, `AddCustomRow`, `AddCustomBuilder`, `AddGroup`, `AddExternalObjects`, `SetSortOrder`, `InitiallyCollapsed` (`IDetailChildrenBuilder` in `IDetailChildrenBuilder.h` offers the same five adders, plus `AddExternalStructure`, inside `CustomizeChildren`) |
| `FDetailWidgetRow` | `DetailWidgetRow.h` | `NameContent()`, `ValueContent()`, `WholeRowContent()`, `ExtensionContent()`, `FilterString`, `Visibility`, `IsEnabled` |
| `IPropertyHandle` | `PropertyHandle.h` | `GetValue`/`SetValue` overloads, `GetNumChildren`, `GetChildHandle`, `SetOnPropertyValueChanged`, `SetOnChildPropertyValueChanged`, `CreatePropertyNameWidget`, `CreatePropertyValueWidget`, `EnumerateRawData`, `NotifyPreChange`, `NotifyPostChange` |
| `IDetailPropertyRow` | `IDetailPropertyRow.h` | `DisplayName`, `ToolTip`, `EditCondition`, `IsEnabled`, `Visibility`, `GetDefaultWidgets`, `CustomWidget` |
| `PropertyCustomizationHelpers` | `PropertyCustomizationHelpers.h` | `MakeAddButton`, `MakeRemoveButton`, `MakeClearButton`, `MakeBrowseButton`, `MakeUseSelectedButton`, `MakePropertyComboBox`, `SObjectPropertyEntryBox`, `SClassPropertyEntryBox` |

`GetValue`/`SetValue` return `FPropertyAccess::Result` (`Success`, `Fail`, `MultipleValues`). `NotifyPostChange` takes `EPropertyChangeType::Type`, e.g. `EPropertyChangeType::ValueSet`. `ECategoryPriority::Type` sorts top-down: `Variable`, `Transform`, `Important`, `TypeSpecific`, `Default`, `Uncommon`.

Full row patterns, `CustomizeHeader`/`CustomizeChildren` bodies, `SObjectPropertyEntryBox`, per-object value enumeration and fonts: [detail-customization-patterns.md](references/detail-customization-patterns.md).
## Editor Utility Widgets and Scripted Actions

`UEditorUtilityWidget` (`EditorUtilityWidget.h`, module `Blutility`) is a `UUserWidget` that runs in the editor. Subclass in C++ to expose helper functions, then build the visuals in a Blueprint child.

```cpp
// MyEditorUtilityWidget.h
#pragma once
#include "EditorUtilityWidget.h"
#include "MyEditorUtilityWidget.generated.h"

UCLASS()
class MYGAMEEDITOR_API UMyEditorUtilityWidget : public UEditorUtilityWidget
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "My Tools")
    void PrefixSelectedAssets(const FString& Prefix);
};

// MyEditorUtilityWidget.cpp
void UMyEditorUtilityWidget::PrefixSelectedAssets(const FString& Prefix)
{
    UEditorAssetSubsystem* AssetSubsystem = GEditor->GetEditorSubsystem<UEditorAssetSubsystem>();
    for (UObject* Asset : UEditorUtilityLibrary::GetSelectedAssets())
    {
        const FString Source = Asset->GetOutermost()->GetName();
        AssetSubsystem->RenameAsset(
            Source, FPaths::GetPath(Source) / (Prefix + TEXT("_") + Asset->GetName()));
    }
}
```

`UEditorUtilityLibrary` (`EditorUtilityLibrary.h`, `Blutility`) also provides `GetSelectedAssetData()`, `GetSelectedAssetsOfClass(UClass*)`, `GetSelectionSet()` (level actors) and `SyncBrowserToFolders(const TArray<FString>&)`.

Open a widget Blueprint from code through `UEditorUtilitySubsystem` (`EditorUtilitySubsystem.h`):

| `UEditorUtilitySubsystem` call | Effect |
|---|---|
| `SpawnAndRegisterTab(UEditorUtilityWidgetBlueprint*)` | Registers the tab and opens it; returns the `UEditorUtilityWidget*` |
| `SpawnAndRegisterTabAndGetID(UEditorUtilityWidgetBlueprint*, FName& OutTabID)` / `SpawnAndRegisterTabWithId(UEditorUtilityWidgetBlueprint*, FName InTabID)` | Same, writing back or supplying the tab id |
| `RegisterTabAndGetID(UEditorUtilityWidgetBlueprint*, FName& OutTabID)` | Registers the spawner without opening the tab |
| `TryRun(UObject* Asset)` | Runs a `UEditorUtilityObject`-derived asset (invokes its `Run`) |

Scripted actions: any `UFUNCTION(CallInEditor)` on a `UAssetActionUtility` subclass appears in the Content Browser context menu; `UActorActionUtility` does the same for level actors. Both derive from `UEditorUtilityObject`. Filter with the `SupportedClasses` array (`TArray<TSoftClassPtr<UObject>>`, editable in Class Defaults); read it back with `GetSupportedClasses()`.

```cpp
// MyAssetActionUtility.h
#pragma once
#include "AssetActionUtility.h"
#include "MyAssetActionUtility.generated.h"

UCLASS()
class MYGAMEEDITOR_API UMyAssetActionUtility : public UAssetActionUtility
{
    GENERATED_BODY()

public:
    UFUNCTION(CallInEditor, Category = "My Tools")
    void SetTextureCompressionToUI();
};

// MyAssetActionUtility.cpp
void UMyAssetActionUtility::SetTextureCompressionToUI()
{
    for (UObject* Asset : UEditorUtilityLibrary::GetSelectedAssets())
    {
        if (UTexture2D* Texture = Cast<UTexture2D>(Asset))
        {
            Texture->CompressionSettings = TC_EditorIcon;
            Texture->MarkPackageDirty();
            Texture->PostEditChange();
        }
    }
}
```

The editor builds these menus without loading the utility asset, from asset-registry tags wrapped by `FAssetActionUtilityPrototype` (`EditorUtilityAssetPrototype.h`). Keep the filter in `SupportedClasses` on the CDO rather than computing it at run time.
## Menus and Toolbars

`UToolMenus` (module `ToolMenus`) owns every editor menu and toolbar. Register from the startup callback so Slate and the menus you extend exist.

```cpp
// MyGameEditorModule.cpp (continued) — ToolMenuSection.h, ToolMenuEntry.h,
// Styling/AppStyle.h, EditorUtilitySubsystem.h, EditorUtilityWidgetBlueprint.h
void FMyGameEditorModule::OpenMyPanel()
{
    if (UEditorUtilityWidgetBlueprint* WidgetBP = LoadObject<UEditorUtilityWidgetBlueprint>(
            nullptr, TEXT("/Game/EditorWidgets/BP_MyTool.BP_MyTool")))
    {
        GEditor->GetEditorSubsystem<UEditorUtilitySubsystem>()->SpawnAndRegisterTab(WidgetBP);
    }
}

void FMyGameEditorModule::RegisterMenus()
{
    FToolMenuOwnerScoped OwnerScoped(this);
    UToolMenu* WindowMenu = UToolMenus::Get()->ExtendMenu("LevelEditor.MainMenu.Window");
    FToolMenuSection& Section = WindowMenu->FindOrAddSection("MyGame");
    Section.Label = FText::FromString("My Game");
    Section.AddMenuEntry(
        "OpenMyPanel",
        FText::FromString("My Panel"),
        FText::FromString("Open the My Game tool panel"),
        FSlateIcon(FAppStyle::GetAppStyleSetName(), "Icons.Settings"),
        FUIAction(FExecuteAction::CreateStatic(&FMyGameEditorModule::OpenMyPanel)));

    UToolMenu* PlayToolBar =
        UToolMenus::Get()->ExtendMenu("LevelEditor.LevelEditorToolBar.PlayToolBar");
    PlayToolBar->FindOrAddSection("MyTools").AddEntry(
        FToolMenuEntry::InitToolBarButton(
            "MyToolButton",
            FUIAction(FExecuteAction::CreateStatic(&FMyGameEditorModule::OpenMyPanel)),
            FText::FromString("My Tool"),
            FText::FromString("Run the My Game tool"),
            FSlateIcon(FAppStyle::GetAppStyleSetName(), "Icons.Toolbar.Settings")));
}
```

| Call | Use |
|---|---|
| `UToolMenus::Get()` / `UToolMenus::TryGet()` | Singleton; `TryGet` does not force the module to load |
| `RegisterMenu(FName Name, FName Parent = NAME_None, EMultiBoxType Type = EMultiBoxType::Menu, bool bWarnIfAlreadyRegistered = true)` | Declare a menu you own |
| `ExtendMenu(FName)` | Add to a menu someone else owns; queues an extension if it is not registered yet |
| `FindMenu(FName)` | Look up a registered menu; `nullptr` if absent |
| `UToolMenu::FindOrAddSection(FName)` / `AddSection(FName, Label, FToolMenuInsert)` | Get or create a section |
| `FToolMenuSection::AddMenuEntry(FName, Label, ToolTip, FSlateIcon, FToolUIActionChoice, EUserInterfaceActionType, FName TutorialHighlight, TOptional<FText> InputBindingOverride)` | Menu item |
| `FToolMenuSection::AddSubMenu` / `AddSeparator` / `AddEntry` | Sub-menus, separators, prebuilt entries |
| `FToolMenuEntry::InitToolBarButton` / `InitComboButton` / `InitWidget` / `InitMenuEntry` | Build entries to pass to `AddEntry` |
| `UToolMenus::RegisterStartupCallback(const FSimpleMulticastDelegate::FDelegate&)` | Defer registration until menus exist |
| `UToolMenus::UnRegisterStartupCallback(this)` + `UToolMenus::UnregisterOwner(this)` | Mandatory in `ShutdownModule` |

`FToolMenuOwnerScoped` tags everything created in its scope with the owner so `UnregisterOwner` removes it all. Useful menu names: `LevelEditor.MainMenu.Window`, `LevelEditor.MainMenu.Tools`, `LevelEditor.LevelEditorToolBar.PlayToolBar`, `LevelEditor.LevelEditorToolBar.User`, `LevelEditor.ActorContextMenu`, `ContentBrowser.AssetContextMenu`. Icons are `FSlateIcon(FAppStyle::GetAppStyleSetName(), "StyleName")`.

Keyboard chords and reusable commands use `TCommands` with `UI_COMMAND`; see [editor-module-setup.md](references/editor-module-setup.md).
## Editor Subsystems

`UEditorSubsystem` (module `EditorSubsystem`, header `EditorSubsystem.h`) is auto-instantiated once the owning module is loaded — there is no registration call. Reach it with `GEditor->GetEditorSubsystem<T>()`.

```cpp
// MyEditorSubsystem.h
#pragma once
#include "EditorSubsystem.h"
#include "MyEditorSubsystem.generated.h"

UCLASS()
class MYGAMEEDITOR_API UMyEditorSubsystem : public UEditorSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

private:
    void OnMapOpened(const FString& Filename, bool bAsTemplate);
};

// MyEditorSubsystem.cpp
void UMyEditorSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    FEditorDelegates::OnMapOpened.AddUObject(this, &UMyEditorSubsystem::OnMapOpened);
}

void UMyEditorSubsystem::Deinitialize()
{
    FEditorDelegates::OnMapOpened.RemoveAll(this);
    Super::Deinitialize();
}

void UMyEditorSubsystem::OnMapOpened(const FString& Filename, bool bAsTemplate)
{
    UE_LOG(LogMyGame, Display, TEXT("Opened map %s"), *Filename);
}
```

`UEditorSubsystem` derives from `UDynamicSubsystem`; `Initialize(FSubsystemCollectionBase&)`, `Deinitialize()` and `ShouldCreateSubsystem(UObject* Outer) const` come from `USubsystem`, so always chain to `Super::`. Engine editor subsystems worth calling before writing your own:

| Subsystem | Module | Use |
|---|---|---|
| `UEditorActorSubsystem` | `UnrealEd` | `GetAllLevelActors`, `GetSelectedLevelActors`, `SetSelectedLevelActors`, `SpawnActorFromClass`, `DestroyActor` |
| `UEditorAssetSubsystem` | `UnrealEd` | `LoadAsset`, `RenameAsset`, `DuplicateAsset`, `DeleteAsset`, `SaveLoadedAsset`, `ListAssets` |
| `UAssetEditorSubsystem` | `UnrealEd` | `OpenEditorForAsset`, `FindEditorForAsset`, `CloseAllEditorsForAsset`, `GetEditorModeInfoOrderedByPriority` |
| `UEditorUtilitySubsystem` | `Blutility` | `SpawnAndRegisterTab`, `RegisterTabAndGetID`, `TryRun` |
| `ULevelEditorSubsystem` | `LevelEditor` | Level open/save/new operations |

The canonical subsystem type table (game instance, world, local player, engine, editor) lives in `ue-cpp-foundations`.
## Transactions and Editor Delegates

Every editor mutation of a `UObject` must be wrapped in a transaction and preceded by `Modify()`, or undo restores stale data:

```cpp
#include "ScopedTransaction.h"
#include "Subsystems/EditorActorSubsystem.h"

void UMyEditorSubsystem::OffsetSelection(const FVector& Delta)
{
    const FScopedTransaction Transaction(
        NSLOCTEXT("MyGameEditor", "OffsetSelection", "Offset Selection"));
    UEditorActorSubsystem* ActorSubsystem = GEditor->GetEditorSubsystem<UEditorActorSubsystem>();
    for (AActor* Actor : ActorSubsystem->GetSelectedLevelActors())
    {
        Actor->Modify();
        Actor->SetActorLocation(Actor->GetActorLocation() + Delta);
    }
}
```

`FScopedTransaction` (`ScopedTransaction.h`, `UnrealEd`) also offers `Cancel()` and `IsOutstanding()`. After a direct property write on an asset call `MarkPackageDirty()` and `PostEditChange()`.

| Delegate | Signature |
|---|---|
| `FEditorDelegates::PostUndoRedo` | `FSimpleMulticastDelegate` |
| `FEditorDelegates::OnMapOpened` | `(const FString& Filename, bool bAsTemplate)` |
| `FEditorDelegates::PreBeginPIE` / `PostPIEStarted` / `EndPIE` | `(const bool bIsSimulating)` |
| `FEditorDelegates::OnAssetPostImport` | `(UFactory*, UObject*)` |
| `FEditorDelegates::OnNewActorsPlaced` | `(UObject*, const TArray<AActor*>&)` |
| `FEditorDelegates::OnPackageDeleted` / `OnAssetsPreDelete` | `(UPackage*)` / `(const TArray<UObject*>&)` |
| `FCoreUObjectDelegates::OnObjectPropertyChanged` / `OnPreObjectPropertyChanged` | `(UObject*, FPropertyChangedEvent&)` / `(UObject*, const FEditPropertyChain&)` |
| `FCoreUObjectDelegates::OnObjectModified` | `(UObject*)` |
## Extended guidance

Detailed sections are preserved unchanged in [references/extended-guidance.md](references/extended-guidance.md) to keep the primary skill body under the 24 KB progressive-loading threshold.
