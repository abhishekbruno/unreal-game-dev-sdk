# Extended guidance: ue-editor-tools

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Editor Modes

`UEdMode` (`Tools/UEdMode.h`, `UnrealEd`) is the mode base class. Every `UEdMode` subclass is discovered automatically by `UAssetEditorSubsystem::RegisterEditorModes` once all module loading phases complete — fill `Info` in the constructor and do not call a registry.

```cpp
// MyEditorMode.h
#pragma once
#include "Tools/UEdMode.h"
#include "MyEditorMode.generated.h"

UCLASS()
class MYGAMEEDITOR_API UMyEditorMode : public UEdMode
{
    GENERATED_BODY()

public:
    static const FEditorModeID EM_MyEditorMode;
    UMyEditorMode();

    virtual void Enter() override;
    virtual void Exit() override;
    virtual void ModeTick(float DeltaTime) override;
    virtual void CreateToolkit() override;
    virtual bool UsesToolkits() const override;
};
```

- Set `Info = FEditorModeInfo(EM_MyEditorMode, DisplayName, FSlateIcon(...), /*InVisibility=*/true)` in the constructor; `Info` is a protected `UEdMode` member. `Enter()` and `Exit()` must call `Super::`.
- Interactive tools: from `Enter()`, call `RegisterTool(TSharedPtr<FUICommandInfo> UICommand, FString ToolIdentifier, UInteractiveToolBuilder* Builder, EToolsContextScope ToolScope = EToolsContextScope::Default)`. `GetInteractiveToolsContext(EToolsContextScope)` returns the `UEditorInteractiveToolsContext`; the mode's own context object is a `UEdModeInteractiveToolsContext`.
- Viewport input (`MouseMove`, `InputKey`, `HandleClick`, `InputDelta`, `Tick`) comes from implementing `ILegacyEdModeViewportInterface` (`Tools/LegacyEdModeInterfaces.h`). `Render` and `DrawHUD` come from `ILegacyEdModeWidgetInterface`; `UBaseLegacyWidgetEdMode` implements both and forwards to an `FLegacyEdModeWidgetHelper` returned by your `CreateWidgetHelper()`.
- Activate with `GLevelEditorModeTools().ActivateMode(UMyEditorMode::EM_MyEditorMode)`; query with `IsModeActive` / `GetActiveScriptableMode`; leave with `DeactivateMode`.
- `FEdMode` (`EdMode.h`) is the legacy shared-pointer mode; it derives from `FLegacyEdModeWidgetHelper` and is registered through `FEditorModeRegistry::Get().RegisterMode<T>(...)` / `UnregisterMode(...)`. Write new modes as `UEdMode`.

Full mode implementation with a toolkit: [editor-module-setup.md](../references/editor-module-setup.md).

## Asset Types Factories and Thumbnails

`UAssetDefinition` (module `AssetDefinition`, header `AssetDefinition.h`) is the Content Browser integration point in 5.8. Derive from `UAssetDefinitionDefault` (`AssetDefinitionDefault.h`, `UnrealEd`) so `OpenAssets` already opens a generic `FSimpleAssetEditor` (`AssetDefinitionDefault.cpp:16-25`). Definitions are discovered from their CDOs — no registration call.

Override `FText GetAssetDisplayName() const`, `FLinearColor GetAssetColor() const`, `TSoftClassPtr<UObject> GetAssetClass() const` and `TConstArrayView<FAssetCategoryPath> GetAssetCategories() const`; override `EAssetCommandResult OpenAssets(const FAssetOpenArgs& OpenArgs) const` only when the default toolkit routing is not what you want.

`EAssetCategoryPaths` supplies `Basic`, `Animation`, `Audio`, `Blueprint`, `Cinematics`, `Data`, `Foliage`, `FX`, `Gameplay`, `AI` and more; nest with `FAssetCategoryPath(EAssetCategoryPaths::Gameplay, INVTEXT("My Game"))`. Context-menu entries for the type are added through `UToolMenus` extensions of `ContentBrowser.AssetContextMenu`, not through the definition class.

`FAssetTypeActions_Base` (`AssetTypeActions_Base.h`, module `AssetTools`) with `IAssetTools::RegisterAssetTypeActions` / `UnregisterAssetTypeActions` still compiles, but `IAssetTypeActions` members are being deprecated in favour of the definition system. Use `UAssetDefinition` for new types.

- **Factory**: a `UFactory` subclass in the editor module sets `SupportedClass`, `bCreateNew`, `bEditAfterNew` in its constructor and overrides `FactoryCreateNew(UClass*, UObject*, FName, EObjectFlags, UObject*, FFeedbackContext*)`. It is auto-discovered; no registration.
- **Thumbnail**: subclass `UThumbnailRenderer`, override `Draw(UObject*, int32 X, int32 Y, uint32 Width, uint32 Height, FRenderTarget*, FCanvas*, bool bAdditionalViewFamily)`, then `UThumbnailManager::Get().RegisterCustomRenderer(UMyDataAsset::StaticClass(), UMyThumbnailRenderer::StaticClass())` in `StartupModule` and `UnregisterCustomRenderer(...)` in `ShutdownModule`.
- **Queries**: build an `FARFilter` (`AssetRegistry/ARFilter.h`) with `ClassPaths`, `PackagePaths`, `bRecursiveClasses`, `bRecursivePaths` and pass it to `IAssetRegistry::GetAssets(const FARFilter&, TArray<FAssetData>&, bool bSkipARFilteredAssets = true)`.

Full definition, factory and thumbnail implementations: [editor-module-setup.md](../references/editor-module-setup.md).

## Asset Editor Toolkits

`FAssetEditorToolkit` (`Toolkits/AssetEditorToolkit.h`) hosts a tabbed editor window. `GetToolkitFName`, `GetBaseToolkitName` and `GetWorldCentricTabPrefix` are pure virtual; your init function builds a layout with `FTabManager::NewLayout` and calls `InitAssetEditor(Mode, InitToolkitHost, AppIdentifier, StandaloneDefaultLayout, bCreateDefaultStandaloneMenu, bCreateDefaultToolbar, ObjectToEdit)`.

Find or focus an open editor with `IAssetEditorInstance* Instance = GEditor->GetEditorSubsystem<UAssetEditorSubsystem>()->FindEditorForAsset(Asset, /*bFocusIfOpen=*/false);` then `Instance->FocusWindow(Asset)` or `Instance->CloseWindow(EAssetEditorCloseReason::AssetEditorHostClosed)`.

## Data Validation

`UEditorValidatorBase` ships in the DataValidation plugin (enabled by default; module `DataValidation`, `LoadingPhase: PreDefault`). Validators are discovered from their CDOs; override `CanValidateAsset_Implementation(const FAssetData& InAssetData, UObject* InObject, FDataValidationContext& InContext) const` and `ValidateLoadedAsset_Implementation(const FAssetData& InAssetData, UObject* InAsset, FDataValidationContext& Context)`. Run headless with `UnrealEditor-Cmd <Project>.uproject -run=DataValidation`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `FEditorStyle::Get()`, `FEditorStyle::GetBrush/GetFontStyle` | `FAppStyle::Get()`, `FAppStyle::GetBrush/GetFontStyle` | `UE_DEPRECATED(5.1)` in `Editor/EditorStyle/Public/EditorStyleSet.h` |
| `IPropertyHandle::CreatePropertyNameWidget(Name, ToolTip, bDisplayResetToDefault, ...)` | `CreatePropertyNameWidget(NameOverride, ToolTipOverride)` | `UE_DEPRECATED(5.0)` in `PropertyEditor/Public/PropertyHandle.h:641` |
| `UAssetActionUtility::GetSupportedClass()` / `UActorActionUtility::GetSupportedClass()` | `SupportedClasses` array + `GetSupportedClasses()` | `UE_DEPRECATED(5.2)` in `Blutility/Classes/AssetActionUtility.h:69`, `ActorActionUtility.h:24` |
| `IAssetEditorInstance::CloseWindow()` (no arguments) | `CloseWindow(EAssetEditorCloseReason)` | `UE_DEPRECATED(5.3)` in `UnrealEd/Public/Subsystems/AssetEditorSubsystem.h:62` |
| `FAssetEditorToolkit::OnRequestClose()` (no arguments) | `OnRequestClose(EAssetEditorCloseReason)` | `UE_DEPRECATED(5.3)` in `UnrealEd/Public/Toolkits/AssetEditorToolkit.h:435` |
| `UEditorValidatorBase::CanValidateAsset_Implementation(UObject*)`, `ValidateLoadedAsset_Implementation(UObject*, TArray<FText>&)` | overloads taking `(const FAssetData&, UObject*, FDataValidationContext&)` | `UE_DEPRECATED("5.4")` in `DataValidation/Public/EditorValidatorBase.h:125,130` |
| `IDetailLayoutBuilder::GetDetailsView()` | `GetDetailsViewSharedPtr()` | `UE_DEPRECATED(5.5)` in `PropertyEditor/Public/DetailLayoutBuilder.h:63,74` |
| `IDetailTreeNode::GetNodeDetailsView()` | `GetNodeDetailsViewSharedPtr()` | `UE_DEPRECATED(5.5)` in `PropertyEditor/Public/IDetailTreeNode.h:128` |
| `IAssetTypeActions::GetThumbnailOverlay` | `UAssetDefinition` + `GetThumbnailActionOverlay` | `UE_DEPRECATED(5.5)` in `Developer/AssetTools/Public/IAssetTypeActions.h:122` |
| `FEditorModeRegistry::GetModeInfo` iteration helpers, `OnRegisteredModesChanged` | `UAssetEditorSubsystem::GetEditorModeInfoOrderedByPriority`, `FindEditorModeInfo`, `OnEditorModesChanged` | `UE_DEPRECATED(4.26)` in `UnrealEd/Public/EditorModeRegistry.h:98,104,141` |
| `UEdModeInteractiveToolsContext::UsesDragTools()` / `OnRegisterViewportInteractions()` | `UsesViewportInteractions()` / `OnBuildViewportInteractions()` (experimental) | `UE_DEPRECATED(5.8)` in `UnrealEd/Public/Tools/EdModeInteractiveToolsContext.h:427,441` |
| `FEditorModeTools::GetOverrideCursorVisibility(bool&, bool&, bool)` (by-value `bSoftwareCursorVisible`) | `GetCursorVisibilityOverride(bool&, bool&, bool&)` | `UE_DEPRECATED(5.8)` in `UnrealEd/Public/EditorModeManager.h:321` |

## Common Mistakes

**Editor headers in a Runtime module:** `UnrealEd`, `PropertyEditor`, `Blutility` and `ToolMenus` are editor-only and are not linked into packaged builds, so a Runtime module that depends on them unconditionally fails to package (UBT throws `BuildException`, `UnrealEd.Build.cs:12-14`). Put the code in `MyGameEditor`; use `#if WITH_EDITOR` only for runtime-class hooks such as `PostEditChangeProperty`.

**`IMPLEMENT_MODULE` before the class exists:** the macro must follow the `FMyGameEditorModule` declaration and both function definitions — put it at the end of the `.cpp`.

**Register without unregister:** every `RegisterCustomClassLayout`, `RegisterCustomPropertyTypeLayout`, `RegisterCustomRenderer` and `RegisterStartupCallback` needs its pair in `ShutdownModule`, guarded by `FModuleManager::Get().IsModuleLoaded(...)`. Missing pairs crash on Live Coding reload.

**Editing a `UObject` without a transaction:** always `FScopedTransaction` plus `Object->Modify()` before the write.

**Calling `FEditorModeRegistry::RegisterMode` for a `UEdMode`:** `UEdMode` subclasses are auto-registered from their CDOs; the registry is only for `FEdMode`.

**Raw `this` captured in a Slate lambda:** capture `TWeakPtr`/`TWeakObjectPtr` and pin before use — detail-panel widgets outlive the customization object.

**`ForceRefreshDetails()` on every value change:** it destroys and rebuilds the layout. Call it only when the row structure changes; drive values with `TAttribute` and `_Lambda` bindings.

**Touching `GEditor` in `StartupModule` at `LoadingPhase: Default`:** project modules at `Default` load before the editor engine exists; defer through `UToolMenus::RegisterStartupCallback` / `FCoreDelegates::GetOnPostEngineInit()` (the `OnPostEngineInit` member is `UE_DEPRECATED(5.8)`, `CoreDelegates.h:240`), or load at `PostEngineInit`.

## Related Skills

- `ue-module-build-system` — `.Build.cs` syntax, module types, public vs private dependencies, plugin descriptors
- `ue-cpp-foundations` — `UCLASS`/`UPROPERTY`/`UFUNCTION` specifiers, canonical subsystem type table, `UObject` lifecycle
- `ue-ui-umg-slate` — Slate widget fundamentals (`SNew`, `TAttribute`, `FReply`, compound widgets) used by every custom row
- `ue-data-assets-tables` — `UDataAsset`, `UPrimaryDataAsset` and `UDataTable` types that these editors and definitions wrap
- `ue-testing-debugging` — `UE_LOG` categories and verbosity, automation tests for editor code, Insights profiling
- `ue-actor-component-architecture` — actor and component classes whose details panels you customize
- `ue-project-context` — writing and consuming `.agents/ue-project-context.md`
- `ue-blueprint-cpp-interop` — exposing C++ to Blueprint: UFUNCTION/UPROPERTY meta keys, latent actions and async nodes
