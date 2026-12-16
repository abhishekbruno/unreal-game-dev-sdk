use chrono::{DateTime, Utc};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::fs::File;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::Command;

/// Parsed header inspection result for an Autodesk/Kaydara FBX file (binary or ASCII).
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct FbxBinaryInfo {
    pub valid: bool,
    pub is_binary: bool,
    pub version: Option<u32>,
    pub file_size_bytes: u64,
    pub header_signature: String,
    pub notes: Vec<String>,
}

/// Discovered Blender CLI toolchain details.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct BlenderToolchainInfo {
    pub installed: bool,
    pub executable_path: Option<String>,
    pub version_string: Option<String>,
    pub discovery_source: String,
}

/// Supported zero-cost asset production execution backends.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum AssetPipelineBackend {
    BlenderProcedural,
    LocalGpu,
    GoogleColabMcp,
}

/// Supported generative / procedural stage kinds inside the asset production pipeline.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum AiModelKind {
    BlenderPythonMesh,
    FooocusSdxl,
    Hunyuan3d2,
}

/// Declarative preflight job specification before launching procedural or AI 3D asset generation.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct AssetPipelineJobSpec {
    pub job_id: String,
    pub asset_name: String,
    pub backend: AssetPipelineBackend,
    pub model_kind: AiModelKind,
    #[serde(default)]
    pub budget_inr: u64,
    #[serde(default)]
    pub requires_blender_fbx_export: bool,
    #[serde(default)]
    pub target_triangles: u32,
}

/// Preflight gate result enforcing zero-cost compliance, VRAM requirements, and fallback routing.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct AssetPipelinePreflight {
    pub job_id: String,
    pub asset_name: String,
    pub backend: AssetPipelineBackend,
    pub model_kind: AiModelKind,
    pub allowed: bool,
    pub zero_cost_compliant: bool,
    pub detected_vram_mb: Option<u64>,
    pub required_vram_mb: u64,
    pub blender: BlenderToolchainInfo,
    pub recommended_fallback: Option<AssetPipelineBackend>,
    pub blockers: Vec<String>,
    pub warnings: Vec<String>,
}

/// Tracked SDK-owned child process record to prevent termination of unrelated host processes.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct OwnedAssetProcessRecord {
    pub job_id: String,
    pub pid: u32,
    pub executable: String,
    pub backend: AssetPipelineBackend,
    pub owned_by_sdk: bool,
    pub started_at: DateTime<Utc>,
}

const FBX_BINARY_MAGIC: &[u8; 21] = b"Kaydara FBX Binary  \0";

/// Inspects an `.fbx` file header (binary Kaydara signature + version, or ASCII `; FBX` header).
pub fn inspect_fbx_header(path: &Path) -> SdkResult<FbxBinaryInfo> {
    let meta = std::fs::metadata(path)?;
    let size = meta.len();
    let mut f = File::open(path)?;
    let mut buf = [0u8; 64];
    let n = f.read(&mut buf)?;
    let slice = &buf[..n];

    if slice.len() >= 27
        && &slice[..21] == FBX_BINARY_MAGIC
        && slice[21] == 0x1A
        && slice[22] == 0x00
    {
        let ver = u32::from_le_bytes([slice[23], slice[24], slice[25], slice[26]]);
        let mut notes = Vec::new();
        if ver < 7100 {
            notes.push(format!(
                "legacy FBX binary version {ver}; UE 5.8 prefers 7400+ (FBX 2014/2020)"
            ));
        }
        return Ok(FbxBinaryInfo {
            valid: size > 27,
            is_binary: true,
            version: Some(ver),
            file_size_bytes: size,
            header_signature: "Kaydara FBX Binary".into(),
            notes,
        });
    }

    let ascii_prefix = String::from_utf8_lossy(slice);
    if ascii_prefix.starts_with("; FBX") {
        return Ok(FbxBinaryInfo {
            valid: size > 16,
            is_binary: false,
            version: None,
            file_size_bytes: size,
            header_signature: "; FBX (ASCII)".into(),
            notes: vec![
                "ASCII FBX detected; binary FBX (version 7400/7500) is preferred for faster Unreal import"
                    .into(),
            ],
        });
    }

    Ok(FbxBinaryInfo {
        valid: false,
        is_binary: false,
        version: None,
        file_size_bytes: size,
        header_signature: "unknown".into(),
        notes: vec!["missing Kaydara FBX Binary signature or ASCII '; FBX' header".into()],
    })
}

/// Discovers Blender via explicit override, `BLENDER_EXE`/`BLENDER_BIN` env vars, PATH, or standard install dirs.
pub fn discover_blender_installation(explicit_path: Option<&Path>) -> BlenderToolchainInfo {
    let mut candidates: Vec<(PathBuf, &'static str)> = Vec::new();
    if let Some(p) = explicit_path {
        candidates.push((p.to_path_buf(), "explicit_arg"));
    }
    for var in ["BLENDER_EXE", "BLENDER_BIN"] {
        if let Ok(val) = std::env::var(var)
            && !val.trim().is_empty()
        {
            candidates.push((PathBuf::from(val.trim()), "env_var"));
        }
    }

    if let Ok(out) = Command::new("where.exe").arg("blender.exe").output()
        && out.status.success()
    {
        for line in String::from_utf8_lossy(&out.stdout).lines() {
            let trimmed = line.trim();
            if !trimmed.is_empty() {
                candidates.push((PathBuf::from(trimmed), "path_lookup"));
            }
        }
    }

    if let Ok(pf) = std::env::var("ProgramFiles") {
        let base = PathBuf::from(pf).join("Blender Foundation");
        collect_blender_subdirs(&base, "program_files", &mut candidates);
    }
    if let Ok(local_app) = std::env::var("LOCALAPPDATA") {
        let base = PathBuf::from(local_app)
            .join("Programs")
            .join("Blender Foundation");
        collect_blender_subdirs(&base, "local_appdata", &mut candidates);
    }

    for (exe, source) in candidates {
        if exe.is_file()
            && let Some(ver) = probe_blender_version(&exe)
        {
            return BlenderToolchainInfo {
                installed: true,
                executable_path: Some(exe.to_string_lossy().into_owned()),
                version_string: Some(ver),
                discovery_source: source.to_string(),
            };
        }
    }

    BlenderToolchainInfo {
        installed: false,
        executable_path: None,
        version_string: None,
        discovery_source: "none_found".into(),
    }
}

fn collect_blender_subdirs(
    base: &Path,
    source: &'static str,
    out: &mut Vec<(PathBuf, &'static str)>,
) {
    let Ok(entries) = std::fs::read_dir(base) else {
        return;
    };
    let mut dirs: Vec<PathBuf> = entries
        .filter_map(|e| e.ok().map(|entry| entry.path()))
        .filter(|p| p.is_dir())
        .collect();
    dirs.sort();
    dirs.reverse();
    for dir in dirs {
        out.push((dir.join("blender.exe"), source));
    }
}

fn probe_blender_version(exe: &Path) -> Option<String> {
    let out = Command::new(exe).arg("--version").output().ok()?;
    if !out.status.success() {
        return None;
    }
    String::from_utf8_lossy(&out.stdout)
        .lines()
        .find(|line| line.contains("Blender"))
        .map(|s| s.trim().to_string())
}

/// Validates hardware VRAM, zero-cost constraints, and Blender availability before launching an asset job.
pub fn preflight_asset_pipeline_job(
    spec: &AssetPipelineJobSpec,
    detected_vram_mb: Option<u64>,
    uccb_mcp_available: bool,
    blender_override: Option<&Path>,
) -> AssetPipelinePreflight {
    let mut blockers = Vec::new();
    let mut warnings = Vec::new();
    let zero_cost_compliant = spec.budget_inr == 0;
    if !zero_cost_compliant {
        blockers.push(format!(
            "budget_inr must be 0 under the zero-cost policy (got {})",
            spec.budget_inr
        ));
    }

    let required_vram_mb = match (spec.backend, spec.model_kind) {
        (AssetPipelineBackend::LocalGpu, AiModelKind::FooocusSdxl) => 6144,
        (AssetPipelineBackend::LocalGpu, AiModelKind::Hunyuan3d2) => 8192,
        (AssetPipelineBackend::LocalGpu, AiModelKind::BlenderPythonMesh) => 1024,
        (AssetPipelineBackend::GoogleColabMcp, _) => 0,
        (AssetPipelineBackend::BlenderProcedural, _) => 512,
    };

    let blender = discover_blender_installation(blender_override);
    if (spec.backend == AssetPipelineBackend::BlenderProcedural || spec.requires_blender_fbx_export)
        && !blender.installed
    {
        blockers
            .push("Blender executable not discovered; pass --blender or set BLENDER_EXE".into());
    }

    let mut recommended_fallback = None;
    match spec.backend {
        AssetPipelineBackend::LocalGpu => match detected_vram_mb {
            Some(vram) if vram < required_vram_mb => {
                blockers.push(format!(
                    "local GPU has {vram} MB dedicated VRAM, below {required_vram_mb} MB required for {:?}; switch to Google Colab MCP or Blender procedural",
                    spec.model_kind
                ));
                recommended_fallback = Some(if uccb_mcp_available {
                    AssetPipelineBackend::GoogleColabMcp
                } else {
                    AssetPipelineBackend::BlenderProcedural
                });
            }
            None if required_vram_mb >= 6144 => {
                warnings.push(
                    "dedicated GPU VRAM unknown; verify >= 8 GB VRAM before running local SDXL/Hunyuan3D-2"
                        .into(),
                );
            }
            _ => {}
        },
        AssetPipelineBackend::GoogleColabMcp if !uccb_mcp_available => {
            blockers.push(
                "google_colab_mcp backend requested but uccb MCP server is not configured".into(),
            );
            recommended_fallback = Some(AssetPipelineBackend::BlenderProcedural);
        }
        AssetPipelineBackend::BlenderProcedural
            if matches!(
                spec.model_kind,
                AiModelKind::FooocusSdxl | AiModelKind::Hunyuan3d2
            ) =>
        {
            warnings.push(
                "BlenderProcedural backend executes deterministic Blender geometry/materials rather than diffusion/Hunyuan weights"
                    .into(),
            );
        }
        _ => {}
    }

    if spec.target_triangles > 250_000 {
        warnings.push(format!(
            "target_triangles={} is high for real-time props; generate LOD0..LOD3 and simple UCX collision",
            spec.target_triangles
        ));
    }

    AssetPipelinePreflight {
        job_id: spec.job_id.clone(),
        asset_name: spec.asset_name.clone(),
        backend: spec.backend,
        model_kind: spec.model_kind,
        allowed: blockers.is_empty(),
        zero_cost_compliant,
        detected_vram_mb,
        required_vram_mb,
        blender,
        recommended_fallback,
        blockers,
        warnings,
    }
}

/// Creates a tracked process record owned explicitly by the SDK job scheduler.
pub fn new_owned_process_record(
    job_id: impl Into<String>,
    pid: u32,
    executable: impl Into<String>,
    backend: AssetPipelineBackend,
) -> OwnedAssetProcessRecord {
    OwnedAssetProcessRecord {
        job_id: job_id.into(),
        pid,
        executable: executable.into(),
        backend,
        owned_by_sdk: true,
        started_at: Utc::now(),
    }
}

/// Verifies ownership before terminating or signalling any asset-pipeline child PID.
pub fn ensure_process_owned(record: &OwnedAssetProcessRecord) -> SdkResult<()> {
    if !record.owned_by_sdk || record.pid == 0 {
        return Err(SdkError::SecurityViolation(format!(
            "refusing to terminate unrelated or invalid process pid={} (job={})",
            record.pid, record.job_id
        )));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::atomic_write_bytes;
    use tempfile::tempdir;

    #[test]
    fn fbx_header_inspector_detects_binary_and_rejects_invalid() {
        let dir = tempdir().unwrap();
        let valid_fbx = dir.path().join("prop.fbx");
        let mut bytes = Vec::new();
        bytes.extend_from_slice(FBX_BINARY_MAGIC);
        bytes.push(0x1A);
        bytes.push(0x00);
        bytes.extend_from_slice(&7500u32.to_le_bytes());
        bytes.extend_from_slice(&[0u8; 32]);
        atomic_write_bytes(&valid_fbx, &bytes).unwrap();

        let info = inspect_fbx_header(&valid_fbx).unwrap();
        assert!(info.valid);
        assert!(info.is_binary);
        assert_eq!(info.version, Some(7500));

        let bad_fbx = dir.path().join("bad.fbx");
        atomic_write_bytes(&bad_fbx, b"NOT_AN_FBX_FILE").unwrap();
        let bad = inspect_fbx_header(&bad_fbx).unwrap();
        assert!(!bad.valid);
    }

    #[test]
    fn preflight_gates_4gb_vram_hunyuan_and_zero_cost() {
        let spec = AssetPipelineJobSpec {
            job_id: "job-1".into(),
            asset_name: "SM_Manifold".into(),
            backend: AssetPipelineBackend::LocalGpu,
            model_kind: AiModelKind::Hunyuan3d2,
            budget_inr: 0,
            requires_blender_fbx_export: false,
            target_triangles: 12_000,
        };
        let blocked = preflight_asset_pipeline_job(&spec, Some(4096), true, None);
        assert!(!blocked.allowed);
        assert!(blocked.zero_cost_compliant);
        assert_eq!(
            blocked.recommended_fallback,
            Some(AssetPipelineBackend::GoogleColabMcp)
        );

        let paid = AssetPipelineJobSpec {
            budget_inr: 500,
            ..spec
        };
        let paid_res = preflight_asset_pipeline_job(&paid, Some(16384), true, None);
        assert!(!paid_res.allowed);
        assert!(!paid_res.zero_cost_compliant);
    }

    #[test]
    fn owned_process_guard_rejects_unowned_pids() {
        let owned = new_owned_process_record(
            "job-blender",
            12345,
            "blender.exe",
            AssetPipelineBackend::BlenderProcedural,
        );
        assert!(ensure_process_owned(&owned).is_ok());

        let unowned = OwnedAssetProcessRecord {
            owned_by_sdk: false,
            ..owned
        };
        assert!(ensure_process_owned(&unowned).is_err());
    }
}
