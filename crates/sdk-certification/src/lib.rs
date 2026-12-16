use chrono::{DateTime, Utc};
use sdk_assets::atomic_write_bytes;
use sdk_capabilities::CapabilityRegistry;
use sdk_core::{SdkError, SdkResult};
use sdk_orchestrator::ExecutionGateway;
use sdk_telemetry::{TelemetryLogger, sample_current_process};
use serde::{Deserialize, Serialize};
use std::path::Path;
use std::process::Command;
use std::sync::Arc;
use std::time::Instant;
use tokio_util::sync::CancellationToken;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WorkloadBenchmark {
    pub name: String,
    pub iterations: usize,
    pub rust_total_ms: f64,
    pub rust_avg_ms: f64,
    pub rust_throughput_ops_per_sec: f64,
    pub python_total_ms: Option<f64>,
    pub python_avg_ms: Option<f64>,
    pub python_throughput_ops_per_sec: Option<f64>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkSuiteReport {
    pub generated_at: DateTime<Utc>,
    pub rust_memory_bytes: u64,
    pub rust_virtual_memory_bytes: u64,
    pub cancellation_latency_ms: f64,
    pub error_recovery_passed: bool,
    pub workloads: Vec<WorkloadBenchmark>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PieEvidenceCheck {
    pub passed: bool,
    pub matched_markers: Vec<String>,
    pub error_lines: Vec<String>,
}

pub fn verify_pie_markers(log_text: &str, required_ordered_markers: &[&str]) -> PieEvidenceCheck {
    let mut error_lines = Vec::new();
    let mut matched_markers = Vec::new();
    let mut search_idx = 0usize;

    for line in log_text.lines() {
        let lower = line.to_ascii_lowercase();
        if lower.contains("logscript: error")
            || lower.contains("accessed none")
            || lower.contains("unhandled exception")
            || lower.contains("fatal error")
        {
            error_lines.push(line.to_string());
        }
    }

    for marker in required_ordered_markers {
        if let Some(pos) = log_text[search_idx..].find(marker) {
            matched_markers.push((*marker).to_string());
            search_idx += pos + marker.len();
        }
    }

    let passed = error_lines.is_empty() && matched_markers.len() == required_ordered_markers.len();
    PieEvidenceCheck {
        passed,
        matched_markers,
        error_lines,
    }
}

pub async fn run_benchmark_suite(
    sdk_root: &Path,
    iterations: usize,
    include_python: bool,
) -> SdkResult<BenchmarkSuiteReport> {
    let iters = iterations.max(1);
    let mut workloads = Vec::new();

    // Workload 1: In-process Rust registry load + validation + query throughput
    let t_rust_reg = Instant::now();
    for _ in 0..iters {
        let reg = CapabilityRegistry::load_from_root(sdk_root)?;
        let _ = reg.summary();
        let _ = reg.filter(None, None, None, Some("blueprint"));
    }
    let rust_reg_ms = t_rust_reg.elapsed().as_secs_f64() * 1000.0;

    let mut py_reg_ms = None;
    let mut cold_rust_cli_ms = None;
    let mut cold_py_cli_ms = None;
    if include_python {
        let cli_iters = iters.min(5);
        if let Ok(current_exe) = std::env::current_exe() {
            let t_cli = Instant::now();
            let mut ok = true;
            for _ in 0..cli_iters {
                let out = Command::new(&current_exe)
                    .args([
                        "--sdk-root",
                        &sdk_root.to_string_lossy(),
                        "skills",
                        "validate",
                    ])
                    .output();
                if out.map(|o| !o.status.success()).unwrap_or(true) {
                    ok = false;
                    break;
                }
            }
            if ok && cli_iters > 0 {
                let avg = (t_cli.elapsed().as_secs_f64() * 1000.0) / cli_iters as f64;
                cold_rust_cli_ms = Some(avg * cli_iters as f64);
            }
        }
        let t_py = Instant::now();
        let mut ok = true;
        for _ in 0..cli_iters {
            let out = Command::new("python")
                .args(["sdk.py", "validate"])
                .current_dir(sdk_root)
                .output();
            if out.map(|o| !o.status.success()).unwrap_or(true) {
                ok = false;
                break;
            }
        }
        if ok && cli_iters > 0 {
            let avg = (t_py.elapsed().as_secs_f64() * 1000.0) / cli_iters as f64;
            py_reg_ms = Some(avg * iters as f64);
            cold_py_cli_ms = Some(avg * cli_iters as f64);
        }
    }

    workloads.push(WorkloadBenchmark {
        name: "registry_validate_and_query_in_process".into(),
        iterations: iters,
        rust_total_ms: rust_reg_ms,
        rust_avg_ms: rust_reg_ms / iters as f64,
        rust_throughput_ops_per_sec: (iters as f64) / (rust_reg_ms / 1000.0).max(1e-6),
        python_total_ms: py_reg_ms,
        python_avg_ms: py_reg_ms.map(|m| m / iters as f64),
        python_throughput_ops_per_sec: py_reg_ms.map(|m| (iters as f64) / (m / 1000.0).max(1e-6)),
    });

    if let Some(rust_cli_ms) = cold_rust_cli_ms {
        let cli_iters = iters.min(5);
        workloads.push(WorkloadBenchmark {
            name: "cold_cli_skills_validate".into(),
            iterations: cli_iters,
            rust_total_ms: rust_cli_ms,
            rust_avg_ms: rust_cli_ms / cli_iters as f64,
            rust_throughput_ops_per_sec: (cli_iters as f64) / (rust_cli_ms / 1000.0).max(1e-6),
            python_total_ms: cold_py_cli_ms,
            python_avg_ms: cold_py_cli_ms.map(|m| m / cli_iters as f64),
            python_throughput_ops_per_sec: cold_py_cli_ms
                .map(|m| (cli_iters as f64) / (m / 1000.0).max(1e-6)),
        });
    }

    // Workload 2: Gateway repeated read-only execution + error recovery + cancellation
    let reg = Arc::new(CapabilityRegistry::load_from_root(sdk_root)?);
    let tmp = tempfile::tempdir()?;
    let tel = Arc::new(TelemetryLogger::new(tmp.path().join("bench.ndjson")));
    let gw = ExecutionGateway::new(reg, tel, tmp.path().join("checkpoints"));

    let t_gw = Instant::now();
    for _ in 0..iters {
        let req = sdk_core::ExecutionRequest {
            request_id: uuid::Uuid::new_v4(),
            capability_id: "project-active-level".into(),
            studio: sdk_core::StudioId::UnrealCore,
            arguments: serde_json::json!({}),
            operator_approved: false,
            read_only: true,
            timeout_ms: 2000,
            project_path: None,
        };
        let _ = gw
            .execute_step(req, false, CancellationToken::new(), |_| async {
                Ok(serde_json::json!({"ok": true}))
            })
            .await?;
    }
    let gw_ms = t_gw.elapsed().as_secs_f64() * 1000.0;
    workloads.push(WorkloadBenchmark {
        name: "gateway_dispatch_loop".into(),
        iterations: iters,
        rust_total_ms: gw_ms,
        rust_avg_ms: gw_ms / iters as f64,
        rust_throughput_ops_per_sec: (iters as f64) / (gw_ms / 1000.0).max(1e-6),
        python_total_ms: None,
        python_avg_ms: None,
        python_throughput_ops_per_sec: None,
    });

    // Cancellation probe
    let cancel = CancellationToken::new();
    cancel.cancel();
    let t_cancel = Instant::now();
    let cancel_req = sdk_core::ExecutionRequest {
        request_id: uuid::Uuid::new_v4(),
        capability_id: "project-active-level".into(),
        studio: sdk_core::StudioId::UnrealCore,
        arguments: serde_json::json!({}),
        operator_approved: false,
        read_only: true,
        timeout_ms: 2000,
        project_path: None,
    };
    let cancel_res = gw
        .execute_step(cancel_req, false, cancel, |_| async {
            Ok(serde_json::json!({}))
        })
        .await;
    let cancellation_latency_ms = t_cancel.elapsed().as_secs_f64() * 1000.0;
    let error_recovery_passed = matches!(cancel_res, Err(SdkError::Cancelled));

    let proc_snap = sample_current_process();
    let report = BenchmarkSuiteReport {
        generated_at: Utc::now(),
        rust_memory_bytes: proc_snap.as_ref().map(|s| s.memory_bytes).unwrap_or(0),
        rust_virtual_memory_bytes: proc_snap
            .as_ref()
            .map(|s| s.virtual_memory_bytes)
            .unwrap_or(0),
        cancellation_latency_ms,
        error_recovery_passed,
        workloads,
    };

    let out_path = sdk_root
        .join("reports")
        .join("local")
        .join("benchmark-metrics.json");
    atomic_write_bytes(&out_path, &serde_json::to_vec_pretty(&report)?)?;

    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pie_marker_validation_requires_order_and_zero_errors() {
        let ok_log = "LogTemp: CORE_0\nLogTemp: UAB_COLLECTIBLE_PICKED\nLogTemp: STATE: WON\n";
        let res = verify_pie_markers(ok_log, &["UAB_COLLECTIBLE_PICKED", "STATE: WON"]);
        assert!(res.passed);

        let bad_log = "LogScript: Error: Accessed None\nLogTemp: UAB_COLLECTIBLE_PICKED\n";
        let res2 = verify_pie_markers(bad_log, &["UAB_COLLECTIBLE_PICKED"]);
        assert!(!res2.passed);
    }
}
