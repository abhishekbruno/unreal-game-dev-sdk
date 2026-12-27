# Extended guidance: ue-sequencer-cinematics

> Preserved from `SKILL.md` during ARC 04.2 skill-length remediation. Content is unchanged; relative links were adjusted for this `references/` location.

## Movie Render Graph

Movie Render Graph is production-ready in 5.8 and is the path to prefer for new work. A `UMovieGraphConfig` is a node graph of `UMovieGraphNode` subclasses (`UMovieGraphSettingNode` for settings, `UMovieGraphRenderPassNode` for passes, `UMovieGraphGlobalOutputSettingNode` for resolution and output paths); `UMovieGraphPipeline` executes it through `Initialize(UMoviePipelineExecutorJob*, const FMovieGraphInitConfig&)`.

Runtime rendering goes through `UMoviePipelineQueueEngineSubsystem`, a `UEngineSubsystem` in `MovieRenderPipelineCore`. The editor-facing `UMoviePipelineQueueSubsystem` is a `UEditorSubsystem` in `MovieRenderPipelineEditor` and **cannot be referenced from runtime code** — doing so breaks a packaged build.

```cpp
#include "MoviePipelineQueueEngineSubsystem.h"
#include "MoviePipelineQueue.h"
#include "Graph/MovieGraphConfig.h"

UMoviePipelineQueueEngineSubsystem* RenderSubsystem =
    GEngine->GetEngineSubsystem<UMoviePipelineQueueEngineSubsystem>();
if (!RenderSubsystem || RenderSubsystem->IsRendering())
{
    return;
}

UMoviePipelineExecutorJob* Job = RenderSubsystem->AllocateJob(ShotSequence);
Job->JobName = TEXT("Shot_0010");
Job->Map     = FSoftObjectPath(GetWorld());
Job->SetGraphPreset(RenderGraphAsset);          // UMovieGraphConfig*

RenderSubsystem->OnRenderFinished.AddDynamic(this, &AMyRenderDirector::HandleRenderFinished);
RenderSubsystem->RenderJob(Job);
```

`AllocateJob` clears the queue, so it renders exactly one job; for a batch call `GetQueue()->AllocateNewJob(UMoviePipelineExecutorJob::StaticClass())` per job and then `RenderQueueWithExecutor(UMoviePipelineInProcessExecutor::StaticClass())`. Custom executors subclass `UMoviePipelineExecutorBase` (override `Execute_Implementation` and `IsRendering_Implementation`) or `UMoviePipelineLinearExecutorBase`, which already walks the queue and leaves `Start(const UMoviePipelineExecutorJob*)` to you.

Render layers are a world feature: `UMovieGraphRenderLayerSubsystem` is a `UWorldSubsystem` reached with `UMovieGraphRenderLayerSubsystem::GetFromWorld(World)`, holding `UMovieGraphRenderLayer` objects. Add modifiers with `UMovieGraphRenderLayer::AddLayerModifier(UMovieGraphModifierBase*)`, read them with `GetLayerModifiers()` (Blueprint only — not exported from the `MinimalAPI` class, `Graph/MovieGraphRenderLayerSubsystem.h:1216`), drop them with `RemoveLayerModifier()`, and switch layers with `SetActiveRenderLayerByName` or `ClearActiveRenderLayer`.

**Legacy Movie Render Queue** — still shipped and supported, but not the default for new graphs. `UMoviePipeline` is the executing object, configured by a `UMoviePipelinePrimaryConfig` holding `UMoviePipelineSetting` objects, reached with `FindOrAddSettingByClass` / `FindSettingByClass`. `UMoviePipelineOutputSetting` lives in `MovieRenderPipelineCore` (`OutputDirectory`, `FileNameFormat`, `OutputResolution`, `bUseCustomFrameRate`, `OutputFrameRate`, `ZeroPadFrameNumbers`); the passes and containers (`UMoviePipelineDeferredPassBase`, `UMoviePipelineImageSequenceOutput_PNG`, `UMoviePipelineImageSequenceOutput_EXR`) live in `MovieRenderPipelineRenderPasses`, which must be added to Build.cs separately. A job is either graph-configured (`SetGraphPreset`, `IsUsingGraphConfiguration()`) or legacy-configured (`SetConfiguration`, `IsUsingBasicConfiguration()`) — never both.

`DaySequence` (Experimental in 5.8) builds on MovieScene for time-of-day; it is a separate asset type and the APIs above do not transfer to it unchanged.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `SeqActor->SequencePlayer` | `SeqActor->GetSequencePlayer()` | `UE_DEPRECATED(5.4)` in `LevelSequenceActor.h:86` |
| `SeqActor->bAutoPlay` | `SeqActor->PlaybackSettings.bAutoPlay` | `bAutoPlay_DEPRECATED` in `LevelSequenceActor.h:109` |
| non-const `MovieScene->GetBindings()` | const `GetBindings()` | `UE_DEPRECATED(5.7)` in `MovieScene.h:782` |
| `FMovieSceneBinding::GetName` / `SetName` | `FMovieScenePossessable::GetName`, `FMovieSceneSpawnable::GetName` | `UE_DEPRECATED(5.7)` in `MovieSceneBinding.h:89` |
| `MovieScene->GetSoloNodes()` / `GetMuteNodes()` | `FindDecoration` | `UE_DEPRECATED(5.7)` in `MovieScene.h:978` |
| `MovieScene->OnChannelChanged()` | `OnChannelChangedWithTime()` | `UE_DEPRECATED(5.8)` in `MovieScene.h:993` |
| `RenderLayer->AddModifier()` / `GetModifiers()` / `RemoveModifier()` | `AddLayerModifier()` / `GetLayerModifiers()` / `RemoveLayerModifier()` | `UE_DEPRECATED(5.7)` in `Graph/MovieGraphRenderLayerSubsystem.h:1204-1218` |
| `ConditionGroup->Evaluate()` | `EvaluateActorsAndComponents()` | `UE_DEPRECATED(5.6)` in `Graph/MovieGraphRenderLayerSubsystem.h:817` |
| `GetEffectiveOutputResolution()` | `GetOverscannedResolution()` | `UE_DEPRECATED(5.6)` in `MoviePipelineBlueprintLibrary.h:154` |
| `GameModeOverride` | `SoftGameModeOverride` | `UE_DEPRECATED(5.5)` in `MoviePipelineGameOverrideSetting.h:77` |
| `RendererName` member | `GetRendererName()` | `UE_DEPRECATED(5.7)` in `Graph/Nodes/MovieGraphBurnInNode.h:43` |
| `Section->Parameters.TimeScale = 1.0` | `Parameters.TimeScale.Set(1.0)` | explicit ctor, `Variants/MovieSceneTimeWarpVariant.h:66` |

## Common Mistakes

**`UFUNCTION` on a free function for an event track:** a `UFUNCTION` is only legal inside a `UCLASS` or `USTRUCT` body, and Sequencer calls event endpoints on the director instance. Put the endpoint on a `ULevelSequenceDirector` subclass, with no parameters or one object parameter.

**Endpoint with the wrong signature:** `void Foo(FName Tag, int32 Index)` will never bind. The engine accepts no parameters, or one pass-by-value object/interface parameter, and no return value.

**Nothing fires in the Sequencer preview:** non-game worlds skip endpoints whose `UFUNCTION` lacks `CallInEditor`.

**Binding after `Play()`:** frame 0 has already evaluated against the asset binding. Call `SetBindingByTag` or `SetBinding` on the `ALevelSequenceActor` before `Play()`.

**Losing the spawned actor:** `CreateLevelSequencePlayer` hands back a raw `ALevelSequenceActor*`. Store it and the player in `UPROPERTY()` members or they are garbage collected mid-cutscene.

**Camera never returns to the player:** the camera cut track restores the previous view target only when its section resolves to Restore State (Level Sequences default to it, `DefaultCompletionMode=RestoreState` in `BaseEngine.ini`; restore in `MovieSceneCameraCutGameHandler.cpp:115-124`), and cinematic mode is undone on stop (`LevelSequencePlayer.cpp:177`). With a Keep State section, `ForceKeepState` or `bPauseAtEnd`, handle `OnFinished` and call `PC->SetViewTargetWithBlend(PC->GetPawn(), 0.5f, VTBlend_Cubic)` yourself.

**Skipping leaves actors mid-pose:** set `Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState`, or call `SetCompletionModeOverride`, before `Stop()`.

**Touching `UMoviePipelineQueueSubsystem` from game code:** it is a `UEditorSubsystem` in `MovieRenderPipelineEditor`. Runtime renders use `UMoviePipelineQueueEngineSubsystem` from `MovieRenderPipelineCore`.

**Mixing graph and legacy config on one job:** `SetGraphPreset` and `SetConfiguration` are mutually exclusive. Check `IsUsingGraphConfiguration()` before assuming `GetConfiguration()` is valid.

**Frame-rate confusion:** `SetFrameRange` uses display-rate frames, while `UMovieSceneSubSection` offsets and `UMovieScene::GetPlaybackRange` use tick-resolution frames. Convert with `GetDisplayRate()` and `GetTickResolution()`.

**Assuming camera cuts replicate:** cuts are evaluated per client. Use `SetReplicatePlayback(true)`, or `AReplicatedLevelSequenceActor`, so the server drives playback time and each client applies its own cut.

## Related Skills

- `ue-animation-system` — skeletal animation assets, montages and anim notifies that sequence animation tracks play
- `ue-gameplay-cameras` — gameplay cameras, camera modifiers, camera shakes and view-target blending outside Sequencer
- `ue-audio-system` — the sound assets, submixes and attenuation behind sequence audio tracks
- `ue-niagara-effects` — particle systems a cinematic triggers or that a sequence keys
- `ue-materials-rendering` — post process, Lumen and material setup that render passes capture
- `ue-actor-component-architecture` — spawning and owning the actors a sequence possesses
- `ue-world-level-streaming` — streaming levels in before a cutscene and Data Layer state during a render
