# Extended guidance: ue-module-build-system

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `bEnforceIWYU = true` | `IWYUSupport = IWYUSupport.Full` (already the default) | `[Obsolete("Deprecated in UE5.2 - Use IWYUSupport instead.")]` in `Configuration/Rules/ModuleRules.Obsolete.cs` |
| `bUseAVX = true` | `MinCpuArchX64 = MinimumCpuArchitectureX64.AVX2` | `[Obsolete("bUseAVX is obsolete ... replace with MinCpuArchX64")]` in `ModuleRules.Obsolete.cs` |
| `ShadowVariableWarningLevel = WarningLevel.Error` on `ModuleRules`/`TargetRules` | `CppCompileWarningSettings.ShadowVariableWarningLevel` | `[Obsolete("Deprecated in UE5.6 ...")]` in `ModuleRules.Obsolete.cs`, `TargetRules.Obsolete.cs` |
| `UnsafeTypeCastWarningLevel = ...` directly | `CppCompileWarningSettings.UnsafeTypeCastWarningLevel` | `[Obsolete("Deprecated in UE5.6 ...")]` in `ModuleRules.Obsolete.cs`, `TargetRules.Obsolete.cs` |
| `bEnableUndefinedIdentifierWarnings` / `bUndefinedIdentifierErrors` | `CppCompileWarningSettings.UndefinedIdentifierWarningLevel` | Two steps: 5.5 moved them to `UndefinedIdentifierWarningLevel` on the rules class, 5.6 moved that under `CppCompileWarningSettings`. `[Obsolete(...)]` in `ModuleRules.Obsolete.cs`, `TargetRules.Obsolete.cs` |
| `DeprecationWarningLevel = ...` on `TargetRules` | `CppCompileWarningSettings.DeprecationWarningLevel` | `[Obsolete("Deprecated in UE5.6 ...")]` in `TargetRules.Obsolete.cs` |
| `bUsesSteam = true` | Remove; the flag does nothing | `[Obsolete("Deprecated in UE5.5 - No longer used in engine.")]` in `TargetRules.Obsolete.cs` |
| `bCompileChaos`, `bUseChaos`, `bCompilePhysX`, `bCompileAPEX`, `bCompileNvCloth` | Remove; Chaos is always enabled | `[Obsolete("Deprecated in UE5.1 ...")]` in `TargetRules.Obsolete.cs` |
| `bDisableDebugInfo = true` | `DebugInfo = DebugInfoMode.None` | `[Obsolete("Deprecated in UE5.4 - Replace with TargetRules.DebugInfo")]` in `TargetRules.Obsolete.cs` |
| `bUseFastPDBLinking = true` | Remove | `[Obsolete("Deprecated in UE5.7 - No longer recommended")]` in `TargetRules.Obsolete.cs` |
| `IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_1` … `Unreal5_5` | `EngineIncludeOrderVersion.Unreal5_8` | `[Obsolete("The Unreal 5.5 include order is unsupported.")]` in `Configuration/Rules/TargetRules.cs` |
| `EngineIncludeOrderVersion.Unreal5_6` | `Unreal5_8` | `[Obsolete("... deprecated and will be unsupported in 5.9.")]` in `TargetRules.cs` |
| `"WhitelistPlatforms"`, `"BlacklistPlatforms"`, `"WhitelistTargets"` in descriptors | `"PlatformAllowList"`, `"PlatformDenyList"`, `"TargetAllowList"` | deprecated-fallback readers in `Configuration/Descriptors/ModuleDescriptor.cs` |
| `"Type": "Developer"` | `"Type": "DeveloperTool"` | "The 'Developer' module type has been deprecated in 4.24" in `ModuleDescriptor.cs` |
| `EngineIncludeOrderVersion.Latest`, `BuildSettingsVersion.Latest` in a shipped project | Pin `Unreal5_8` / `V7` | UBT doc: "Using Latest comes with a high risk of introducing compile errors" (`TargetRules.cs`) |

## Common Mistakes

**Everything in `PublicDependencyModuleNames`:** every downstream module inherits the include paths and recompiles more often. Keep a dependency private until one of your `Public/` headers needs it.

**Missing `MYGAME_API`:** the class compiles inside its own module and fails with LNK2019 from any other module. Add the macro to the class or free-function declaration, not the definition.

**`IMPLEMENT_MODULE` name mismatch:** `IMPLEMENT_MODULE(FMyModule, MyGameplay)` in a module whose `Build.cs` is `MyModule` emits the "Module name mismatch" warning (`UE_STATIC_ASSERT_WARN`, not a hard error) and, separately, fails to load in monolithic builds because the linker looks for `IMPLEMENT_MODULE_MyModule`. The second argument is the module name, not the class.

**Editor code in a runtime module:** `#include "Editor.h"` or `UnrealEd` in `PublicDependencyModuleNames` breaks `Game`, `Client` and `Server` targets. Wrap with `#if WITH_EDITOR` and `if (Target.bBuildEditor)`, or move the code to an `Editor`-type module.

**Module registered in one place only:** a module must appear in `.uproject`/`.uplugin` `Modules` *and* in `ExtraModuleNames` of each `Target.cs`; missing either gives "Could not find definition for module" or a module that never loads.

**Wrong `LoadingPhase` for registration:** asset types, custom `UClass` registrations and console variables that other modules read at `Default` must load at `PreDefault`.

**Plugin dependency not declared:** a `.uplugin` module depending on another plugin's module without a `Plugins` entry produces the UBT dependency warning and breaks when the other plugin is disabled.

**Relying on transitive includes:** a header that compiled because `Engine/World.h` happened to pull it in breaks when that engine header trims its includes under a newer `IncludeOrderVersion`. Include what you use.

**Wrong header path:** including `Actor.h` or `Engine/Actor.h` fails with C1083; the file is `GameFramework/Actor.h` under `Engine/Classes`.

## Related Skills

- `ue-cpp-foundations` — `UCLASS`/`UPROPERTY`/`UFUNCTION` specifiers, `GENERATED_BODY`, what UHT needs in public headers
- `ue-editor-tools` — editor-only modules, `UnrealEd`/`ToolMenus`/`PropertyEditor` dependencies, `UEditorSubsystem`
- `ue-testing-debugging` — `UE_LOG` categories and `bUseLoggingInShipping`, automation test modules and targets
- `ue-game-features` — Game Feature plugins, `UGameFeatureData`, `UGameFeatureAction`, Modular Gameplay
- `ue-project-context` — the `.agents/ue-project-context.md` file that records module names, targets and enabled plugins
- `ue-data-assets-tables` — UDataAsset, UDataTable, soft references, Asset Manager and async loading
