# Unreal worker and synchronization recipes

## Async, TFuture and AsyncTask

```cpp
#include "Async/Async.h"
// Async/Async.h:299
template<typename CallableType>
auto Async(EAsyncExecution Execution, CallableType&& Callable, TUniqueFunction<void()> CompletionCallback = nullptr) -> TFuture<decltype(Forward<CallableType>(Callable)())>;
// Async/Async.h:407 — takes a reference, so pass *GThreadPool
template<typename CallableType>
auto AsyncPool(FQueuedThreadPool& ThreadPool, CallableType&& Callable, TUniqueFunction<void()> CompletionCallback = nullptr, EQueuedWorkPriority InQueuedWorkPriority = EQueuedWorkPriority::Normal);
// Async/Async.h:430
template<typename CallableType>
auto AsyncThread(CallableType&& Callable, uint32 StackSize = 0, EThreadPriority ThreadPri = TPri_Normal, TUniqueFunction<void()> CompletionCallback = nullptr);
// Async/Async.h:463
CORE_API void AsyncTask(ENamedThreads::Type Thread, TUniqueFunction<void()> Function);
```

| `EAsyncExecution` (`Async/Async.h:27`) | Runs on |
|---|---|
| `TaskGraph` | Worker thread, short tasks |
| `TaskGraphMainThread` | Game thread, may run inside GC or PostLoad waits — only for code safe anywhere |
| `TaskGraphMainTick` | Game thread inside a Tick — the safe choice for delegates and UObject code |
| `Thread` | New dedicated thread, long-running or blocking I/O |
| `ThreadIfForkSafe` | As `Thread`, fork-aware |
| `ThreadPool` | `GThreadPool` |
| `LargeThreadPool` | `GLargeThreadPool`, `WITH_EDITOR` only |

```cpp
TFuture<FMyResult> Future = Async(EAsyncExecution::ThreadPool, []() { return ComputeResult(); });
if (Future.IsReady()) { UseResult(Future.Get()); }       // non-blocking check
FMyResult Copy = Future.Get();                            // blocks; does NOT invalidate (Async/Future.h:226)
Future.Next([](FMyResult Value) { UseResult(Value); });   // continuation receives the value; runs on the completing thread

TPromise<FMyResult> Promise;
TFuture<FMyResult> FromPromise = Promise.GetFuture();   // call once
Async(EAsyncExecution::Thread, [P = MoveTemp(Promise)]() mutable { P.SetValue(ComputeResult()); });

AMyActor* MyActor = FindMyActor();
AsyncTask(ENamedThreads::GameThread, [WeakActor = TWeakObjectPtr<AMyActor>(MyActor), Copy]()
{
    if (AMyActor* Actor = WeakActor.Get()) { Actor->ApplyResult(Copy); }
});
```

**`TFuture<T>`** (`Async/Future.h:210-440`): `Get()`, `IsReady()`, `IsValid()`, `Wait()`, `WaitFor(const FTimespan&)`, `WaitUntil(const FDateTime&)`, `Then(Func)` receives `TFuture<T>`, `Next(Func)` receives `T` (both move the state out and invalidate this future, `Async/Future.h:669`), `Consume()` moves the value out and invalidates, `Share()` gives `TSharedFuture<T>`, `Reset()`. **`TPromise<T>`** (`:527`): `GetFuture()`, `SetValue(const T&)`, `SetValue(T&&)`, `EmplaceValue(Args&&...)`. Continuations run on whichever thread completes the promise — hop to the game thread explicitly.

## FAsyncTask and FAutoDeleteAsyncTask

Reusable work unit on a `FQueuedThreadPool`. Subclass `FNonAbandonableTask` (`Async/AsyncWork.h:666`), implement `DoWork()` and `GetStatId()`. `FAsyncTask<T>` constructs `T` inside its own constructor, so with the `friend` declaration `T`'s constructor may be private (the engine's own example in `AsyncWork.h:26-42` does this). Members your code reads through `Task->GetTask()` must be `public`, because that access happens outside the friend.

```cpp
#include "Async/AsyncWork.h"

class FMyChunkTask : public FNonAbandonableTask
{
public:
    friend class FAsyncTask<FMyChunkTask>;
    friend class FAutoDeleteAsyncTask<FMyChunkTask>;

    explicit FMyChunkTask(TArray<int32> InInput) : Input(MoveTemp(InInput)) {}

    int32 Result = 0;

    void DoWork()
    {
        for (int32 Value : Input) { Result += Value; }
    }

    FORCEINLINE TStatId GetStatId() const
    {
        RETURN_QUICK_DECLARE_CYCLE_STAT(FMyChunkTask, STATGROUP_ThreadPoolAsyncTasks);
    }

private:
    TArray<int32> Input;
};

// Owner-managed lifetime
TArray<int32> Numbers;
FAsyncTask<FMyChunkTask>* Task = new FAsyncTask<FMyChunkTask>(MoveTemp(Numbers));
Task->StartBackgroundTask();                       // (FQueuedThreadPool* = GThreadPool, EQueuedWorkPriority = Normal, EQueuedWorkFlags = None, int64 RequiredMemory = -1, const TCHAR* DebugName = nullptr)
const bool bReady = Task->IsDone();                // poll once per frame, never spin
Task->EnsureCompletion();                          // (bool bDoWorkOnThisThreadIfNotStarted = true, bool bIsLatencySensitive = false)
const int32 Sum = Task->GetTask().Result;
delete Task;

// Fire-and-forget: deletes itself after DoWork
(new FAutoDeleteAsyncTask<FMyChunkTask>(MoveTemp(Numbers)))->StartBackgroundTask();
```

Other members (`Async/AsyncWork.h:415-558`): `StartSynchronousTask(...)` runs inline; `Cancel()` returns `true` if it was still queued; `WaitCompletionWithTimeout(float TimeLimitSeconds)`; `IsWorkDone()` is the cheap non-blocking check. Pass `GBackgroundPriorityThreadPool` as the pool for low-priority work. Full template: [threading-patterns.md](threading-patterns.md#fnonabandonabletask--fasynctask-template).

## ParallelFor

```cpp
#include "Async/ParallelFor.h"
// Async/ParallelFor.h:526, :543
inline void ParallelFor(int32 Num, TFunctionRef<void(int32)> Body, EParallelForFlags Flags = EParallelForFlags::None);
inline void ParallelFor(const TCHAR* DebugName, int32 Num, int32 MinBatchSize, TFunctionRef<void(int32)> Body, EParallelForFlags Flags = EParallelForFlags::None);
// Async/ParallelFor.h:792 — Body is called as Body(ContextType&, int32 Index)
template <typename ContextType, typename ContextAllocatorType, typename FunctionType>
inline void ParallelForWithTaskContext(const TCHAR* DebugName, TArray<ContextType, ContextAllocatorType>& OutContexts, int32 Num, int32 MinBatchSize, const FunctionType& Body, EParallelForFlags Flags = EParallelForFlags::None);
```

```cpp
TArray<UStaticMesh*> Meshes;
ParallelFor(Meshes.Num(), [&Meshes](int32 Index) { ProcessMesh(Meshes[Index]); });

ParallelFor(TEXT("ProcessMeshes"), Meshes.Num(), 64, [&Meshes](int32 Index) { ProcessMesh(Meshes[Index]); },
    EParallelForFlags::Unbalanced | EParallelForFlags::BackgroundPriority);

struct FMyScratch { TArray<FVector> Buffer; };
TArray<FMyScratch> Contexts;                                          // one per worker task, reused across iterations
ParallelForWithTaskContext(TEXT("Normals"), Contexts, Meshes.Num(), 32,
    [&Meshes](FMyScratch& Scratch, int32 Index) { Scratch.Buffer.Reset(); ComputeNormals(Meshes[Index], Scratch.Buffer); });
```

| `EParallelForFlags` (`Async/ParallelFor.h:46`) | Effect |
|---|---|
| `None` | Default |
| `ForceSingleThread` | Run sequentially on the caller (debugging) |
| `Unbalanced` | Iterations have very different costs; smaller batches |
| `PumpRenderingThread` | Caller pumps render commands while waiting |
| `BackgroundPriority` | Workers run at background priority |

Also available: `ParallelForTemplate(...)` (no `TFunctionRef` indirection, `:496`), `ParallelForWithPreWork(...)` (`:571`, run caller-side work before helping), `ParallelForWithTaskContext(OutContexts, Num, ContextConstructor, Body, Flags)` (`:722`), `ParallelForWithExistingTaskContext(TArrayView<ContextType> Contexts, Num, MinBatchSize, Body, Flags)` (`:815`). The caller participates and blocks until every iteration finishes. CVar `Async.ParallelFor.DisableOversubscription` (`GParallelForDisableOversubscription`, `Async/ParallelFor.h:43`) stops `ParallelFor` from waking extra workers.

## FRunnable and FRunnableThread

Use only for a dedicated, long-lived thread. Lifecycle on the new thread: `Init()` → `Run()` → `Exit()`. `Stop()` is called from outside by `Kill()`; it must only signal.

```cpp
// HAL/Runnable.h:32-69 — override verbatim
virtual bool Init();
virtual uint32 Run() = 0;
virtual void Stop();
virtual void Exit();
virtual class FSingleThreadRunnable* GetSingleThreadInterface();   // return a fallback for -nothreading platforms, or nullptr

// HAL/RunnableThread.h:44
static CORE_API FRunnableThread* Create(
    class FRunnable* InRunnable,
    const TCHAR* ThreadName,
    uint32 InStackSize = 0,
    EThreadPriority InThreadPri = TPri_Normal,
    uint64 InThreadAffinityMask = FPlatformAffinity::GetNoAffinityMask(),
    EThreadCreateFlags InCreateFlags = EThreadCreateFlags::None);
virtual bool Kill(bool bShouldWait = true) = 0;    // calls Stop(); with bShouldWait blocks until Run() returns
virtual void WaitForCompletion() = 0;
virtual void Suspend(bool bShouldPause = true) = 0;
virtual void SetThreadPriority(EThreadPriority NewPriority) = 0;
```

`EThreadPriority` (`GenericPlatform/GenericPlatformAffinity.h:25`): `TPri_Normal, TPri_AboveNormal, TPri_BelowNormal, TPri_Highest, TPri_Lowest, TPri_SlightlyBelowNormal, TPri_TimeCritical`. Always `Kill(true)` then `delete` the `FRunnableThread*`; killing without waiting leaks and can deadlock (header comment `HAL/RunnableThread.h:77-79`). Sleep with `FPlatformProcess::Sleep(float Seconds)` or block on an `FEventRef` instead of spinning. Full template with shutdown: [threading-patterns.md](threading-patterns.md#frunnable-subclass-template).

## Synchronization

| Need | Type | RAII guard | Header |
|---|---|---|---|
| General mutex, recursive | `FCriticalSection` (= `UE::FPlatformRecursiveMutex`) | `FScopeLock Lock(&Mutex)`; `FScopeUnlock` to release inside a scope | `HAL/CriticalSection.h:53`, `Misc/ScopeLock.h:140` |
| Many readers, one writer, not recursive | `FRWLock` (= `UE::FPlatformRWLock`) | `FReadScopeLock(FRWLock&)`, `FWriteScopeLock(FRWLock&)`, `FRWScopeLock(Lock, SLT_ReadOnly / SLT_Write)` | `HAL/CriticalSection.h:56`, `Misc/ScopeRWLock.h:92-198` |
| One-byte, non-recursive, unfair, fastest | `UE::FMutex` | `UE::TUniqueLock<UE::FMutex>`; `UE::TDynamicUniqueLock` with `UE::DeferLock` | `Async/Mutex.h:18`, `Async/UniqueLock.h:19,48`, `Async/LockTags.h:12` |
| Small recursive mutex | `UE::FRecursiveMutex` | `UE::TUniqueLock` | `Async/RecursiveMutex.h:19` |
| Small readers/writer | `UE::FSharedMutex` (`LockShared/UnlockShared`) | `UE::TSharedLock`, `UE::TUniqueLock` | `Async/SharedMutex.h:22`, `Async/SharedLock.h:21` |
| Guard any type with `Lock()/Unlock()` | `UE::TScopeLock<MutexType>` | — | `Misc/ScopeLock.h:25` |

```cpp
TArray<FVector> Points;
mutable FCriticalSection Mutex;              // mutable so const getters can lock
void Add(const FVector& P) { FScopeLock Lock(&Mutex); Points.Add(P); }

TMap<FName, FVector> Cache;
mutable FRWLock CacheLock;
FVector Read(FName Key) const { FReadScopeLock Lock(CacheLock); return Cache.FindRef(Key); }
void Write(FName Key, FVector V) { FWriteScopeLock Lock(CacheLock); Cache.Add(Key, V); }

int32 Counter = 0;
UE::FMutex SmallMutex;
void Bump() { UE::TUniqueLock Lock(SmallMutex); ++Counter; }
```

**Events:** `FEventRef Event(EEventMode::AutoReset)` (`HAL/Event.h:129-139`) is the RAII pooled `FEvent`: `Event->Trigger()`, `Event->Wait()`, `Event->Wait(uint32 WaitTimeMs)`, `Event->Reset()`. Raw pooling: `FEvent* E = FPlatformProcess::GetSynchEventFromPool(bool bIsManualReset = false)` / `FPlatformProcess::ReturnSynchEventToPool(E)` (`GenericPlatformProcess.h:786,799`). `UE::FManualResetEvent` (`Async/ManualResetEvent.h`): `Notify()`, `Wait()`, `WaitFor(FMonotonicTimeSpan)`, `Reset()`. Between tasks prefer `UE::Tasks::FTaskEvent` — waiting on it does not block a worker.

**Atomics:** `std::atomic<T>` (`<atomic>`, already included by `Templates/Atomic.h`). `FThreadSafeCounter`, `FThreadSafeBool` and `TAtomic` are marked deprecated in their headers (see [Deprecated](#deprecated--do-not-use)). Use `std::memory_order_relaxed` for pure flags and counters, `acquire`/`release` when the atomic publishes other data.

**Queues:** `TMpscQueue<T>` (`Containers/MpscQueue.h`) and `TSpscQueue<T>` (`Containers/SpscQueue.h`): `Enqueue(Args&&...)`, `bool Dequeue(T& Out)`, `TOptional<T> Dequeue()`, `T* Peek()`, `IsEmpty()`. Single consumer only. `TQueue<T, EQueueMode>` still compiles but is marked "planned for deprecation" (`Containers/Queue.h:11`).

**Shared pointers:** `TSharedPtr`, `TSharedRef`, `TWeakPtr` and `MakeShared` default to `ESPMode::ThreadSafe` (`Templates/SharedPointerFwd.h:24-27`, `SharedPointer.h:2110`); the refcount is atomic, the pointee is not protected. Opt into `ESPMode::NotThreadSafe` only for hot single-thread paths.

## Tickers and Timers

Both run on the game thread. `FTSTicker` is engine-wide and survives level changes; `FTimerManager` is per `UWorld` and pauses with it.

```cpp
#include "Containers/Ticker.h"
// Inside AMyActor, which declares: void Poll(float DeltaTime); void OnFire();
// Containers/Ticker.h:45,56,66 — delegate returns true to keep ticking, false to remove itself
FTSTicker::FDelegateHandle TickHandle = FTSTicker::GetCoreTicker().AddTicker(
    FTickerDelegate::CreateWeakLambda(this, [this](float DeltaTime) { Poll(DeltaTime); return true; }), 0.0f /*InDelay*/);
FTSTicker::FDelegateHandle Named = FTSTicker::GetCoreTicker().AddTicker(TEXT("MyPoll"), 0.5f, [](float DeltaTime) { return true; });
FTSTicker::RemoveTicker(TickHandle);            // static; safe with an expired handle
```

`FTickerDelegate` is `DECLARE_DELEGATE_RetVal_OneParam(bool, FTickerDelegate, float)` (`Containers/Ticker.h:21`). Subclass `FTSTickerObjectBase` and override `virtual bool Tick(float DeltaTime) = 0` for an object that registers itself (`:136-158`).

```cpp
#include "TimerManager.h"
// Engine/Public/TimerManager.h:167-237, 247-268, 281-291
FTimerHandle FireHandle, OnceHandle, DelegateHandle;                  // normally UPROPERTY-free members of AMyActor
FTimerManager& Timers = GetWorldTimerManager();                       // AActor; elsewhere GetWorld()->GetTimerManager()
Timers.SetTimer(FireHandle, this, &AMyActor::OnFire, 1.0f, /*InbLoop*/ true, /*InFirstDelay*/ -1.f);
Timers.SetTimer(OnceHandle, FTimerDelegate::CreateWeakLambda(this, [this]() { OnFire(); }), 2.0f, false);
Timers.SetTimer(DelegateHandle, FTimerDelegate::CreateUObject(this, &AMyActor::OnFire), 1.0f, false, 0.25f);

FTimerManagerTimerParameters Params;                                  // TimerManager.h:124
Params.bLoop = true; Params.bMaxOncePerFrame = true; Params.FirstDelay = 0.5f;
Timers.SetTimer(FireHandle, this, &AMyActor::OnFire, 0.1f, Params);

FTimerHandle NextTick = Timers.SetTimerForNextTick(this, &AMyActor::OnFire);
Timers.PauseTimer(FireHandle); Timers.UnPauseTimer(FireHandle);
const float Remaining = Timers.GetTimerRemaining(FireHandle);          // -1 if not found
Timers.ClearTimer(FireHandle);                                        // invalidates the handle
Timers.ClearAllTimersForObject(this);                                 // clears timers bound to this object; CreateLambda/TFunction timers need ClearTimer(Handle)
```

`FTimerDelegate` is `TDelegate<void(), FNotThreadSafeNotCheckedDelegateUserPolicy>` (`TimerManager.h:23`); create it with `CreateUObject`, `CreateWeakLambda`, `CreateLambda`, `CreateSP`, `CreateStatic` (`Delegates/DelegateSignatureImpl.inl`). `SetTimer` overloads take a method pointer, `FTimerDelegate`, `FTimerDynamicDelegate`, `TFunction<void(void)>&&`, or no callback (handle-only countdown). Blueprint-facing: `UKismetSystemLibrary::K2_SetTimer(UObject* Object, FString FunctionName, float Time, bool bLooping, bool bMaxOncePerFrame = false, float InitialStartDelay = 0.f, float InitialStartDelayVariance = 0.f)` and `K2_ClearAndInvalidateTimerHandle(const UObject* WorldContextObject, UPARAM(ref) FTimerHandle& Handle)` (`Kismet/KismetSystemLibrary.h:902,832`). Timer examples: [threading-patterns.md](threading-patterns.md#ftsticker-and-ftimermanager).

