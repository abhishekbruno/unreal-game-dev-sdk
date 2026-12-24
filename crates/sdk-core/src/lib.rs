use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fmt;
use std::path::{Component, Path, PathBuf};
use thiserror::Error;
use uuid::Uuid;

pub mod replay;
pub mod simulation_random;
pub mod spatial;
pub mod world_state;

#[derive(Debug, Error)]
pub enum SdkError {
    #[error("invalid identifier: {0}")]
    InvalidIdentifier(String),
    #[error("path containment violation: {0}")]
    PathViolation(String),
    #[error("security policy violation: {0}")]
    SecurityViolation(String),
    #[error("identity verification failed: {0}")]
    IdentityMismatch(String),
    #[error("registry error: {0}")]
    Registry(String),
    #[error("capability not found: {0}")]
    CapabilityNotFound(String),
    #[error("capability blocked or unverified: {0}")]
    CapabilityBlocked(String),
    #[error("operator approval required for: {0}")]
    ApprovalRequired(String),
    #[error("dirty unreal world state blocks operation: {0}")]
    DirtyWorldBlocked(String),
    #[error("unreal bridge error: {0}")]
    Bridge(String),
    #[error("workflow error: {0}")]
    Workflow(String),
    #[error("operation timed out after {0} ms")]
    Timeout(u64),
    #[error("operation cancelled")]
    Cancelled,
    #[error("io error: {0}")]
    Io(#[from] std::io::Error),
    #[error("json error: {0}")]
    Json(#[from] serde_json::Error),
}

pub type SdkResult<T> = Result<T, SdkError>;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum StudioId {
    UnrealCore,
    GameArchitect,
    CharacterStudio,
    WorldStudio,
    GameplayStudio,
    VisualStudio,
    ProductionStudio,
    AssetProductionStudio,
}

impl StudioId {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::UnrealCore => "unreal-core",
            Self::GameArchitect => "game-architect",
            Self::CharacterStudio => "character-studio",
            Self::WorldStudio => "world-studio",
            Self::GameplayStudio => "gameplay-studio",
            Self::VisualStudio => "visual-studio",
            Self::ProductionStudio => "production-studio",
            Self::AssetProductionStudio => "asset-production-studio",
        }
    }

    pub fn all() -> [StudioId; 8] {
        [
            Self::UnrealCore,
            Self::GameArchitect,
            Self::CharacterStudio,
            Self::WorldStudio,
            Self::GameplayStudio,
            Self::VisualStudio,
            Self::ProductionStudio,
            Self::AssetProductionStudio,
        ]
    }
}

impl fmt::Display for StudioId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum CapabilityStatus {
    KnowledgeOnly,
    NativeRust,
    ReadOnlyVerified,
    PartiallyVerified,
    BridgeVerified,
    LiveVerified,
    FallbackVerified,
    Blocked,
    #[serde(alias = "NOT_TESTED")]
    Untested,
}

/// Fine-grained evidence verification tier distinguishing resource inspection,
/// license clearance, schema validation, Blender export, headless UE, live UE, and human visual review.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum VerificationLevel {
    SourceInspected,
    DependencyAudited,
    LicenseCleared,
    Quarantined,
    SchemaValidated,
    OfflineVerified,
    BlenderVerified,
    UnrealHeadlessVerified,
    LiveUnrealVerified,
    HumanVisualReviewed,
    FallbackVerified,
    Blocked,
    Untested,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum ExecutionRoute {
    None,
    RustNative,
    BridgeMcpReadOnly,
    BridgeMcpGuardedMutation,
    UnrealPython,
    UnrealCpp,
    ExternalTool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum CapabilityPriority {
    Critical,
    High,
    Medium,
    Low,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CapabilityV2 {
    pub id: String,
    pub description: String,
    pub studio: StudioId,
    pub primary_skill: String,
    #[serde(default)]
    pub specialist_skills: Vec<String>,
    #[serde(default)]
    pub supported_unreal_versions: Vec<String>,
    #[serde(default)]
    pub input_schema: serde_json::Value,
    #[serde(default)]
    pub output_schema: serde_json::Value,
    #[serde(default)]
    pub rust_handler: Option<String>,
    pub unreal_route: ExecutionRoute,
    #[serde(default)]
    pub required_mcp_tools: Vec<String>,
    #[serde(default)]
    pub optional_mcp_tools: Vec<String>,
    #[serde(default)]
    pub permissions: Vec<String>,
    #[serde(default)]
    pub dependencies: Vec<String>,
    pub verification_procedure: String,
    pub status: CapabilityStatus,
    #[serde(default)]
    pub verification_level: Option<VerificationLevel>,
    pub priority: CapabilityPriority,
    #[serde(default)]
    pub test_evidence: Vec<String>,
    #[serde(default)]
    pub limitations: Vec<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum SkillIntelligenceLevel {
    KnowledgeOnly,
    ReferenceAssisted,
    ScriptAssisted,
    McpEnabled,
    NativeToolEnabled,
    ImplementedUntested,
    OfflineVerified,
    LiveUnrealVerified,
    PackagedRuntimeVerified,
    Experimental,
    Blocked,
    Quarantined,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SkillRecord {
    pub name: String,
    pub studio: StudioId,
    pub path: String,
    pub license: String,
    pub source: String,
    pub status: String,
    #[serde(default)]
    pub intelligence_level: Option<SkillIntelligenceLevel>,
    #[serde(default)]
    pub capabilities: Vec<String>,
    #[serde(default)]
    pub reference_count: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProjectIdentity {
    pub project_name: String,
    pub uproject_path: PathBuf,
    pub engine_root: PathBuf,
    pub engine_version: String,
    pub plugins: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutionRequest {
    pub request_id: Uuid,
    pub capability_id: String,
    pub studio: StudioId,
    pub arguments: serde_json::Value,
    pub operator_approved: bool,
    pub read_only: bool,
    pub timeout_ms: u64,
    pub project_path: Option<PathBuf>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutionResponse {
    pub request_id: Uuid,
    pub capability_id: String,
    pub success: bool,
    pub route_used: ExecutionRoute,
    pub duration_ms: u128,
    pub output: serde_json::Value,
    pub evidence: Vec<String>,
    pub error: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CheckpointRecord {
    pub checkpoint_id: Uuid,
    pub workflow_id: String,
    pub created_at: DateTime<Utc>,
    pub completed_steps: Vec<String>,
    pub pending_steps: Vec<String>,
    pub metadata: BTreeMap<String, serde_json::Value>,
}

/// Validates kebab-case SDK identifiers (`[a-z][a-z0-9]*(?:-[a-z0-9]+)*`).
pub fn is_valid_identifier(id: &str) -> bool {
    if id.is_empty() || !id.bytes().next().is_some_and(|b| b.is_ascii_lowercase()) {
        return false;
    }
    let mut prev_hyphen = false;
    for b in id.bytes() {
        if b == b'-' {
            if prev_hyphen {
                return false;
            }
            prev_hyphen = true;
        } else if b.is_ascii_lowercase() || b.is_ascii_digit() {
            prev_hyphen = false;
        } else {
            return false;
        }
    }
    !prev_hyphen
}

/// Safely resolves a relative path inside `root`, rejecting traversal, anchors, or drive letters.
pub fn safe_child(root: &Path, relative: &Path) -> SdkResult<PathBuf> {
    if relative.as_os_str().is_empty() {
        return Err(SdkError::PathViolation("empty relative path".into()));
    }
    for comp in relative.components() {
        match comp {
            Component::Prefix(_) | Component::RootDir | Component::ParentDir => {
                return Err(SdkError::PathViolation(format!(
                    "path escapes root: {}",
                    relative.display()
                )));
            }
            Component::CurDir | Component::Normal(_) => {}
        }
    }
    let s = relative.to_string_lossy();
    if s.contains(':') {
        return Err(SdkError::PathViolation(format!(
            "drive or alternate data stream syntax rejected: {s}"
        )));
    }
    let root_canon = std::fs::canonicalize(root)?;
    let joined = root_canon.join(relative);
    if joined == root_canon || !joined.starts_with(&root_canon) {
        return Err(SdkError::PathViolation(format!(
            "resolved path escapes root: {}",
            joined.display()
        )));
    }
    if joined.exists() {
        let target_canon = std::fs::canonicalize(&joined)?;
        if !target_canon.starts_with(&root_canon) {
            return Err(SdkError::PathViolation(format!(
                "canonical target escapes root: {}",
                target_canon.display()
            )));
        }
        Ok(target_canon)
    } else {
        Ok(joined)
    }
}

pub fn discover_sdk_root(start: &Path) -> SdkResult<PathBuf> {
    let mut cur = Some(start);
    while let Some(dir) = cur {
        if dir.join("Cargo.toml").is_file() && dir.join("registry").is_dir() {
            return Ok(dir.to_path_buf());
        }
        cur = dir.parent();
    }
    Err(SdkError::Registry(format!(
        "could not locate SDK root from {}",
        start.display()
    )))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn identifier_validation_matches_v1_contract() {
        assert!(is_valid_identifier("sdk-game-director"));
        assert!(is_valid_identifier("ue-sdk-quality-certification"));
        assert!(is_valid_identifier("a1-b2"));
        assert!(!is_valid_identifier(""));
        assert!(!is_valid_identifier("-bad"));
        assert!(!is_valid_identifier("bad-"));
        assert!(!is_valid_identifier("bad--id"));
        assert!(!is_valid_identifier("BadCase"));
    }

    #[test]
    fn safe_child_rejects_traversal_and_colons() {
        let dir = std::env::current_dir().unwrap();
        assert!(safe_child(&dir, Path::new("../SKILL.md")).is_err());
        assert!(safe_child(&dir, Path::new("/SKILL.md")).is_err());
        assert!(safe_child(&dir, Path::new("x:alternate")).is_err());
    }
}
