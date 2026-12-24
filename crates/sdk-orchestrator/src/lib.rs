pub mod simulation;

use chrono::Utc;
use sdk_assets::atomic_write_bytes;
use sdk_capabilities::CapabilityRegistry;
use sdk_core::{
    CheckpointRecord, ExecutionRequest, ExecutionResponse, ExecutionRoute, SdkError, SdkResult,
};
use sdk_security::enforce_execution_policy;
use sdk_telemetry::{AuditLogEntry, ScopedTimer, TelemetryLogger};
use std::collections::{BTreeMap, HashSet};
use std::future::Future;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::Mutex;
use tokio_util::sync::CancellationToken;
use uuid::Uuid;

#[derive(Debug, Clone)]
pub struct WorkflowStep {
    pub id: String,
    pub request: ExecutionRequest,
    pub depends_on: Vec<String>,
}

pub struct ExecutionGateway {
    registry: Arc<CapabilityRegistry>,
    telemetry: Arc<TelemetryLogger>,
    checkpoint_dir: PathBuf,
    /// Serializes all mutating Unreal Editor operations so concurrent unsafe edits cannot occur.
    editor_mutation_lock: Arc<Mutex<()>>,
}

impl ExecutionGateway {
    pub fn new(
        registry: Arc<CapabilityRegistry>,
        telemetry: Arc<TelemetryLogger>,
        checkpoint_dir: impl Into<PathBuf>,
    ) -> Self {
        Self {
            registry,
            telemetry,
            checkpoint_dir: checkpoint_dir.into(),
            editor_mutation_lock: Arc::new(Mutex::new(())),
        }
    }

    pub async fn execute_step<F, Fut>(
        &self,
        req: ExecutionRequest,
        dirty_world: bool,
        cancel: CancellationToken,
        handler: F,
    ) -> SdkResult<ExecutionResponse>
    where
        F: FnOnce(ExecutionRequest) -> Fut,
        Fut: Future<Output = SdkResult<serde_json::Value>>,
    {
        let timer = ScopedTimer::start();
        let cap = self.registry.get(&req.capability_id)?;
        enforce_execution_policy(&req, cap.status, dirty_world)?;

        let _guard = if !req.read_only {
            Some(self.editor_mutation_lock.lock().await)
        } else {
            None
        };

        let timeout = Duration::from_millis(req.timeout_ms.max(1));
        let run_future = handler(req.clone());

        let outcome = tokio::select! {
            biased;
            _ = cancel.cancelled() => Err(SdkError::Cancelled),
            res = tokio::time::timeout(timeout, run_future) => {
                match res {
                    Ok(inner) => inner,
                    Err(_) => Err(SdkError::Timeout(req.timeout_ms)),
                }
            }
        };

        let duration_ms = timer.elapsed_ms();
        let (success, output, error) = match outcome {
            Ok(val) => (true, val, None),
            Err(err) => (false, serde_json::Value::Null, Some(err.to_string())),
        };

        let _ = self.telemetry.record(&AuditLogEntry {
            timestamp: Utc::now(),
            event: "gateway_execution".into(),
            capability_id: Some(req.capability_id.clone()),
            status: if success {
                "OK".into()
            } else {
                "FAILED".into()
            },
            duration_ms,
            detail: serde_json::json!({
                "request_id": req.request_id,
                "read_only": req.read_only,
                "operator_approved": req.operator_approved,
                "route": cap.unreal_route,
                "error": error,
            }),
        });

        if let Some(err_msg) = error {
            return Err(match err_msg.as_str() {
                "operation cancelled" => SdkError::Cancelled,
                _ => SdkError::Workflow(err_msg),
            });
        }

        Ok(ExecutionResponse {
            request_id: req.request_id,
            capability_id: req.capability_id,
            success: true,
            route_used: if cap.rust_handler.is_some() {
                ExecutionRoute::RustNative
            } else {
                cap.unreal_route
            },
            duration_ms,
            output,
            evidence: cap.test_evidence.clone(),
            error: None,
        })
    }

    pub fn topo_sort_steps<'a>(
        &self,
        steps: &'a [WorkflowStep],
    ) -> SdkResult<Vec<&'a WorkflowStep>> {
        let mut remaining: Vec<&WorkflowStep> = steps.iter().collect();
        let mut completed: HashSet<String> = HashSet::new();
        let all_ids: HashSet<&str> = steps.iter().map(|s| s.id.as_str()).collect();
        for s in steps {
            for dep in &s.depends_on {
                if !all_ids.contains(dep.as_str()) {
                    return Err(SdkError::Workflow(format!(
                        "step '{}' depends on unknown step '{dep}'",
                        s.id
                    )));
                }
            }
        }
        let mut ordered = Vec::with_capacity(steps.len());
        while !remaining.is_empty() {
            let mut progressed = false;
            let mut next_remaining = Vec::new();
            for step in remaining {
                if step.depends_on.iter().all(|d| completed.contains(d)) {
                    completed.insert(step.id.clone());
                    ordered.push(step);
                    progressed = true;
                } else {
                    next_remaining.push(step);
                }
            }
            if !progressed {
                return Err(SdkError::Workflow(
                    "cyclic dependency detected in workflow steps".into(),
                ));
            }
            remaining = next_remaining;
        }
        Ok(ordered)
    }

    pub fn save_checkpoint(
        &self,
        workflow_id: &str,
        completed_steps: Vec<String>,
        pending_steps: Vec<String>,
        metadata: BTreeMap<String, serde_json::Value>,
    ) -> SdkResult<PathBuf> {
        let record = CheckpointRecord {
            checkpoint_id: Uuid::new_v4(),
            workflow_id: workflow_id.to_string(),
            created_at: Utc::now(),
            completed_steps,
            pending_steps,
            metadata,
        };
        let path = self
            .checkpoint_dir
            .join(format!("{workflow_id}.checkpoint.json"));
        let bytes = serde_json::to_vec_pretty(&record)?;
        atomic_write_bytes(&path, &bytes)?;
        Ok(path)
    }

    pub fn load_checkpoint(&self, path: &Path) -> SdkResult<CheckpointRecord> {
        let raw = std::fs::read_to_string(path)?;
        Ok(serde_json::from_str(&raw)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use sdk_core::{CapabilityPriority, CapabilityStatus, CapabilityV2, StudioId};
    use tempfile::tempdir;

    #[tokio::test]
    async fn gateway_enforces_cancellation_and_checkpoints() {
        let tmp = tempdir().unwrap();
        let reg_dir = tmp.path().join("registry");
        std::fs::create_dir_all(&reg_dir).unwrap();
        let cap = CapabilityV2 {
            id: "project-active-level".into(),
            description: "Inspect active level".into(),
            studio: StudioId::UnrealCore,
            primary_skill: "sdk-project-inspection".into(),
            specialist_skills: vec![],
            supported_unreal_versions: vec!["5.8.4".into()],
            input_schema: serde_json::json!({}),
            output_schema: serde_json::json!({}),
            rust_handler: Some("inspect_level".into()),
            unreal_route: ExecutionRoute::BridgeMcpReadOnly,
            required_mcp_tools: vec![],
            optional_mcp_tools: vec![],
            permissions: vec!["read_only".into()],
            dependencies: vec![],
            verification_procedure: "readback".into(),
            status: CapabilityStatus::ReadOnlyVerified,
            verification_level: None,
            priority: CapabilityPriority::Critical,
            test_evidence: vec!["ok".into()],
            limitations: vec![],
        };
        std::fs::write(
            reg_dir.join("capabilities-v2.json"),
            serde_json::to_string(&vec![cap]).unwrap(),
        )
        .unwrap();

        let reg = Arc::new(CapabilityRegistry::load_from_root(tmp.path()).unwrap());
        let tel = Arc::new(TelemetryLogger::new(tmp.path().join("audit.ndjson")));
        let gw = ExecutionGateway::new(reg, tel, tmp.path().join("checkpoints"));

        let token = CancellationToken::new();
        token.cancel();
        let req = ExecutionRequest {
            request_id: Uuid::new_v4(),
            capability_id: "project-active-level".into(),
            studio: StudioId::UnrealCore,
            arguments: serde_json::json!({}),
            operator_approved: false,
            read_only: true,
            timeout_ms: 1000,
            project_path: None,
        };
        let err = gw
            .execute_step(req, false, token, |_| async {
                tokio::time::sleep(Duration::from_secs(5)).await;
                Ok(serde_json::json!({}))
            })
            .await
            .unwrap_err();
        assert!(matches!(err, SdkError::Cancelled));

        let cp = gw
            .save_checkpoint("wf1", vec!["a".into()], vec!["b".into()], BTreeMap::new())
            .unwrap();
        let loaded = gw.load_checkpoint(&cp).unwrap();
        assert_eq!(loaded.completed_steps, vec!["a"]);
    }
}
