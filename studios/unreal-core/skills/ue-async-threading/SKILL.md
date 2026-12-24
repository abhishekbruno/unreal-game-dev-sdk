---
name: ue-async-threading
description: "Use when offloading work off the game thread, dispatching results back to it, running data-parallel loops, or scheduling timers and tickers in UE C++. Also use when the user mentions 'UE::Tasks::Launch', 'FPipe', 'FTaskEvent', 'AsyncTask', 'Async()', 'TFuture', 'TPromise', 'ParallelFor', 'FRunnable', 'FAsyncTask', 'FCriticalSection', 'FRWLock', 'UE::FMutex', 'TMpscQueue', 'IsInGameThread', 'FTSTicker', 'SetTimer', 'thread safety'. For async asset loading, see ue-data-assets-tables; for smart pointers and GC lifetime, see ue-cpp-foundations."
---

## Antigravity & SDK V2 Execution Contract

- **Studio:** `unreal-core`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Adapted from `quodsoler/unreal-engine-skills` (`MIT License`, Copyright (c) 2025 quodsoler)
- **Associated Capability IDs:** `async-task-graph-patterns`
- **Discovery & Invocation:** Discover capabilities before execution via `uesdk capabilities list` or the `sdk-mcp` gateway (`list_capabilities`, `inspect_capability`). Do not assume live Unreal write execution for `KNOWLEDGE_ONLY` capabilities.
- **Safety & Approval:** Never issue unguarded Unreal mutations. Route scene, asset, and Blueprint writes through the Rust `sdk-mcp` execution gateway and `unreal-antigravity-bridge` with project identity verification, dirty-package checks, and explicit operator approval.
- **Verification & Failure Handling:** After any mutation or C++/Python build step, verify saved packages on disk, editor readback, or bounded PIE telemetry. On identity mismatch, dirty-world block, or timeout, abort cleanly without replaying uncertain writes.

# UE Async and Threading

Target engine: **UE 5.8**. APIs below are verified against the 5.8 headers; older forms are listed under "Deprecated — do not use".

This skill covers moving work off the game thread and bringing results back: the `UE::Tasks` system (`Tasks/Task.h`, `Tasks/Pipe.h`), `Async`/`TFuture` (`Async/Async.h`, `Async/Future.h`), thread-pool `FAsyncTask` (`Async/AsyncWork.h`), `ParallelFor`, dedicated `FRunnable` threads, locks and lock-free queues, `FTSTicker` and `FTimerManager`. Everything except timers is in the `Core` module; `FTimerManager` is in `Engine`; `ENQUEUE_RENDER_COMMAND` is in `RenderCore`. Build.cs: `PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine" });` and add `"RenderCore"` only when enqueuing render commands.

## Context

Read `.agents/ue-project-context.md` if it exists (module names, conventions, enabled plugins, GAS/networking setup). Do not stop if it is missing.

Identify the area from the request and the codebase. Ask only when two plausible readings would produce different code.

| Request is about… | Go to |
|---|---|
| Which API fits | [Pattern Selection](#pattern-selection) |
| One-shot background work, chaining, prerequisites, events | [UE::Tasks](#uetasks) |
| Serializing access to a resource without a dedicated thread | [FPipe and FTaskConcurrencyLimiter](#fpipe-and-ftaskconcurrencylimiter) |
| Futures, promises, dispatch to the game thread | [Async, TFuture and AsyncTask](#async-tfuture-and-asynctask) |
| Reusable pooled work unit | [FAsyncTask and FAutoDeleteAsyncTask](#fasynctask-and-fautodeleteasynctask) |
| Data-parallel loops | [ParallelFor](#parallelfor) |
| Long-lived dedicated thread | [FRunnable and FRunnableThread](#frunnable-and-frunnablethread) |
| Locks, events, atomics, queues, shared pointers | [Synchronization](#synchronization) |
| Per-frame callbacks and delayed calls | [Tickers and Timers](#tickers-and-timers) |
| UObject, GC and render-thread rules | [Thread Safety Rules](#thread-safety-rules) |
| Old forms | [Deprecated — do not use](#deprecated--do-not-use) |

## Threading Model

| Thread | Check | Owns |
|---|---|---|
| Game thread | `IsInGameThread()` (`CoreGlobals.h`) | All UObject access, Blueprint, gameplay, timers, tickers |
| Render thread | `IsInRenderingThread()` | Scene proxies, render commands (`ENQUEUE_RENDER_COMMAND`) |
| RHI thread | `IsInRHIThread()` | GPU command submission |
| Worker threads | none | `UE::Tasks` scheduler, TaskGraph `AnyThread`, `ParallelFor` |
| Thread pools | none | `GThreadPool`, `GBackgroundPriorityThreadPool`, `GIOThreadPool`; `GLargeThreadPool` only `WITH_EDITOR` (`Misc/QueuedThreadPool.h`) |

Golden rule: UObjects are game-thread-only. Compute off-thread on plain data, then apply results on the game thread through a `TWeakObjectPtr` (see [Thread Safety Rules](#thread-safety-rules)).

## Pattern Selection

| Need | Use | Result |
|---|---|---|
| One-shot background work, dependencies, chaining | `UE::Tasks::Launch` | `TTask<T>` |
| Run a lambda on the game thread from anywhere | `AsyncTask(ENamedThreads::GameThread, ...)` | none |
| Future-style result with execution-context choice | `Async(EAsyncExecution, ...)` | `TFuture<T>` |
| Serialize tasks touching one resource (FIFO) | `UE::Tasks::FPipe` | `TTask<T>` |
| Cap how many tasks run at once | `UE::Tasks::FTaskConcurrencyLimiter` | none |
| Reusable pooled work unit with owner-managed lifetime | `FAsyncTask<T>` / `FAutoDeleteAsyncTask<T>` | via `GetTask()` |
| Data-parallel loop, caller blocks | `ParallelFor` | none |
| Long-lived thread (socket, file watcher, sim loop) | `FRunnable` + `FRunnableThread::Create` | manual |
| Per-frame callback outside an Actor tick | `FTSTicker::GetCoreTicker().AddTicker` | handle |
| Delayed or repeating call on the game thread | `FTimerManager::SetTimer` | `FTimerHandle` |

## UE::Tasks

```cpp
#include "Tasks/Task.h"
// Tasks/Task.h:299
template<typename TaskBodyType>
UE::Tasks::TTask<TInvokeResult_T<TaskBodyType>> Launch(const TCHAR* DebugName, TaskBodyType&& TaskBody,
    ETaskPriority Priority = ETaskPriority::Normal,
    EExtendedTaskPriority ExtendedPriority = EExtendedTaskPriority::None,
    ETaskFlags Flags = ETaskFlags::None);
// Tasks/Task.h:324 — same, with a prerequisites collection as the third parameter
template<typename TaskBodyType, typename PrerequisitesCollectionType>
UE::Tasks::TTask<TInvokeResult_T<TaskBodyType>> Launch(const TCHAR* DebugName, TaskBodyType&& TaskBody,
    PrerequisitesCollectionType&& Prerequisites,
    ETaskPriority Priority = ETaskPriority::Normal,
    EExtendedTaskPriority ExtendedPriority = EExtendedTaskPriority::None,
    ETaskFlags Flags = ETaskFlags::None);
```

```cpp
using namespace UE::Tasks;

TArray<int32> Data;
TTask<int32> Sum = Launch(UE_SOURCE_LOCATION, [Data]() { return ComputeSum(Data); });

// Prerequisites: TaskB runs after TaskA completes. Handles are copyable; GetResult() is non-const.
TTask<FVector> TaskA = Launch(UE_SOURCE_LOCATION, []() { return FVector(1.f, 2.f, 3.f); });
TTask<void> TaskB = Launch(UE_SOURCE_LOCATION,
    [TaskA]() mutable { const FVector Pos = TaskA.GetResult(); ConsumePosition(Pos); },
    Prerequisites(TaskA), ETaskPriority::BackgroundNormal);

// Manual gate: nothing after the event starts until Trigger()
FTaskEvent Gate{ UE_SOURCE_LOCATION };
TTask<void> Gated = Launch(UE_SOURCE_LOCATION, []() { DoWork(); }, Prerequisites(Gate));
Gate.Trigger();

// Wait for a group, with timeout (Tasks/Task.h:393)
TArray<FTask> Group{ TaskB, Gated };
const bool bAllDone = Wait(Group, FTimespan::FromMilliseconds(5.0));

// Cooperative cancellation (Tasks/Task.h: FCancellationToken)
FCancellationToken Token;
Launch(UE_SOURCE_LOCATION, [&Token]() { for (int32 i = 0; i < 1000; ++i) { if (Token.IsCanceled()) { return; } Step(i); } });
Token.Cancel();

// Already-completed task holding a value (useful for uniform interfaces)
TTask<int32> Ready = MakeCompletedTask<int32>(42);
```

**Handle API** (`Tasks/Task.h:36-95`): `IsValid()`, `IsCompleted()`, `Wait()`, `Wait(FTimespan Timeout)` returns `bool`, `TryRetractAndExecute()` runs the task inline if not started, `GetResult()` waits then returns `ResultType&` (`check(IsValid())`). Free functions: `Wait(FTask&)`, `Wait(Collection, FTimespan)`, `WaitAny(Collection, Timeout)` returns the index, `Any(Collection)` returns an `FTask` completed when any input completes, `AddNested(Task)` from inside a running task so the parent is not complete until the nested one is.

**Priorities** (`Async/Fundamental/Task.h:20`, `Tasks/TaskPrivate.h:59-93`): `ETaskPriority::High | Normal (= Default) | BackgroundHigh | BackgroundNormal | BackgroundLow | Inherit`. `EExtendedTaskPriority::None | Inline | TaskEvent | GameThreadNormalPri | GameThreadHiPri | GameThreadNormalPriLocalQueue | GameThreadHiPriLocalQueue | RenderThreadNormalPri | RenderThreadHiPri | RHIThreadNormalPri | RHIThreadHiPri` (plus `LocalQueue` variants). `ETaskFlags::None | DoNotRunInsideBusyWait`. Passing `EExtendedTaskPriority::GameThreadNormalPri` runs the body on the game thread.

A legacy TaskGraph `FGraphEventRef` can be passed directly as the prerequisites argument of `Launch` (`Tasks/TaskPrivate.h:266`), and collections of them work in `WaitAny`/`Any` (`Tasks/Task.h:417, 468`), so `UE::Tasks` can wait on TaskGraph work. Full chained example: [threading-patterns.md](references/threading-patterns.md#uetasks-chain-with-ftaskevent-and-cancellation).

## FPipe and FTaskConcurrencyLimiter

`FPipe` executes its tasks one after another (FIFO when no extra prerequisites), so it replaces a dedicated thread guarding a resource. The pipe must outlive its last task; `~FPipe()` asserts `!HasWork()`.

```cpp
#include "Tasks/Pipe.h"
#include "Tasks/TaskConcurrencyLimiter.h"

UE::Tasks::FPipe SavePipe{ TEXT("SavePipe") };                       // explicit FPipe(const TCHAR* InDebugName)
UE::Tasks::TTask<void> First = SavePipe.Launch(UE_SOURCE_LOCATION, []() { WriteChunk(0); });
UE::Tasks::TTask<bool> Second = SavePipe.Launch(UE_SOURCE_LOCATION, []() { return WriteChunk(1); },
    UE::Tasks::ETaskPriority::BackgroundNormal);
const bool bInsidePipe = SavePipe.IsInContext();                     // true only while a pipe task runs on this thread
SavePipe.WaitUntilEmpty();                                           // before destroying the pipe

UE::Tasks::FTaskConcurrencyLimiter Limiter(4 /*MaxConcurrency*/, UE::Tasks::ETaskPriority::BackgroundHigh);
for (int32 Index = 0; Index < 64; ++Index)
{
    Limiter.Push(UE_SOURCE_LOCATION, [Index](uint32 Slot) { ProcessWithScratch(Index, Slot); }); // Slot in [0, MaxConcurrency)
}
Limiter.Wait();                                                      // Wait(FTimespan Timeout = FTimespan::MaxValue())
```

`FPipe::Launch(const TCHAR*, TaskBody, [Prerequisites,] ETaskPriority = Default, EExtendedTaskPriority = None, ETaskFlags = None)` (`Tasks/Pipe.h:63,90`). `FTaskConcurrencyLimiter` may be destroyed before its tasks finish; its `Wait` is satisfied once and never re-arms (`Tasks/TaskConcurrencyLimiter.h:171-212`).

## Detailed recipes

See [Unreal worker and synchronization recipes](references/unreal-worker-recipes.md).

## Thread Safety Rules

1. **Game thread only:** any `UPROPERTY` read or write, `UFUNCTION` call, `GetWorld()`, spawning, destroying, component changes, delegates on UObjects, timers, tickers. Guard entry points with `check(IsInGameThread())`.
2. **Never capture raw `UObject*` or `this` into deferred work.** Capture `TWeakObjectPtr<T>` (`UObject/WeakObjectPtrTemplates.h:25`) and resolve with `Get()` on the game thread, or build delegates with `CreateWeakLambda`.
3. **GC can run between the launch and the callback.** `FGCScopeGuard` (`UObject/GarbageCollection.h:117`) blocks GC for a scope; use it only for short read-only access from a worker, never around blocking waits.
4. **Render thread:** `ENQUEUE_RENDER_COMMAND(MyCommand)([Data](FRHICommandListImmediate& RHICmdList) { UploadOnRenderThread(RHICmdList, Data); });` (`RenderCore/Public/RenderingThread.h:1087`, module `RenderCore`); `FlushRenderingCommands()` from the game thread drains it. Check with `IsInRenderingThread()`.
5. **Shared data needs its own lock** even inside a thread-safe `TSharedPtr`; the refcount is atomic, the payload is not.
6. **Prefer lock-free hand-off:** `TMpscQueue`, `std::atomic`, double-buffering, or one `FPipe` per resource.

Full patterns, lock ordering, double buffering, `FScopedSlowTask` and sanitizer notes: [thread-safety-guide.md](references/thread-safety-guide.md). Async asset loading (`FStreamableManager::RequestAsyncLoad`) belongs to `ue-data-assets-tables`.

## Deprecated — do not use

| Do not emit | Use in 5.8 | Source |
|---|---|---|
| `FTicker::GetCoreTicker()` | `FTSTicker::GetCoreTicker()` | `FTicker` is absent from the 5.8 headers; only `FTSTicker` exists (`Containers/Ticker.h:26`) |
| `FThreadSafeCounter` | `std::atomic<int32>` | header comment "DEPRECATED. Please use `std::atomic<int32>`" (`HAL/ThreadSafeCounter.h:9`) |
| `FThreadSafeBool` | `std::atomic<bool>` | header comment "DEPRECATED" (`HAL/ThreadSafeBool.h:9`) |
| `TAtomic<T>` | `std::atomic<T>` | "planned for deprecation" (`Templates/Atomic.h:13`, `:528`); no `UE_DEPRECATED` macro yet |
| `FExternalMutex` | `TIntrusiveMutex<Params>` (`Async/IntrusiveMutex.h:60`) | `UE_DEPRECATED(5.7)` in `Async/ExternalMutex.h:73` |
| `TExternalMutex<Params>` | `TIntrusiveMutex<Params>` | `UE_DEPRECATED(5.8)` in `Async/ExternalMutex.h:23` |
| `FPlatformProcess::CreateSynchEvent(...)` | `GetSynchEventFromPool` / `ReturnSynchEventToPool`, or `FEventRef` | `UE_DEPRECATED(5.0)` in `GenericPlatform/GenericPlatformProcess.h:776` |
| `TQueue<T, EQueueMode::Mpsc>` / `EQueueMode::Spsc` | `TMpscQueue<T>` / `TSpscQueue<T>` | "planned for deprecation" (`Containers/Queue.h:11`) |
| `ParallelFor(Num, Body, bool bForceSingleThread, bool bPumpRenderingThread)` | `ParallelFor(Num, Body, EParallelForFlags)` | bool overload kept at `Async/ParallelFor.h:481`; flags form `:526` is the documented one |
| `AsyncPool(GThreadPool, ...)` | `AsyncPool(*GThreadPool, ...)` | parameter is `FQueuedThreadPool&` (`Async/Async.h:407`); the pointer form does not compile |
| `TSharedPtr<T, ESPMode::NotThreadSafe>` "because the default is not thread-safe" | `TSharedPtr<T>` — the default is `ESPMode::ThreadSafe` | `Templates/SharedPointerFwd.h:25` |
| `TGraphTask<T>` / `FGraphEventRef` for new work | `UE::Tasks::Launch` / `FTask` (recommendation, not a deprecation) | no `UE_DEPRECATED` in `Async/TaskGraphInterfaces.h`; `FGraphEventRef` still accepted as a `UE::Tasks` prerequisite (`Tasks/Task.h:360`) |

## Common Mistakes

**Touching a UObject from a worker:** GC and other game-thread writes race with you.
```cpp
// WRONG — Health is a UPROPERTY on this AMyActor
Async(EAsyncExecution::ThreadPool, [this]() { Health = ComputeHealth(); });
// RIGHT
Async(EAsyncExecution::ThreadPool, [Weak = TWeakObjectPtr<AMyActor>(this)]()
{
    const float NewHealth = ComputeHealth();
    AsyncTask(ENamedThreads::GameThread, [Weak, NewHealth]() { if (AMyActor* A = Weak.Get()) { A->ApplyResult(NewHealth); } });
});
```

**Blocking the game thread right after launching:** `Task.GetResult()` or `Future.Get()` on the next line turns async into sync. Poll `IsCompleted()`/`IsReady()` in Tick, chain with `Prerequisites`, or hop back with `AsyncTask(ENamedThreads::GameThread, Lambda)`.

**Private members in an `FNonAbandonableTask`:** `friend class FAsyncTask<T>` covers the constructor (it runs inside `FAsyncTask`), but not `GetTask().Result` read from your code. Make the result members public.

**Nested `FRWLock` acquisition:** `FRWLock` is not recursive; a read lock inside a read lock (or a write inside a read) deadlocks. Acquire once per call path or switch to `FCriticalSection`.

**Shared mutable state inside `ParallelFor`:**
```cpp
TArray<int32> Data;
// WRONG
int32 Total = 0; ParallelFor(Data.Num(), [&](int32 i) { Total += Data[i]; });
// RIGHT
std::atomic<int32> Total{ 0 }; ParallelFor(Data.Num(), [&](int32 i) { Total.fetch_add(Data[i], std::memory_order_relaxed); });
```

**Destroying an `FPipe` or `FRunnable` owner with work in flight:** call `Pipe.WaitUntilEmpty()` and `Thread->Kill(true)` before the destructor body runs; `~FPipe()` asserts `!HasWork()`.

**Blocking inside `FRunnable::Stop()`:** `Stop()` runs on the caller's thread while `Run()` is still executing; only set an atomic flag or trigger an event, then let `Kill(true)` wait.

**Raw-delegate timers on a dying actor:** `FTimerDelegate::CreateLambda([this]{})` keeps calling after `EndPlay`; use `CreateWeakLambda`/`CreateUObject` and `ClearAllTimersForObject(this)`.

## Related Skills

- `ue-cpp-foundations` — `TSharedPtr`/`TWeakObjectPtr`/`TStrongObjectPtr` semantics, GC lifetime, subsystems table
- `ue-data-assets-tables` — `FStreamableManager`, `UAssetManager`, async asset loading and soft references
- `ue-testing-debugging` — Unreal Insights task and thread traces, `stat` commands, logging, automation tests for async code
- `ue-procedural-generation` — long-running generation on `FAsyncTask`/`UE::Tasks`, `ProceduralMeshComponent` hand-off to the game thread
- `ue-mass-entity` — `ParallelForEachEntityChunk`, `EParallelExecutionFlags`, processor threading rules
- `ue-networking-replication` — RPC and replication callbacks always run on the game thread
- `ue-blueprint-cpp-interop` — exposing C++ to Blueprint: UFUNCTION/UPROPERTY meta keys, latent actions and async nodes
- `ue-niagara-effects` — Niagara systems, user parameters, data interfaces and data channels
- `ue-serialization-savegames` — USaveGame, FArchive, actor snapshots and config persistence

## Bounded offline scheduling

Use simulation_schedule_fixture for dependency, failure and cancellation tests with serial execution. Declare read and write resources and review admitted units. A pending native task requires a separately authorized UE Tasks or Mass continuation on its owning thread. See the [simulation kernel implementation report](../../../../docs/spatial-simulation-engineering/KERNEL_IMPLEMENTATION_REPORT.md) for provenance, measured constraints and offline validation.

## Advanced engineering fixtures

- simulation_execute_parallel — Bounded offline dependency waves and ordered simulation output. Runs a scoped deterministic integer fixture; no engine commands.

Use the existing operator-reviewed bridge for engine-owned operations. See the [architecture and evidence](../../../../docs/advanced-engineering/ARCHITECTURE_DECISION_RECORDS.md).
