# Extended guidance: ue-materials-rendering

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Lumen and MegaLights

Lumen quality is driven from `FPostProcessSettings`: `LumenSceneDetail`, `LumenSceneLightingQuality`, `LumenSceneLightingUpdateSpeed`, `LumenFinalGatherQuality`, `LumenFinalGatherLightingUpdateSpeed`, `LumenMaxTraceDistance`, `LumenReflectionQuality`, `LumenRayLightingMode` — each with its `bOverride_*` bit. `ELumenRayLightingModeOverride` values are `Default`, `SurfaceCache`, `HitLightingForReflections`, `HitLighting`. The renderer path itself is chosen by `DynamicGlobalIlluminationMethod` and `ReflectionMethod` on the same struct.

Scalability rather than per-volume overrides is the cheaper lever: `sg.GlobalIlluminationQuality` selects a `[GlobalIlluminationQuality@N]` block in `BaseScalability.ini`. Level 1 ("Lumen Lite") switches Lumen to the irradiance-volume final gather with `r.Lumen.FinalGatherMethod=0` and a reduced surface cache; levels 2 and up use screen probe gather. From C++, `Scalability::SetQualityLevels(const FQualityLevels& QualityLevels, bool bForce = false)` in `Scalability.h`.

MegaLights renders many shadow-casting lights with stochastic sampling. Project-wide it is `URendererSettings::bEnableMegaLights` (console variable `r.MegaLights.EnableForProject`); per volume it is `FPostProcessSettings::bMegaLights` with `bOverride_bMegaLights`. Runtime CVars include `r.MegaLights.Allowed` and `r.MegaLights.HardwareRayTracing`. It needs ray-tracing data — hardware ray tracing, or software (Lumen) tracing as the fallback (`MegaLights::HasRequiredTracingData`, `Renderer/Private/MegaLights/MegaLights.cpp:541`) — replaces the other direct-lighting and shadowing paths for the lights it handles, and skips directional lights unless `r.MegaLights.DirectionalLights=1` (default 0, `MegaLights.cpp:239`).

```cpp
FPostProcessSettings& S = Volume->Settings;
S.bOverride_bMegaLights = true;
S.bMegaLights = true;
```

## Substrate

Substrate is the layered material system, enabled per project through `URendererSettings::bEnableSubstrate` (`r.Substrate`), with `r.Substrate.ProjectGBufferFormat` and `r.Substrate.ProjectClosuresPerPixel` controlling memory and closure budget. Substrate material nodes live in `Materials/MaterialExpressionSubstrate.h`.

Custom Substrate expressions build a topology tree; the 5.8 virtual to override (editor-only, inside `#if WITH_EDITOR` in `Materials/MaterialExpression.h:481`) is:

```cpp
virtual FSubstrateOperator* SubstrateGenerateMaterialTopologyTree(struct FSubstrateTranslatorDataInterface& SubstrateTranslatorData, class UMaterialExpression* Parent, int32 OutputIndex) override;
```

The static helper is `SubstrateGenerateMaterialTopologyTreeCommon`, also taking `FSubstrateTranslatorDataInterface&` first. The old overloads that took `FMaterialCompiler*` are deprecated.

## Shadows, Anti-Aliasing and Custom Depth

Virtual Shadow Maps are the default shadowing path; `r.Shadow.Virtual.Enable` gates them. Materials with World Position Offset must have WPO evaluation enabled on the component (`SetEvaluateWorldPositionOffset`) for their shadows to match.

Anti-aliasing is `URendererSettings::DefaultFeatureAntiAliasing` (`EAntiAliasingMethod`, `SceneUtils.h`); `AAM_TSR` is Temporal Super-Resolution. The runtime override is `r.AntiAliasingMethod`.

Custom depth/stencil feeds outline, X-ray and highlight post-process materials. Project setting: `URendererSettings::CustomDepthStencil` (`ECustomDepthStencil`), console variable `r.CustomDepth`. Per component:

```cpp
MeshComponent->SetRenderCustomDepth(true);
MeshComponent->SetCustomDepthStencilValue(1);   // 0-255, read as CustomStencil in a post-process material
```

## Feature Level and Shader Platform

Material query APIs take `EShaderPlatform` (`RHIShaderPlatform.h`), not `ERHIFeatureLevel::Type` (`RHIFeatureLevel.h`). Convert with `GetFeatureLevelShaderPlatform` from `RHIGlobals.h`:

```cpp
#include "RHIGlobals.h"

const ERHIFeatureLevel::Type FeatureLevel = GetWorld()->GetFeatureLevel();
const EShaderPlatform ShaderPlatform = GetFeatureLevelShaderPlatform(FeatureLevel);

if (MyMaterial->IsCompilingOrHadCompileError(ShaderPlatform))   // UMaterial* -- not on UMaterialInterface
{
    // hide the object until its shaders are ready
}
```

Usage flags are read through `GetUsageByFlag(EMaterialUsage Usage)` on `UMaterialInterface`, never by touching a `bUsedWith*` field:

```cpp
if (!MyMaterial->GetUsageByFlag(MATUSAGE_Nanite))
{
    // not authorised for Nanite meshes
}
```

`CheckMaterialUsage(EMaterialUsage)` and `CheckMaterialUsage_Concurrent(EMaterialUsage) const` set the flag and trigger a recompile when missing; `SetMaterialUsage(EMaterialUsage Usage)` is the virtual.

## Global Shaders and Render Graph

For a real HLSL pass, declare an `FGlobalShader` subclass with `DECLARE_GLOBAL_SHADER`, `SHADER_USE_PARAMETER_STRUCT` and a `BEGIN_SHADER_PARAMETER_STRUCT` block, bind it to a `.usf` with `IMPLEMENT_GLOBAL_SHADER`, and add passes to an `FRDGBuilder` with `GraphBuilder.AddPass(...)`, then submit with `GraphBuilder.Execute()`. Build.cs needs `"RenderCore"`, `"RHI"` and `"Projects"`.

Two rules cause most failures. Register the shader virtual path with `AddShaderSourceDirectoryMapping` in `StartupModule`. Give that module `"LoadingPhase": "PostConfigInit"`: with the usual `Default` phase, the global shader type registers too late and hits the "Shader type was loaded too late" `checkf` (`Shader.cpp:315`). Full compute-shader declaration, the `AddPass` form and module startup code: [references/global-shaders-rdg.md](../references/global-shaders-rdg.md).

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `Material->bUsedWithNanite` (any `bUsedWith*` field) | `Material->GetUsageByFlag(MATUSAGE_Nanite)` | `UE_DEPRECATED(5.8)` in `Materials/Material.h` (27 flags) |
| `UMaterial::bEnableExecWire` | nothing — the experiment was removed | `UE_DEPRECATED(5.8)` in `Materials/Material.h` |
| `SetMaterialUsage(bool& bNeedsRecompile, EMaterialUsage, UMaterialInterface*)` | `SetMaterialUsage(EMaterialUsage Usage)` | `UE_DEPRECATED(5.8)` in `Materials/Material.h` |
| `IsCompilingOrHadCompileError(ERHIFeatureLevel::Type)` | `IsCompilingOrHadCompileError(EShaderPlatform)` | `UE_DEPRECATED(5.7)` in `Materials/Material.h` |
| `GetMaterialResource(ERHIFeatureLevel::Type, ...)` | `GetMaterialResource(EShaderPlatform, ...)` | `UE_DEPRECATED(5.7)` in `Materials/MaterialInterface.h` |
| `GetUsedTexturesAndIndices(..., ERHIFeatureLevel::Type)` | the `EShaderPlatform` overload | `UE_DEPRECATED(5.7)` in `Materials/MaterialInterface.h` |
| `CopyScalarAndVectorParameters(Source, ERHIFeatureLevel::Type)` | `CopyScalarAndVectorParameters(Source, EShaderPlatform)` | `UE_DEPRECATED(5.7)` in `Materials/MaterialInstanceDynamic.h` |
| `GetUsedMaterialPropertyDesc(ERHIFeatureLevel::Type)` | `GetUsedMaterialPropertyDesc(EShaderPlatform)` | `UE_DEPRECATED(5.7)` in `Components/PrimitiveComponent.h` |
| `UMaterialInstance::Resource` (public render proxy) | `GetRenderProxy()` or `GetInstanceRenderProxy()` | `UE_DEPRECATED(5.8)` in `Materials/MaterialInstance.h` |
| `UMaterialExpressionTextureBase::GetSamplerTypeForTexture` | `MaterialExpressionUtils::GetSamplerTypeForTexture` | `UE_DEPRECATED(5.8)` in `Materials/MaterialExpressionTextureBase.h` |
| `UMaterialExpressionTextureBase::VerifySamplerType` | `MaterialExpressionUtils::VerifySamplerType` | `UE_DEPRECATED(5.8)` in `Materials/MaterialExpressionTextureBase.h` |
| `SubstrateGenerateMaterialTopologyTreeCommon(FMaterialCompiler*, ...)` | the `FSubstrateTranslatorDataInterface&` overload | `UE_DEPRECATED(5.8)` in `Materials/MaterialExpressionSubstrate.h` |
| `FTextureSamplingInfo CalculateTexturesSamplingInfo(UTexture*)` | the const `bool` form with an out-parameter | `UE_DEPRECATED(5.8)` in `Materials/MaterialInterface.h` |
| `IsUsingNewTranslatorPrototype()` | `IsUsingNewHLSLGenerator()` | `UE_DEPRECATED(5.8)` in `Materials/MaterialInterface.h` |
| `CreateMIDForElement` / `CreateMIDForElementFromMaterial` | `CreateDynamicMaterialInstance(ElementIndex, SourceMaterial, OptionalName)` | `DeprecatedFunction` in `Components/PrimitiveComponent.h` |
| `StaticMesh->NaniteSettings` (direct field access) | `GetNaniteSettings()` / `SetNaniteSettings()` | `UE_DEPRECATED(5.7)` in `Engine/StaticMesh.h` |
| `BL_BeforeTranslucency`, `BL_BeforeTonemapping`, `BL_AfterTonemapping` | `BL_SceneColorBeforeDOF`, `BL_SceneColorAfterDOF`, `BL_SceneColorAfterTonemapping` | `UE_DEPRECATED(5.4)` in `Engine/BlendableInterface.h` |

## Common Mistakes

**Creating a MID every frame:** each `CreateDynamicMaterialInstance` allocates a new instance and render proxy. Create once in `BeginPlay`, store it, and only call the setters afterwards.

**Holding a MID in a raw pointer:** a MID is a `UObject` and is collected as soon as nothing references it. Store it in `UPROPERTY() TObjectPtr<UMaterialInstanceDynamic>`, never a bare `UMaterialInstanceDynamic*` member or a static.

**Setting a post-process value without its override bit:** `S.BloomIntensity = 2.f;` alone is a silent no-op. Every assignment needs `S.bOverride_BloomIntensity = true;` next to it.

**Passing a feature level where a shader platform is expected:** the `ERHIFeatureLevel::Type` overloads of `GetMaterialResource`, `IsCompilingOrHadCompileError`, `CopyScalarAndVectorParameters` and `GetUsedMaterialPropertyDesc` are deprecated. Convert once with `GetFeatureLevelShaderPlatform(GetWorld()->GetFeatureLevel())`.

**Reading a `bUsedWith*` field:** those members are deprecated. `GetUsageByFlag(EMaterialUsage)` is the only supported read, `SetMaterialUsage(EMaterialUsage)` the only supported write.

**Expecting double precision from `SetVectorParameterValue`:** the `FVector`/`FVector4` overloads are inline conveniences that convert to `FLinearColor` (float) (`Materials/MaterialInstanceDynamic.h:112-113`). Use `SetDoubleVectorParameterValue(FName, FVector4)` when the material reads a double-precision vector.

**Replicating a MID:** MIDs are client-local objects. Replicate the scalar/vector values and rebuild the MID's state in an `OnRep` on each client.

**Expecting a static switch to change at runtime:** static parameters bake into the shader permutation. Make a `UMaterialInstanceConstant` per permutation and parent the MID to the right one.

**Calling `ReadRenderTargetPixel` in `Tick`:** it flushes rendering commands and stalls the pipeline. Keep readbacks to editor tools, or use `FRHIGPUTextureReadback`.

**Leaving `bCaptureEveryFrame` on:** a `USceneCaptureComponent2D` that captures every frame renders the scene a second time. Turn it off and call `CaptureScene()` when the target actually changes.

## Related Skills

- `ue-niagara-effects` — Niagara systems, emitter parameters and the material usage flags particles require
- `ue-procedural-generation` — PCG and runtime mesh generation that assigns these materials
- `ue-actor-component-architecture` — component setup, attachment and lifetime for the components used here
- `ue-ui-umg-slate` — `MD_UI` materials, widget brushes and rendering UMG into a render target
- `ue-sequencer-cinematics` — animating material parameters and post-process settings from sequences
- `ue-testing-debugging` — profiling, `stat` commands, Insights and GPU capture workflows
- `ue-data-assets-tables` — data assets and tables that drive material and rendering configuration
- `ue-cpp-foundations` — `UObject` lifetime, `UPROPERTY`, `TObjectPtr` and garbage collection
