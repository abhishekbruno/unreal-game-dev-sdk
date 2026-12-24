use sdk_orchestrator::simulation::{Environment, Task, execute_serial, parallel};
use std::hint::black_box;
use std::time::Instant;
use tokio_util::sync::CancellationToken;

fn main() {
    let tasks: Vec<_> = (0..48)
        .map(|i| Task {
            id: format!("chunk-{i:02}"),
            domain: "benchmark".into(),
            dependencies: vec![],
            reads: vec!["world".into()],
            writes: vec![],
            priority: 0,
            environment: Environment::Offline,
            max_work: 125_000,
        })
        .collect();
    let budget = tasks.iter().map(|t| t.max_work).sum();
    let token = CancellationToken::new();
    let expected: Vec<_> = tasks
        .iter()
        .map(|task| {
            (
                task.id.clone(),
                parallel::compute_partition(task, &token).unwrap().1,
            )
        })
        .collect();
    println!("mode,workers,median_ms,p95_ms,samples_per_s,dispatch_median_us,working_set_bytes");
    let selected = std::env::args().nth(1);
    for (label, workers) in [
        ("serial", 0),
        ("fixed", 2),
        ("fixed", 4),
        ("fixed", 8),
        ("hardware", parallel::hardware_workers()),
    ] {
        let id = if label == "fixed" {
            workers.to_string()
        } else {
            label.into()
        };
        if selected.as_ref().is_some_and(|requested| *requested != id) {
            continue;
        }
        let mut wall = Vec::new();
        let mut dispatch = Vec::new();
        for repeat in 0..6 {
            let start = Instant::now();
            let results = if workers == 0 {
                let mut out = Vec::new();
                execute_serial(&tasks, budget, &token, |task, token| {
                    let (work, result) = parallel::compute_partition(task, token)?;
                    out.push((task.id.clone(), result));
                    Ok(work)
                })
                .unwrap();
                out
            } else {
                parallel::execute(&tasks, budget, workers, &token, parallel::compute_partition)
                    .unwrap()
                    .outputs
            };
            let elapsed = start.elapsed().as_secs_f64();
            assert_eq!(black_box(results), expected);
            let start = Instant::now();
            if workers == 0 {
                execute_serial(&tasks, budget, &token, |_, _| Ok(0)).unwrap();
            } else {
                parallel::execute(&tasks, budget, workers, &token, |_, _| Ok((0, ()))).unwrap();
            }
            if repeat != 0 {
                wall.push(elapsed);
                dispatch.push(start.elapsed().as_secs_f64());
            }
        }
        wall.sort_by(f64::total_cmp);
        dispatch.sort_by(f64::total_cmp);
        let memory = sdk_telemetry::sample_current_process().map_or(0, |m| m.memory_bytes);
        println!(
            "{label},{},{:.3},{:.3},{:.0},{:.1},{memory}",
            workers.max(1),
            wall[2] * 1000.0,
            wall[4] * 1000.0,
            f64::from(budget) / wall[2],
            dispatch[2] * 1_000_000.0
        );
    }
}
