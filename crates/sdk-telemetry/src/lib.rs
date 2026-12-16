use chrono::{DateTime, Utc};
use sdk_core::SdkResult;
use serde::{Deserialize, Serialize};
use std::fs::OpenOptions;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::Instant;
use sysinfo::{Pid, ProcessRefreshKind, RefreshKind, System};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AuditLogEntry {
    pub timestamp: DateTime<Utc>,
    pub event: String,
    pub capability_id: Option<String>,
    pub status: String,
    pub duration_ms: u128,
    pub detail: serde_json::Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProcessMetricsSnapshot {
    pub pid: u32,
    pub memory_bytes: u64,
    pub virtual_memory_bytes: u64,
    pub cpu_usage_percent: f32,
}

pub struct TelemetryLogger {
    log_path: PathBuf,
}

impl TelemetryLogger {
    pub fn new(log_path: impl Into<PathBuf>) -> Self {
        Self {
            log_path: log_path.into(),
        }
    }

    pub fn path(&self) -> &Path {
        &self.log_path
    }

    pub fn record(&self, entry: &AuditLogEntry) -> SdkResult<()> {
        if let Some(parent) = self.log_path.parent() {
            std::fs::create_dir_all(parent)?;
        }
        let mut file = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&self.log_path)?;
        let line = serde_json::to_string(entry)?;
        writeln!(file, "{line}")?;
        Ok(())
    }
}

pub fn sample_current_process() -> Option<ProcessMetricsSnapshot> {
    let pid_u32 = std::process::id();
    let pid = Pid::from_u32(pid_u32);
    let mut sys = System::new_with_specifics(
        RefreshKind::nothing().with_processes(ProcessRefreshKind::everything()),
    )
    .ok()?;
    sys.refresh_processes(sysinfo::ProcessesToUpdate::Some(&[pid]), true);
    sys.process(pid).map(|p| ProcessMetricsSnapshot {
        pid: pid_u32,
        memory_bytes: p.memory(),
        virtual_memory_bytes: p.virtual_memory(),
        cpu_usage_percent: p.cpu_usage(),
    })
}

pub struct ScopedTimer {
    start: Instant,
}

impl ScopedTimer {
    pub fn start() -> Self {
        Self {
            start: Instant::now(),
        }
    }

    pub fn elapsed_ms(&self) -> u128 {
        self.start.elapsed().as_millis()
    }
}
