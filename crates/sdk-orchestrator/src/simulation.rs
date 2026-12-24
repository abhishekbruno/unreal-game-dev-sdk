//! Deterministic serial execution of bounded offline simulation tasks.
pub mod events;
pub mod parallel;

use std::cmp::Reverse;
use std::collections::{BTreeMap, BTreeSet, BinaryHeap};

use sdk_core::{SdkError, SdkResult};
use sdk_telemetry::ScopedTimer;
use serde::{Deserialize, Serialize};
use tokio_util::sync::CancellationToken;

pub const MAX_TASKS: usize = 1024;
const MAX_EDGES: usize = 8192;
const MAX_RESOURCES: usize = 32;

pub(crate) fn invalid(reason: &str) -> SdkError {
    SdkError::Workflow(format!("simulation kernel: {reason}"))
}

pub(crate) fn label(id: &str) -> bool {
    !id.is_empty()
        && id.len() <= 64
        && id
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
}

#[derive(Debug, Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Environment {
    Offline,
    UnrealGameThread,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Task {
    pub id: String,
    pub domain: String,
    pub dependencies: Vec<String>,
    pub reads: Vec<String>,
    pub writes: Vec<String>,
    pub priority: i16,
    pub environment: Environment,
    pub max_work: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum TaskStatus {
    Completed,
    Failed,
    BlockedByDependency,
    Cancelled,
    DeferredBudget,
    PendingNative,
}

#[derive(Debug, Serialize)]
pub struct TaskOutcome {
    pub id: String,
    pub domain: String,
    pub status: TaskStatus,
    pub work: u32,
    pub elapsed_ms: Option<u128>,
}

#[derive(Debug, Serialize)]
pub struct ScheduleReport {
    pub admitted_work: u32,
    pub outcomes: Vec<TaskOutcome>,
}

/// Kahn traversal chooses the highest priority, then lowest stable ID at every ready step.
fn order(tasks: &[Task]) -> SdkResult<Vec<usize>> {
    if tasks.len() > MAX_TASKS {
        return Err(invalid("task queue exhausted"));
    }
    let mut names = BTreeMap::new();
    let mut edges = 0;
    for (index, task) in tasks.iter().enumerate() {
        if !label(&task.id)
            || !label(&task.domain)
            || task.max_work == 0
            || names.insert(task.id.as_str(), index).is_some()
            || task.reads.len() > MAX_RESOURCES
            || task.writes.len() > MAX_RESOURCES
            || task
                .reads
                .iter()
                .chain(&task.writes)
                .any(|resource| !label(resource))
        {
            return Err(invalid("invalid or duplicate task declaration"));
        }
        if task.dependencies.len() > MAX_EDGES - edges {
            return Err(invalid("dependency queue exhausted"));
        }
        edges += task.dependencies.len();
    }
    let mut degree = vec![0; tasks.len()];
    let mut children = vec![Vec::new(); tasks.len()];
    for (index, task) in tasks.iter().enumerate() {
        let mut seen = BTreeSet::new();
        for parent in &task.dependencies {
            let &parent_index = names
                .get(parent.as_str())
                .ok_or_else(|| invalid("missing dependency"))?;
            if !seen.insert(parent_index) {
                return Err(invalid("duplicate dependency"));
            }
            degree[index] += 1;
            children[parent_index].push(index);
        }
    }
    let key = |index: usize| {
        (
            tasks[index].priority,
            Reverse(tasks[index].id.as_str()),
            index,
        )
    };
    let mut ready: BinaryHeap<_> = (0..tasks.len())
        .filter(|&i| degree[i] == 0)
        .map(key)
        .collect();
    let mut result = Vec::with_capacity(tasks.len());
    while let Some((_, _, i)) = ready.pop() {
        result.push(i);
        for &child in &children[i] {
            degree[child] -= 1;
            if degree[child] == 0 {
                ready.push(key(child));
            }
        }
    }
    if result.len() != tasks.len() {
        return Err(invalid("dependency cycle"));
    }
    Ok(result)
}

/// The runner stages work locally and returns actual work units. It owns its internal work
/// metering and must honor cancellation. The scheduler never dispatches native tasks.
pub fn execute_serial(
    tasks: &[Task],
    budget: u32,
    cancel: &CancellationToken,
    mut run: impl FnMut(&Task, &CancellationToken) -> SdkResult<u32>,
) -> SdkResult<ScheduleReport> {
    let ordered = order(tasks)?;
    let mut outcomes = Vec::with_capacity(tasks.len());
    let mut by_id = BTreeMap::new();
    let mut admitted = 0;
    for index in ordered {
        let task = &tasks[index];
        let mut elapsed_ms = None;
        let (status, work) = if cancel.is_cancelled() {
            (TaskStatus::Cancelled, 0)
        } else if task
            .dependencies
            .iter()
            .any(|id| by_id[id.as_str()] != TaskStatus::Completed)
        {
            (TaskStatus::BlockedByDependency, 0)
        } else if matches!(task.environment, Environment::UnrealGameThread) {
            (TaskStatus::PendingNative, 0)
        } else if task.max_work > budget - admitted {
            (TaskStatus::DeferredBudget, 0)
        } else {
            // Reserve the complete allowance, including for failures and cancellations.
            admitted += task.max_work;
            let timer = ScopedTimer::start();
            let result = run(task, cancel);
            elapsed_ms = Some(timer.elapsed_ms());
            match result {
                _ if cancel.is_cancelled() => (TaskStatus::Cancelled, 0),
                Ok(actual) if actual <= task.max_work => (TaskStatus::Completed, actual),
                _ => (TaskStatus::Failed, 0),
            }
        };
        by_id.insert(task.id.as_str(), status);
        outcomes.push(TaskOutcome {
            id: task.id.clone(),
            domain: task.domain.clone(),
            status,
            work,
            elapsed_ms,
        });
    }
    Ok(ScheduleReport {
        admitted_work: admitted,
        outcomes,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn task(id: &str, priority: i16, deps: &[&str]) -> Task {
        Task {
            id: id.into(),
            domain: "terrain".into(),
            dependencies: deps.iter().map(|s| (*s).into()).collect(),
            reads: vec![],
            writes: vec!["world".into()],
            priority,
            environment: Environment::Offline,
            max_work: 1,
        }
    }

    #[test]
    fn priority_dependency_shared_writes_and_failure() {
        let tasks = [
            task("later", 99, &["first"]),
            task("other", 1, &[]),
            task("first", 2, &[]),
        ];
        let mut called = Vec::new();
        let report = execute_serial(&tasks, 2, &CancellationToken::new(), |t, _| {
            // All tasks declare the same write. The mutable serial runner cannot overlap them.
            called.push(t.id.clone());
            if t.id == "first" {
                Err(invalid("injected"))
            } else {
                Ok(1)
            }
        })
        .unwrap();
        assert_eq!(called, ["first", "other"]);
        assert_eq!(report.outcomes[1].status, TaskStatus::BlockedByDependency);
        assert_eq!(report.admitted_work, 2);
    }

    #[test]
    fn rejects_invalid_graph_and_handles_cancellation_and_budget() {
        let cancel = CancellationToken::new();
        for tasks in [
            vec![task("a", 0, &["b"])],
            vec![task("a", 0, &["a"])],
            vec![task("a", 0, &[]); MAX_TASKS + 1],
        ] {
            assert!(execute_serial(&tasks, 10, &cancel, |_, _| unreachable!()).is_err());
        }
        let tasks = [task("a", 0, &[]), task("b", 0, &[])];
        let report = execute_serial(&tasks, 0, &cancel, |_, _| unreachable!()).unwrap();
        assert_eq!(report.outcomes[0].status, TaskStatus::DeferredBudget);
        let report = execute_serial(&tasks, 2, &cancel, |_, c| {
            c.cancel();
            Ok(1)
        })
        .unwrap();
        assert!(
            report
                .outcomes
                .iter()
                .all(|t| t.status == TaskStatus::Cancelled)
        );
        let mut native = task("unreal", 0, &[]);
        native.environment = Environment::UnrealGameThread;
        assert_eq!(
            execute_serial(
                &[native],
                1,
                &CancellationToken::new(),
                |_, _| unreachable!()
            )
            .unwrap()
            .outcomes[0]
                .status,
            TaskStatus::PendingNative
        );
    }
}
