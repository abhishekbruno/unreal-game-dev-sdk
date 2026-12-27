# Extended guidance: ue-niagara-effects

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Build Setup

```csharp
PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "Niagara", "NiagaraCore" });
```

`"NiagaraCore"` is only needed when you derive from `UNiagaraDataInterface`. Headers under `Internal/` (for example `Internal/DataInterface/NiagaraDataInterfaceStaticMesh.h`) are not includable from game modules.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `SetNiagaraVariableFloat(const FString&, float)` and every other `SetNiagaraVariable*` FString setter | `SetVariableFloat(FName, float)` and the matching `SetVariable*` FName setters | `UE_DEPRECATED(5.3)` in `Public/NiagaraComponent.h` |
| `UNiagaraDataInterface::GetFunctions(TArray<FNiagaraFunctionSignature>&)` | `GetFunctionsInternal(TArray<FNiagaraFunctionSignature>&) const` inside `#if WITH_EDITORONLY_DATA` | `UE_DEPRECATED(5.4)` in `Classes/NiagaraDataInterface.h` |
| `UNiagaraDataInterface::RequiresDistanceFieldData()` | `RequiresGlobalDistanceField()` | `UE_DEPRECATED(5.4)` in `Classes/NiagaraDataInterface.h` |
| `UNiagaraDataInterface::ReadsEmitterParticleData(const FString&)` | `GetEmitterReferencesByName()` | `UE_DEPRECATED(5.4)` in `Classes/NiagaraDataInterface.h` |
| `UNiagaraDataInterface::PostCompile()` with no arguments | the `PostCompile` overload taking the owning system | `UE_DEPRECATED(5.7)` in `Classes/NiagaraDataInterface.h` |
| `UNiagaraDataInterface::IsUsedByCPUEmitter()` / `IsUsedByGPUEmitter()` | `IsUsedWithCPUScript()` / `IsUsedWithGPUScript()` | `UE_DEPRECATED(5.3)` in `Classes/NiagaraDataInterface.h` |
| `UNiagaraComponent::GetSystemInstance()` | `GetSystemInstanceController()` | `UE_DEPRECATED(5.0)` in `Public/NiagaraComponent.h` |
| An abstract or submix-named audio data interface base class | `UNiagaraDataInterfaceAudioSpectrum` or `UNiagaraDataInterfaceAudioOscilloscope`, each with a `USoundSubmix* Submix` property | only three concrete audio DIs exist, in `Classes/NiagaraDataInterfaceAudio*.h` |
| Treating `ENCPoolMethod::FreeInPool` as a spawn argument | `None`, `AutoRelease` or `ManualRelease` | `UMETA(Hidden)` in `Public/NiagaraComponentPoolMethodEnum.h` |

## Common Mistakes

**Assuming there is no C++ event path into Niagara:** there is. Use Data Channels (`UNiagaraDataChannelLibrary`) for gameplay-to-Niagara events rather than toggling a `User.` bool and hoping the spawn script samples it on the right tick.

**Spawning a component every tick:** `SpawnSystemAtLocation` inside `Tick` creates and destroys a component per frame. Create the component once, or spawn with `ENCPoolMethod::AutoRelease` on discrete events only.

**Wrong namespace or wrong type:** `SetVariableFloat(FName("Emitter.Speed"), 300.f)` and `SetVariableVec3` on a `Color` parameter both fail silently. The author must expose the value as `User.Speed`, the setter must match the authored type, and world positions go through `SetVariablePosition` so LWC is handled.

**Ignoring the return value of a spawn call:** it is `nullptr` on dedicated servers and when the pre-cull check rejects the spawn. Null-check before touching the component.

**`UFUNCTION()` on an out-of-line definition:** the macro only has meaning inside a `UCLASS` body. A `OnSystemFinished` handler marked `UFUNCTION()` above its `.cpp` definition will not bind; declare it in the header as shown above.

**Holding a pointer to an `AutoRelease` component:** the pool reclaims it as soon as the system completes, and later access is unsafe. Use `ManualRelease` plus `ReleaseToPool()` when you need a lasting handle.

**Treating a data interface like a component:** `UpdateLUT()` is `WITH_EDITORONLY_DATA` and must be guarded, and `MarkRenderStateDirty()` does not exist — `UNiagaraDataInterface` derives from `UObject`. Array changes are picked up on the next simulation tick; curve key changes only if the curve DI has `bUseLUT` off.

## Related Skills

- `ue-materials-rendering` — particle materials, dynamic material instances, render targets fed to DIs
- `ue-actor-component-architecture` — component creation, attachment, activation and lifecycle
- `ue-animation-system` — skeletal mesh sockets, notifies and bone data that drive mesh-sampling DIs
- `ue-gameplay-abilities` — GameplayCue-driven effect spawning and ability-scoped VFX ownership
- `ue-audio-system` — sound submixes and spectrum analysis behind the audio data interfaces
- `ue-async-threading` — render-thread and task-graph rules when feeding DIs from background work
- `ue-procedural-generation` — generating the point and spline data that array and spline DIs consume
- `ue-sequencer-cinematics` — Level Sequences, playback, cine cameras and Movie Render Graph
