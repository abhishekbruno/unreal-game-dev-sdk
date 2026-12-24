//! Bounded scoped workers with conflict-free waves and ordered publication.
use std::collections::{BTreeMap, BTreeSet};
use std::sync::mpsc::sync_channel;
use std::thread;

use sdk_core::SdkResult;
use sdk_telemetry::ScopedTimer;
use serde::Serialize;
use tokio_util::sync::CancellationToken;

use super::{Environment, Task, TaskOutcome, TaskStatus, invalid, order};

/// Bounded integer workload for component verification. Each task owns an independent
/// counter range identified by its stable task ID.
pub fn compute_partition(task: &Task, cancel: &CancellationToken) -> SdkResult<(u32, u32)> {
    use sdk_core::{
        replay::{CounterAddress, CounterRandom},
        simulation_random::Philox4x32,
    };
    if task.max_work > 250_000 {
        return Err(invalid("partition exceeds 250000 samples"));
    }
    let stream = task.id.bytes().fold(0_u64, |hash, byte| {
        hash.wrapping_mul(257).wrapping_add(u64::from(byte))
    });
    let key = [stream as u32, (stream >> 32) as u32];
    let mut checksum = 0_u32;
    for i in 0..task.max_work {
        if i % 1024 == 0 && cancel.is_cancelled() {
            return Err(invalid("partition cancelled"));
        }
        let words = Philox4x32.generate(CounterAddress {
            counter: [i, 0, 0, 0],
            key,
        });
        checksum = checksum.rotate_left(1) ^ words[0] ^ words[3];
    }
    Ok((task.max_work, checksum))
}

pub const MAX_WORKERS: usize = 8;

pub fn hardware_workers() -> usize {
    thread::available_parallelism().map_or(1, |count| count.get().clamp(1, MAX_WORKERS))
}

#[derive(Debug, Serialize)]
pub struct ParallelReport<T> {
    pub workers: usize,
    pub waves: usize,
    pub admitted_work: u32,
    pub outcomes: Vec<TaskOutcome>,
    /// Staged results appear in stable topological order. Only successful work is published.
    pub outputs: Vec<(String, T)>,
}

/// Workers compute against immutable inputs and stage their outputs. The caller applies
/// effects after the report, on the thread responsible for the target. A runner must check
/// cancellation cooperatively, meter work and respect its resource declarations.
pub fn execute<T: Send>(
    tasks: &[Task],
    budget: u32,
    workers: usize,
    cancel: &CancellationToken,
    run: impl Fn(&Task, &CancellationToken) -> SdkResult<(u32, T)> + Sync,
) -> SdkResult<ParallelReport<T>> {
    if !(1..=MAX_WORKERS).contains(&workers) {
        return Err(invalid("worker count must be between 1 and 8"));
    }
    let ordered = order(tasks)?;
    let mut report = ParallelReport {
        workers,
        waves: 0,
        admitted_work: 0,
        outcomes: Vec::with_capacity(tasks.len()),
        outputs: Vec::new(),
    };
    if ordered.is_empty() {
        return Ok(report);
    }
    let run = &run;
    thread::scope(|scope| -> SdkResult<()> {
        let mut workers_io = Vec::with_capacity(workers);
        for _ in 0..workers {
            let (send, queue) = sync_channel::<usize>(1);
            let (reply, receive) = sync_channel(1);
            thread::Builder::new().spawn_scoped(scope, move || {
                while let Ok(i) = queue.recv() {
                    let timer = ScopedTimer::start();
                    let result = if cancel.is_cancelled() {
                        Err(invalid("cancelled before work"))
                    } else {
                        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                            run(&tasks[i], cancel)
                        }))
                        .unwrap_or_else(|_| Err(invalid("offline worker panicked")))
                    };
                    if reply.send((result, timer.elapsed_ms())).is_err() {
                        break;
                    }
                }
            })?;
            workers_io.push((send, receive));
        }
        let mut status = BTreeMap::new();
        let mut position = 0;
        while position < ordered.len() {
            let begin = position;
            let mut entries = Vec::with_capacity(workers);
            let mut reads = BTreeSet::new();
            let mut writes = BTreeSet::new();
            let mut running = 0;
            for &i in &ordered[begin..] {
                let task = &tasks[i];
                if task
                    .dependencies
                    .iter()
                    .any(|id| !status.contains_key(id.as_str()))
                {
                    break;
                }
                let preflight = if cancel.is_cancelled() {
                    Some(TaskStatus::Cancelled)
                } else if task
                    .dependencies
                    .iter()
                    .any(|id| status[id.as_str()] != TaskStatus::Completed)
                {
                    Some(TaskStatus::BlockedByDependency)
                } else if matches!(task.environment, Environment::UnrealGameThread) {
                    Some(TaskStatus::PendingNative)
                } else if task.max_work > budget - report.admitted_work {
                    Some(TaskStatus::DeferredBudget)
                } else {
                    None
                };
                if preflight.is_none() {
                    if running == workers
                        || task.reads.iter().any(|key| writes.contains(key.as_str()))
                        || task.writes.iter().any(|key| {
                            reads.contains(key.as_str()) || writes.contains(key.as_str())
                        })
                    {
                        break;
                    }
                    reads.extend(task.reads.iter().map(String::as_str));
                    writes.extend(task.writes.iter().map(String::as_str));
                    report.admitted_work += task.max_work;
                    workers_io[running]
                        .0
                        .send(i)
                        .map_err(|_| invalid("worker queue closed"))?;
                    running += 1;
                }
                entries.push((i, preflight));
                position += 1;
                // Bound publication bookkeeping even if the rest of the schedule is deferred.
                if entries.len() == workers {
                    break;
                }
            }
            debug_assert!(position > begin);
            report.waves += usize::from(running != 0);
            let mut lane = 0;
            // Stage the entire wave before observing cancellation and publishing any effects.
            let replies: Vec<_> = workers_io[..running]
                .iter()
                .map(|(_, rx)| {
                    rx.recv()
                        .map_err(|_| invalid("worker failed to return a result"))
                })
                .collect::<SdkResult<_>>()?;
            let cancelled = cancel.is_cancelled();
            let mut replies = replies.into_iter();
            for (i, preflight) in entries {
                let task = &tasks[i];
                let (reason, work, elapsed_ms) = if let Some(reason) = preflight {
                    (reason, 0, None)
                } else {
                    let (result, elapsed) = replies.next().expect("one reply per admitted task");
                    lane += 1;
                    match result {
                        _ if cancelled => (TaskStatus::Cancelled, 0, Some(elapsed)),
                        Ok((actual, value)) if actual <= task.max_work => {
                            report.outputs.push((task.id.clone(), value));
                            (TaskStatus::Completed, actual, Some(elapsed))
                        }
                        _ => (TaskStatus::Failed, 0, Some(elapsed)),
                    }
                };
                status.insert(task.id.as_str(), reason);
                report.outcomes.push(TaskOutcome {
                    id: task.id.clone(),
                    domain: task.domain.clone(),
                    status: reason,
                    work,
                    elapsed_ms,
                });
            }
            debug_assert_eq!(lane, running);
        }
        Ok(())
    })?;
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn task(id: &str, reads: &[&str], writes: &[&str], deps: &[&str]) -> Task {
        let names = |names: &[&str]| names.iter().map(|s| (*s).into()).collect();
        Task {
            id: id.into(),
            domain: "fixture".into(),
            dependencies: names(deps),
            reads: names(reads),
            writes: names(writes),
            priority: 0,
            environment: Environment::Offline,
            max_work: 32,
        }
    }

    #[test]
    fn conflicts_and_dependencies_partition_waves_and_results_are_stable() {
        let tasks = [
            task("a", &[], &["terrain"], &[]),
            task("b", &["terrain"], &[], &[]),
            task("c", &["terrain"], &[], &[]),
            task("d", &[], &[], &["b", "c"]),
        ];
        let run = |workers| {
            execute(
                &tasks,
                128,
                workers,
                &CancellationToken::new(),
                compute_partition,
            )
            .unwrap()
        };
        let serial = run(1);
        let parallel = run(4);
        assert_eq!(serial.outputs, parallel.outputs);
        assert_eq!(parallel.waves, 3);
        assert_eq!(run(2).outputs, run(8).outputs);
    }

    #[test]
    fn cancellation_failure_and_native_are_not_published() {
        let cancel = CancellationToken::new();
        let mut native = task("d", &[], &[], &[]);
        native.environment = Environment::UnrealGameThread;
        let tasks = [
            task("a", &[], &[], &[]),
            task("b", &[], &[], &["a"]),
            native,
        ];
        let report = execute(&tasks, 128, 2, &cancel, |_, _| {
            Err::<(u32, ()), _>(invalid("fixture"))
        })
        .unwrap();
        assert!(report.outputs.is_empty());
        assert_eq!(
            report.outcomes.iter().map(|o| o.status).collect::<Vec<_>>(),
            [
                TaskStatus::Failed,
                TaskStatus::BlockedByDependency,
                TaskStatus::PendingNative
            ]
        );
        let report = execute(&tasks, 128, 2, &cancel, |t, c| {
            c.cancel();
            Ok((t.max_work, ()))
        })
        .unwrap();
        assert!(report.outputs.is_empty());
        assert!(
            report
                .outcomes
                .iter()
                .all(|t| t.status == TaskStatus::Cancelled)
        );
    }

    #[test]
    fn immutable_spatial_queries_match_serial_results() {
        use sdk_core::spatial::{MAX_MEMORY_BUDGET, PointGrid, Query};
        let mut grid = PointGrid::new(64, 1000, MAX_MEMORY_BUDGET).unwrap();
        for i in 0..1000 {
            grid.insert(uuid::Uuid::from_u128(i as u128 + 1), [i * 10, 0, 0])
                .unwrap();
        }
        let tasks = [
            task("a", &["grid"], &[], &[]),
            task("b", &["grid"], &[], &[]),
        ];
        let query = |t: &Task, _: &CancellationToken| {
            let center = if t.id == "a" {
                [400, 0, 0]
            } else {
                [8000, 0, 0]
            };
            let hits = grid.query(Query::Radius { center, radius: 50 }).unwrap();
            Ok((1, hits))
        };
        let cancel = CancellationToken::new();
        let serial = execute(&tasks, 64, 1, &cancel, query).unwrap();
        let parallel = execute(&tasks, 64, 2, &cancel, query).unwrap();
        assert_eq!(serial.outputs, parallel.outputs);
        assert_eq!(parallel.waves, 1);
    }
}
