use rmcp::{
    ErrorData as McpError,
    handler::server::wrapper::{Json, Parameters},
    schemars, serve_server, tool, tool_router,
    transport::io::stdio,
};
use sdk_assets::{
    AssetPipelineJobSpec, CharacterMotionClip, check_character_toolchain,
    discover_blender_installation, generate_character_profiles, inspect_dna_file,
    inspect_fbx_header, inspect_glb_header, preflight_asset_pipeline_job, route_character_prompt,
    validate_character_motion_clip, verify_disk_package,
};
use sdk_capabilities::CapabilityRegistry;
use sdk_core::replay::CounterRandom;
use sdk_core::simulation_random::{ALGORITHM, Philox4x32};
use sdk_core::{CapabilityPriority, CapabilityStatus, SdkResult, StudioId};
use sdk_core::{replay, spatial, world_state};
use sdk_geometry::{
    BuildingSpec, HydrologyParams, MeshInput, MeshOptimizeRequest, SdfMeshRequest,
    TerrainErosionRequest, UvPackRequest, analyze_hydrology, generate_building, inspect, mesh_sdf,
    optimize as optimize_mesh, pack_uv, simulate_erosion,
};
use sdk_orchestrator::ExecutionGateway;
use sdk_orchestrator::simulation::parallel;
use sdk_orchestrator::simulation::{self, events};
use sdk_physics::{
    ConsistencyRequest, FractureRequest, MaterialValidateRequest, PhysicsWorkload,
    StabilityRequest, StructureRequest, analyze_structure, check_stability,
    estimate_physics_budget, propagate_fracture, validate_materials, verify_consistency,
};
use sdk_rendering::engineering;
use sdk_rendering::simulation_budget::Workload;
use sdk_rendering::{
    PerformanceSample, RenderingProfileId, ShaderValidationRequest, analyze_performance_samples,
    apply_rendering_profile_guarded, discover_dxc_compiler, discover_unreal_engines,
    generate_rendering_profiles, inspect_system_hardware, read_rendering_status,
    resolve_gpu_compatibility, rollback_rendering_config, validate_hlsl_shader,
};
use sdk_telemetry::TelemetryLogger;
use sdk_unreal_adapter::navigation;
use sdk_unreal_adapter::runtime_exchange;
use sdk_unreal_adapter::{
    LoopbackUnrealClient, analyze_unreal_log, discover_engine_modules_and_plugins,
    discover_metahuman_native_stack, inspect_uproject, probe_bridge_status,
};
use sdk_visual::{
    AtmosphereWeatherSpec, ExpertQualityGateInput, MaterialSpec, VisualCertificationInput,
    certify_visual_quality, compare_before_after, evaluate_expert_quality_gate,
    inspect_visual_evidence, validate_atmosphere_spec, validate_material_spec,
};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Duration;

#[derive(Clone)]
pub struct SdkMcpServer {
    sdk_root: PathBuf,
    registry: Arc<CapabilityRegistry>,
    #[allow(dead_code)]
    gateway: Arc<ExecutionGateway>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct ListCapabilitiesParams {
    pub studio: Option<String>,
    pub status: Option<String>,
    pub priority: Option<String>,
    pub query: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct InspectCapabilityParams {
    pub id: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct SpatialBatchParams {
    pub batch: String,
    #[schemars(with = "Option<String>")]
    pub strategy: Option<spatial::QueryStrategy>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct KernelDocument {
    pub document: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct RandomSampleParams {
    pub world: String,
    pub system: String,
    pub entity: String,
    /// Decimal u64 text.
    pub seed: String,
    pub tick: u64,
    /// Decimal u64 text.
    pub sample: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct EventBatch {
    world: uuid::Uuid,
    since_tick: u64,
    through_tick: u64,
    max_count: usize,
    max_bytes: usize,
    subscriptions: Vec<events::Subscription>,
    events: Vec<events::Event>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ParallelFixture {
    tasks: Vec<simulation::Task>,
    workers: Option<usize>,
    work_budget: u32,
    cancelled: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct PressureFixture {
    samples: Vec<engineering::Sample>,
    worker_limit: usize,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ScheduleFixture {
    profile: String,
    tasks: Vec<simulation::Task>,
    work_budget: u32,
    failures: BTreeSet<String>,
    cancel_before: Option<String>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct WorkloadRequest {
    profile: String,
    demand: Option<Workload>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct NavigationFixture {
    request: navigation::Request,
    capture: navigation::NativeCapture,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct ReplayPrepareParams {
    pub base: String,
    pub replay: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct SimulationClockParams {
    pub initial_tick: u64,
    pub rate_hz: u32,
    pub max_steps: u32,
    pub frames: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct WorldStateValidateParams {
    pub snapshot: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct WorldStateDeltaParams {
    pub base: String,
    pub target: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct WorldStateRestoreParams {
    pub base: String,
    pub delta: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct ListSkillsParams {
    pub studio: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct InspectProjectParams {
    pub uproject_path: String,
    pub engine_root: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct VerifyPackageParams {
    pub path: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct BridgeStatusParams {
    pub endpoint: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct UnrealReadToolParams {
    pub endpoint: String,
    pub uproject_path: String,
    pub engine_root: String,
    pub toolset_name: String,
    pub tool_name: String,
    #[serde(default)]
    pub arguments: Value,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct HardwareInspectParams {
    pub engine_root: Option<String>,
    pub project_root: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct RenderingStatusParams {
    pub uproject_path: String,
    pub engine_root: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct RenderingApplyParams {
    pub uproject_path: String,
    pub engine_root: Option<String>,
    pub profile: String,
    #[serde(default)]
    pub operator_approved: bool,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct RenderingRollbackParams {
    pub uproject_path: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct ValidateMaterialParams {
    pub spec: MaterialSpec,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct ValidateAtmosphereParams {
    pub spec: AtmosphereWeatherSpec,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct AnalyzePerformanceParams {
    pub samples: Vec<PerformanceSample>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct VisualDirParams {
    pub directory: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct VisualCompareParams {
    pub before_dir: String,
    pub after_dir: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct VisualCertifyParams {
    pub input: VisualCertificationInput,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct BlenderStatusParams {
    pub explicit_path: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct PreflightAssetPipelineParams {
    pub spec: AssetPipelineJobSpec,
    pub explicit_blender_path: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct InspectDiskAssetParams {
    pub path: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct EvaluateExpertGateParams {
    pub input: ExpertQualityGateInput,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct CharacterMotionValidateParams {
    pub clip: CharacterMotionClip,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct CharacterDnaInspectParams {
    pub path: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct CharacterProfilesParams {
    pub vram_mb: Option<u64>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct CharacterRouteParams {
    pub prompt: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct CharacterDepsParams {
    pub engine_root: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema, Default)]
pub struct NativeDiscoverEngineParams {
    pub engine_root: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct NativeMetaHumanStackParams {
    pub engine_root: Option<String>,
    pub uproject_path: Option<String>,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct ShaderValidateParams {
    pub request: ShaderValidationRequest,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct NativeDiagnoseLogParams {
    pub log_text: String,
}

#[derive(Debug, Deserialize, schemars::JsonSchema)]
pub struct NativeRouteParams {
    pub prompt: String,
}

#[derive(Debug, Serialize, schemars::JsonSchema)]
pub struct JsonPayload {
    pub data: Value,
}

fn decode_simulation_document<T: serde::de::DeserializeOwned>(raw: &str) -> Result<T, McpError> {
    if raw.len() > world_state::MAX_DOCUMENT {
        return Err(McpError::invalid_params(
            "simulation document exceeds 4 MiB",
            None,
        ));
    }
    serde_json::from_str(raw).map_err(|error| McpError::invalid_params(error.to_string(), None))
}

fn simulation_payload(value: impl Serialize) -> Result<Json<JsonPayload>, McpError> {
    serde_json::to_value(value)
        .map(|data| Json(JsonPayload { data }))
        .map_err(|error| McpError::internal_error(error.to_string(), None))
}

fn simulation_profile(value: &str) -> SdkResult<Workload> {
    let profile = if value.eq_ignore_ascii_case("high") {
        RenderingProfileId::Quality
    } else {
        RenderingProfileId::parse(value)?
    };
    Workload::limits(profile)
}

fn kernel_error(error: impl std::fmt::Display) -> McpError {
    McpError::invalid_params(error.to_string(), None)
}

fn parse_studio(s: &str) -> Result<StudioId, McpError> {
    serde_json::from_value(Value::String(s.to_string()))
        .map_err(|_| McpError::invalid_params(format!("unknown studio: {s}"), None))
}

fn parse_status(s: &str) -> Result<CapabilityStatus, McpError> {
    serde_json::from_value(Value::String(s.to_ascii_uppercase()))
        .map_err(|_| McpError::invalid_params(format!("unknown status: {s}"), None))
}

fn parse_priority(s: &str) -> Result<CapabilityPriority, McpError> {
    serde_json::from_value(Value::String(s.to_ascii_uppercase()))
        .map_err(|_| McpError::invalid_params(format!("unknown priority: {s}"), None))
}

fn allowed_read_tools() -> BTreeSet<(&'static str, &'static str)> {
    [
        (
            "AntigravityWorldState.BridgeWorldStateToolset",
            "GetWorldState",
        ),
        (
            "editor_toolset.toolsets.scene.SceneTools",
            "get_current_level",
        ),
        ("editor_toolset.toolsets.scene.SceneTools", "find_actors"),
        ("editor_toolset.toolsets.scene.SceneTools", "get_folders"),
        ("editor_toolset.toolsets.actor.ActorTools", "get_label"),
        (
            "editor_toolset.toolsets.actor.ActorTools",
            "get_actor_transform",
        ),
        (
            "editor_toolset.toolsets.actor.ActorTools",
            "get_actor_bounds",
        ),
        ("editor_toolset.toolsets.actor.ActorTools", "get_components"),
        ("editor_toolset.toolsets.asset.AssetTools", "exists"),
        ("editor_toolset.toolsets.asset.AssetTools", "is_dirty"),
        (
            "editor_toolset.toolsets.asset.AssetTools",
            "get_asset_class",
        ),
        (
            "editor_toolset.toolsets.object.ObjectTools",
            "get_properties",
        ),
        (
            "editor_toolset.toolsets.object.ObjectTools",
            "list_properties",
        ),
        (
            "editor_toolset.toolsets.blueprint.BlueprintTools",
            "list_graphs",
        ),
        (
            "editor_toolset.toolsets.blueprint.BlueprintTools",
            "list_variables",
        ),
        (
            "editor_toolset.toolsets.blueprint.BlueprintTools",
            "list_functions",
        ),
        (
            "editor_toolset.toolsets.blueprint.BlueprintTools",
            "get_graph",
        ),
        ("EditorToolset.EditorAppToolset", "IsPIERunning"),
        ("EditorToolset.EditorAppToolset", "GetSelectedActors"),
        ("EditorToolset.EditorAppToolset", "GetOpenAssets"),
        ("EditorToolset.LogsToolset", "GetLogEntries"),
    ]
    .into_iter()
    .collect()
}

impl SdkMcpServer {
    pub fn new(sdk_root: impl Into<PathBuf>) -> SdkResult<Self> {
        let sdk_root = sdk_root.into();
        let registry = Arc::new(CapabilityRegistry::load_from_root(&sdk_root)?);
        let telemetry = Arc::new(TelemetryLogger::new(
            sdk_root
                .join("reports")
                .join("local")
                .join("mcp-audit.ndjson"),
        ));
        let gateway = Arc::new(ExecutionGateway::new(
            Arc::clone(&registry),
            telemetry,
            sdk_root.join(".local").join("checkpoints"),
        ));
        Ok(Self {
            sdk_root,
            registry,
            gateway,
        })
    }
}

#[tool_router(server_handler)]
impl SdkMcpServer {
    #[tool(
        name = "list_studios",
        description = "List all seven Unreal Game Development SDK studios and summary counts"
    )]
    fn list_studios(&self) -> Json<JsonPayload> {
        let summary = self.registry.summary();
        let studios: Vec<Value> = StudioId::all()
            .into_iter()
            .map(|studio| {
                let cap_count = self.registry.filter(Some(studio), None, None, None).len();
                let skill_count = self
                    .registry
                    .skills()
                    .iter()
                    .filter(|s| s.studio == studio)
                    .count();
                json!({
                    "studio": studio.as_str(),
                    "capabilities": cap_count,
                    "skills": skill_count
                })
            })
            .collect();
        Json(JsonPayload {
            data: json!({ "sdk_root": self.sdk_root, "summary": summary, "studios": studios }),
        })
    }

    #[tool(
        name = "list_capabilities",
        description = "Discover SDK capabilities filtered by studio, status, priority, or keyword query"
    )]
    fn list_capabilities(
        &self,
        Parameters(params): Parameters<ListCapabilitiesParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let studio = params.studio.as_deref().map(parse_studio).transpose()?;
        let status = params.status.as_deref().map(parse_status).transpose()?;
        let priority = params.priority.as_deref().map(parse_priority).transpose()?;
        let items: Vec<Value> = self
            .registry
            .filter(studio, status, priority, params.query.as_deref())
            .into_iter()
            .map(|c| {
                json!({
                    "id": c.id,
                    "studio": c.studio,
                    "primary_skill": c.primary_skill,
                    "status": c.status,
                    "priority": c.priority,
                    "unreal_route": c.unreal_route,
                    "description": c.description
                })
            })
            .collect();
        Ok(Json(JsonPayload {
            data: json!({ "count": items.len(), "capabilities": items }),
        }))
    }

    #[tool(
        name = "inspect_capability",
        description = "Inspect full metadata, schema, Unreal execution route, permissions, and evidence for a capability ID"
    )]
    fn inspect_capability(
        &self,
        Parameters(params): Parameters<InspectCapabilityParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let cap = self
            .registry
            .get(&params.id)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(cap)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "list_skills",
        description = "List registered V2 Antigravity skills, studios, licenses, and mapped capabilities"
    )]
    fn list_skills(
        &self,
        Parameters(params): Parameters<ListSkillsParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let studio = params.studio.as_deref().map(parse_studio).transpose()?;
        let skills: Vec<_> = self
            .registry
            .skills()
            .iter()
            .filter(|s| studio.is_none_or(|st| s.studio == st))
            .collect();
        Ok(Json(JsonPayload {
            data: json!({ "count": skills.len(), "skills": skills }),
        }))
    }

    #[tool(
        name = "inspect_project",
        description = "Inspect an Unreal .uproject file and Unreal Engine Build.version without mutating assets"
    )]
    fn inspect_project(
        &self,
        Parameters(params): Parameters<InspectProjectParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let info = inspect_uproject(
            Path::new(&params.uproject_path),
            Path::new(&params.engine_root),
        )
        .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(info)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "verify_disk_package",
        description = "Verify an on-disk Unreal asset/map package and compute its byte length and SHA-256"
    )]
    fn verify_disk_package(
        &self,
        Parameters(params): Parameters<VerifyPackageParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = verify_disk_package(Path::new(&params.path))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "bridge_status",
        description = "Report Antigravity CLI, unreal-antigravity-bridge status, and optional loopback Unreal listener reachability"
    )]
    fn bridge_status(
        &self,
        Parameters(params): Parameters<BridgeStatusParams>,
    ) -> Json<JsonPayload> {
        let status = probe_bridge_status(None, params.endpoint.as_deref());
        Json(JsonPayload {
            data: serde_json::to_value(status).unwrap_or_else(|_| json!({})),
        })
    }

    #[tool(
        name = "unreal_read_tool",
        description = "Execute an allowlisted read-only Unreal MCP tool after verifying loopback endpoint and Windows UnrealEditor.exe identity"
    )]
    async fn unreal_read_tool(
        &self,
        Parameters(params): Parameters<UnrealReadToolParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let allowed = allowed_read_tools();
        if !allowed.contains(&(params.toolset_name.as_str(), params.tool_name.as_str())) {
            return Err(McpError::invalid_params(
                format!(
                    "tool '{}.{}' is not in the read-only allowlist",
                    params.toolset_name, params.tool_name
                ),
                None,
            ));
        }

        let client = LoopbackUnrealClient::new(&params.endpoint, Duration::from_secs(30))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        let proc_info = client
            .verify_listener_for_project(
                Path::new(&params.uproject_path),
                Path::new(&params.engine_root),
            )
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        client
            .initialize()
            .await
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        let args = if params.arguments.is_null() {
            json!({})
        } else {
            params.arguments
        };
        let result = client
            .call_unreal_tool(&params.toolset_name, &params.tool_name, args)
            .await
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: json!({
                "verified_pid": proc_info.pid,
                "result": result
            }),
        }))
    }

    #[tool(
        name = "gpu_inspect",
        description = "Discover local GPU, VRAM, driver, CPU, RAM, display, and UE vendor/procedural plugins"
    )]
    fn gpu_inspect(
        &self,
        Parameters(params): Parameters<HardwareInspectParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let proj = params.project_root.map(PathBuf::from);
        let report = inspect_system_hardware(eng.as_deref(), proj.as_deref())
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(report)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "rendering_compatibility",
        description = "Resolve GPU and UE plugin compatibility matrix for DLSS, DLAA, FG, MFG, FSR, XeSS, TSR, and HWRT"
    )]
    fn rendering_compatibility(
        &self,
        Parameters(params): Parameters<HardwareInspectParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let proj = params.project_root.map(PathBuf::from);
        let hw = inspect_system_hardware(eng.as_deref(), proj.as_deref())
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        let compat = resolve_gpu_compatibility(&hw);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(compat)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "rendering_profiles",
        description = "Generate all 8 hardware-aware rendering profiles (Eco through Custom) for local GPU"
    )]
    fn rendering_profiles(
        &self,
        Parameters(params): Parameters<HardwareInspectParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let proj = params.project_root.map(PathBuf::from);
        let hw = inspect_system_hardware(eng.as_deref(), proj.as_deref())
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        let profiles = generate_rendering_profiles(&hw);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(profiles)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "rendering_status",
        description = "Inspect active Unreal project rendering settings and CVars in DefaultEngine.ini"
    )]
    fn rendering_status(
        &self,
        Parameters(params): Parameters<RenderingStatusParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let status = read_rendering_status(Path::new(&params.uproject_path), eng.as_deref())
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(status)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "rendering_apply_guarded",
        description = "Apply a hardware-validated rendering profile to DefaultEngine.ini with operator approval and rollback checkpoint"
    )]
    fn rendering_apply_guarded(
        &self,
        Parameters(params): Parameters<RenderingApplyParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let uproj = Path::new(&params.uproject_path);
        let proj_root = uproj.parent();
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let hw = inspect_system_hardware(eng.as_deref(), proj_root)
            .map_err(|e| McpError::internal_error(e.to_string(), None))?;
        let compat = resolve_gpu_compatibility(&hw);
        let pid = RenderingProfileId::parse(&params.profile)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        let profile = generate_rendering_profiles(&hw)
            .into_iter()
            .find(|p| p.id == pid)
            .ok_or_else(|| McpError::invalid_params("profile not found", None))?;
        let res =
            apply_rendering_profile_guarded(uproj, &profile, &compat, params.operator_approved)
                .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "rendering_rollback",
        description = "Restore DefaultEngine.ini from the saved SDK rendering checkpoint"
    )]
    fn rendering_rollback(
        &self,
        Parameters(params): Parameters<RenderingRollbackParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let path = rollback_rendering_config(Path::new(&params.uproject_path))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: json!({ "rolled_back": true, "config_path": path }),
        }))
    }

    #[tool(
        name = "validate_material_spec",
        description = "Validate PBR material specification against metallic/roughness bounds, imperfections, and style rules"
    )]
    fn validate_material_spec_tool(
        &self,
        Parameters(params): Parameters<ValidateMaterialParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = validate_material_spec(&params.spec);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "validate_atmosphere_spec",
        description = "Validate atmospheric scattering, volumetric clouds/fog, day/night solar Kelvin, weather state, and EV100 exposure (zero-cost native policy)"
    )]
    fn validate_atmosphere_spec_tool(
        &self,
        Parameters(params): Parameters<ValidateAtmosphereParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = validate_atmosphere_spec(&params.spec);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "analyze_performance",
        description = "Analyze native FPS, displayed FPS, 1% low, thread timings, VRAM usage, and bottleneck"
    )]
    fn analyze_performance_tool(
        &self,
        Parameters(params): Parameters<AnalyzePerformanceParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = analyze_performance_samples(&params.samples)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "visual_inspect_evidence",
        description = "Inspect screenshot directory and enforce multi-angle visual evidence"
    )]
    fn visual_inspect_evidence(
        &self,
        Parameters(params): Parameters<VisualDirParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = inspect_visual_evidence(Path::new(&params.directory))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "visual_compare_evidence",
        description = "Compare Before and After screenshot evidence directories"
    )]
    fn visual_compare_evidence(
        &self,
        Parameters(params): Parameters<VisualCompareParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = compare_before_after(Path::new(&params.before_dir), Path::new(&params.after_dir))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "visual_certify",
        description = "Run visual quality certification separating automated checks, agent score, performance, and human acceptance"
    )]
    fn visual_certify(
        &self,
        Parameters(params): Parameters<VisualCertifyParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let res = certify_visual_quality(&params.input)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(res)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "blender_status",
        description = "Discover installed Blender CLI toolchain for procedural/hard-surface 3D asset production"
    )]
    fn blender_status(
        &self,
        Parameters(params): Parameters<BlenderStatusParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let info = discover_blender_installation(params.explicit_path.as_deref().map(Path::new));
        Ok(Json(JsonPayload {
            data: serde_json::to_value(info)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "preflight_asset_pipeline",
        description = "Validate zero-cost policy, GPU VRAM compatibility, Blender availability, and fallback routing for AI/Blender asset generation"
    )]
    fn preflight_asset_pipeline(
        &self,
        Parameters(params): Parameters<PreflightAssetPipelineParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let vram = inspect_system_hardware(None, None)
            .ok()
            .map(|h| h.primary_gpu.dedicated_vram_mb);
        let uccb_available = std::env::var_os("USERPROFILE")
            .map(|u| {
                PathBuf::from(u)
                    .join(".gemini")
                    .join("antigravity")
                    .join("mcp")
                    .join("uccb")
                    .is_dir()
            })
            .unwrap_or(false);
        let preflight = preflight_asset_pipeline_job(
            &params.spec,
            vram,
            uccb_available,
            params.explicit_blender_path.as_deref().map(Path::new),
        );
        Ok(Json(JsonPayload {
            data: serde_json::to_value(preflight)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "inspect_exported_asset",
        description = "Compute SHA-256 package telemetry and parse GLB or FBX binary/ASCII headers"
    )]
    fn inspect_exported_asset(
        &self,
        Parameters(params): Parameters<InspectDiskAssetParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let path = Path::new(&params.path);
        let pkg =
            verify_disk_package(path).map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        let ext = path
            .extension()
            .and_then(|e| e.to_str())
            .map(|e| e.to_ascii_lowercase());
        let glb = if ext.as_deref() == Some("glb") && path.is_file() {
            Some(
                inspect_glb_header(path)
                    .map_err(|e| McpError::invalid_params(e.to_string(), None))?,
            )
        } else {
            None
        };
        let fbx = if ext.as_deref() == Some("fbx") && path.is_file() {
            Some(
                inspect_fbx_header(path)
                    .map_err(|e| McpError::invalid_params(e.to_string(), None))?,
            )
        } else {
            None
        };
        Ok(Json(JsonPayload {
            data: json!({ "package": pkg, "glb": glb, "fbx": fbx }),
        }))
    }

    #[tool(
        name = "evaluate_expert_visual_gate",
        description = "Evaluate all 13 Expert Visual Quality Gate dimensions with bounded iteration corrective plan against IndustrialOutpost 6/10 baseline"
    )]
    fn evaluate_expert_visual_gate_tool(
        &self,
        Parameters(params): Parameters<EvaluateExpertGateParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let rep = evaluate_expert_quality_gate(&params.input)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "spatial_query_batch",
        description = "Apply in-memory point updates and run bounded radius, region and nearest queries in a versioned centimetre frame"
    )]
    fn spatial_query_batch_tool(
        &self,
        Parameters(params): Parameters<SpatialBatchParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let batch = decode_simulation_document(&params.batch)?;
        let results = spatial::run_batch_with_strategy(batch, params.strategy.unwrap_or_default())
            .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        simulation_payload(results)
    }

    #[tool(
        name = "simulation_random_sample",
        description = "Generate four reproducible Philox4x32-10 simulation words from a world, system, entity, seed, tick and sample address"
    )]
    fn simulation_random_tool(
        &self,
        Parameters(params): Parameters<RandomSampleParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let id = |raw: &str| uuid::Uuid::parse_str(raw).map_err(kernel_error);
        let value = |raw: &str| raw.parse::<u64>().map_err(kernel_error);
        let address = replay::counter_address(
            value(&params.seed)?,
            id(&params.world)?,
            id(&params.system)?,
            id(&params.entity)?,
            params.tick,
            value(&params.sample)?,
        )
        .map_err(kernel_error)?;
        simulation_payload(json!({"algorithm":ALGORITHM,"words":Philox4x32.generate(address)}))
    }

    #[tool(
        name = "simulation_replay_verify",
        description = "Reconstruct offline checkpoint deltas, verify per-tick event counts and report first state divergence"
    )]
    fn simulation_replay_verify_tool(
        &self,
        Parameters(params): Parameters<ReplayPrepareParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request = decode_simulation_document(&params.replay)?;
        simulation_payload(
            replay::verify_delta_replay(&params.base, request).map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "simulation_execute_parallel",
        description = "Run bounded integer partitions on scoped offline workers and publish results in stable dependency order"
    )]
    fn simulation_execute_parallel_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: ParallelFixture = decode_simulation_document(&params.document)?;
        if request.work_budget > 6_000_000 || request.tasks.len() > 256 {
            return Err(kernel_error("parallel fixture exceeds work or task limit"));
        }
        let workers = request.workers.unwrap_or_else(parallel::hardware_workers);
        let cancel = tokio_util::sync::CancellationToken::new();
        if request.cancelled {
            cancel.cancel();
        }
        simulation_payload(
            parallel::execute(
                &request.tasks,
                request.work_budget,
                workers,
                &cancel,
                parallel::compute_partition,
            )
            .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "runtime_exchange_stage",
        description = "Validate and stage checkpoint changes for a single captured Unreal world context"
    )]
    fn runtime_exchange_stage_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        simulation_payload(
            runtime_exchange::stage(decode_simulation_document(&params.document)?)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "hardware_pressure_plan",
        description = "Evaluate measured host samples with bounded pressure, hysteresis and cooldown policies"
    )]
    fn hardware_pressure_plan_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: PressureFixture = decode_simulation_document(&params.document)?;
        simulation_payload(
            engineering::pressure_policy(&request.samples, request.worker_limit)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "compute_noise_fixture",
        description = "Evaluate a bounded integer heightfield on the CPU fallback"
    )]
    fn compute_noise_fixture_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        simulation_payload(
            engineering::noise_cpu(decode_simulation_document(&params.document)?)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "asset_geometry_quality",
        description = "Check measured dimensions, triangle degeneracy, basic PBR evidence and hero detail requirements"
    )]
    fn asset_geometry_quality_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        simulation_payload(
            sdk_assets::engineering_quality::inspect(decode_simulation_document(&params.document)?)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "performance_capture_compare",
        description = "Compare matched performance captures and return a quality-gated retention or rollback proposal"
    )]
    fn performance_capture_compare_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        simulation_payload(
            engineering::compare(decode_simulation_document(&params.document)?)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "maintenance_inventory_review",
        description = "Check an exported asset inventory for reference, naming, duplicate and redirector findings"
    )]
    fn maintenance_inventory_review_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        simulation_payload(
            sdk_assets::engineering_quality::review(decode_simulation_document(&params.document)?)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "simulation_schedule_fixture",
        description = "Execute the offline serial task reference scheduler with bounded synthetic work, failure and cancellation injection"
    )]
    fn simulation_schedule_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let fixture: ScheduleFixture = decode_simulation_document(&params.document)?;
        let limits = simulation_profile(&fixture.profile).map_err(kernel_error)?;
        let known = |id: &str| fixture.tasks.iter().any(|task| task.id == id);
        if fixture.tasks.len() > limits.scheduled_tasks
            || fixture.work_budget > limits.background_work
            || fixture.failures.len() > fixture.tasks.len()
            || fixture.failures.iter().any(|id| !known(id))
            || fixture
                .cancel_before
                .as_deref()
                .is_some_and(|id| !known(id))
        {
            return Err(kernel_error(
                "invalid fixture controls or task/work profile limit",
            ));
        }
        let cancel = tokio_util::sync::CancellationToken::new();
        let report = simulation::execute_serial(
            &fixture.tasks,
            fixture.work_budget,
            &cancel,
            |task, token| {
                if fixture.cancel_before.as_deref() == Some(task.id.as_str()) {
                    token.cancel();
                }
                if fixture.failures.contains(&task.id) {
                    return Err(sdk_core::SdkError::Workflow(
                        "injected fixture failure".into(),
                    ));
                }
                Ok(task.max_work)
            },
        )
        .map_err(kernel_error)?;
        simulation_payload(report)
    }

    #[tool(
        name = "simulation_route_events",
        description = "Validate and route a bounded typed event batch by tick and subscriber"
    )]
    fn simulation_events_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let batch: EventBatch = decode_simulation_document(&params.document)?;
        if batch
            .events
            .iter()
            .any(|event| event.tick > batch.through_tick)
        {
            return Err(kernel_error("event exceeds batch watermark"));
        }
        let mut queue = events::EventQueue::new(
            batch.world,
            batch.since_tick,
            batch.max_count,
            batch.max_bytes,
            batch.subscriptions,
        )
        .map_err(kernel_error)?;
        for event in batch.events {
            queue.publish(event).map_err(kernel_error)?;
        }
        simulation_payload(
            queue
                .drain_through(batch.through_tick)
                .map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "simulation_workload_budget",
        description = "Resolve shared profile limits and report dimensions exceeding the offline simulation workload budget"
    )]
    fn simulation_workload_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: WorkloadRequest = decode_simulation_document(&params.document)?;
        let limits = simulation_profile(&request.profile).map_err(kernel_error)?;
        let violations = request
            .demand
            .map(|demand| limits.violations(demand))
            .unwrap_or_default();
        simulation_payload(
            json!({"limits": limits, "admitted": violations.is_empty(), "violations": violations}),
        )
    }

    #[tool(
        name = "simulation_navigation_validate",
        description = "Validate an offline captured native path against request identity, generation, result status and endpoint tolerance"
    )]
    fn simulation_navigation_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let fixture: NavigationFixture = decode_simulation_document(&params.document)?;
        simulation_payload(
            navigation::validate(fixture.request, fixture.capture).map_err(kernel_error)?,
        )
    }

    #[tool(
        name = "simulation_clock_advance",
        description = "Advance an exact offline fixed-step clock through a JSON array of elapsed nanosecond values"
    )]
    fn simulation_clock_tool(
        &self,
        Parameters(params): Parameters<SimulationClockParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let frames: Vec<u64> = decode_simulation_document(&params.frames)?;
        if frames.len() > 4096 {
            return Err(McpError::invalid_params(
                "at most 4096 clock frames are supported",
                None,
            ));
        }
        let result = (|| {
            let mut clock =
                replay::FixedClock::new(params.initial_tick, params.rate_hz, params.max_steps)?;
            frames
                .into_iter()
                .map(|ns| clock.advance_ns(ns))
                .collect::<SdkResult<Vec<_>>>()
        })()
        .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        simulation_payload(result)
    }

    #[tool(
        name = "simulation_replay_prepare",
        description = "Validate a replay against a base checkpoint and order its event inputs deterministically"
    )]
    fn simulation_replay_prepare_tool(
        &self,
        Parameters(params): Parameters<ReplayPrepareParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request = decode_simulation_document(&params.replay)?;
        let prepared = replay::prepare_replay(&params.base, request)
            .map_err(|error| McpError::invalid_params(error.to_string(), None))?;
        let transcript = serde_json::to_string(&prepared.transcript)
            .map_err(|error| McpError::internal_error(error.to_string(), None))?;
        simulation_payload(
            json!({"transcript_sha256": prepared.transcript_sha256, "transcript": transcript}),
        )
    }

    #[tool(
        name = "world_state_validate",
        description = "Validate and normalize a bounded world checkpoint JSON string"
    )]
    fn world_state_validate_tool(
        &self,
        Parameters(params): Parameters<WorldStateValidateParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        world_state::validate_snapshot(&params.snapshot)
            .map(|document| {
                Json(JsonPayload {
                    data: json!(document),
                })
            })
            .map_err(|error| McpError::invalid_params(error.to_string(), None))
    }

    #[tool(
        name = "world_state_delta",
        description = "Compare two world checkpoint JSON strings and produce a forward delta"
    )]
    fn world_state_delta_tool(
        &self,
        Parameters(params): Parameters<WorldStateDeltaParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        world_state::create_delta(&params.base, &params.target)
            .map(|document| {
                Json(JsonPayload {
                    data: json!(document),
                })
            })
            .map_err(|error| McpError::invalid_params(error.to_string(), None))
    }

    #[tool(
        name = "world_state_restore",
        description = "Reconstruct a world checkpoint from a base and delta after verifying both digests"
    )]
    fn world_state_restore_tool(
        &self,
        Parameters(params): Parameters<WorldStateRestoreParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        world_state::apply_delta(&params.base, &params.delta)
            .map(|document| {
                Json(JsonPayload {
                    data: json!(document),
                })
            })
            .map_err(|error| McpError::invalid_params(error.to_string(), None))
    }

    #[tool(
        name = "character_validate_motion",
        description = "Validate a versioned CharacterMotionClip JSON payload (skeleton, unit quaternions, blendshapes, foot sliding, missing-joint honesty)"
    )]
    fn character_validate_motion_tool(
        &self,
        Parameters(params): Parameters<CharacterMotionValidateParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let rep = validate_character_motion_clip(&params.clip);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "character_inspect_dna",
        description = "Read-only MetaHuman .dna signature & OpenRigLogic vs legacy DNA Calibration policy inspection"
    )]
    fn character_inspect_dna_tool(
        &self,
        Parameters(params): Parameters<CharacterDnaInspectParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let rep = inspect_dna_file(Path::new(&params.path))
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "character_profiles",
        description = "Generate hardware-aware ECO, BALANCED, HIGH, and CINEMATIC MetaHuman & character simulation budgets"
    )]
    fn character_profiles_tool(
        &self,
        Parameters(params): Parameters<CharacterProfilesParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let vram = params.vram_mb.unwrap_or_else(|| {
            inspect_system_hardware(None, None)
                .map(|h| h.primary_gpu.dedicated_vram_mb)
                .unwrap_or(4096)
        });
        let profiles = generate_character_profiles(vram);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(profiles)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "character_route_skills",
        description = "Dynamically select approved Character Studio specialist skills and quarantine notices for a character engineering task"
    )]
    fn character_route_skills_tool(
        &self,
        Parameters(params): Parameters<CharacterRouteParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let route = route_character_prompt(&params.prompt);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(route)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "character_check_dependencies",
        description = "Probe local Python dependencies (numpy/scipy/cv2/mediapipe/onnxruntime) and Unreal 5.8 character/RigLogic/PoseSearch plugins"
    )]
    fn character_check_dependencies_tool(
        &self,
        Parameters(params): Parameters<CharacterDepsParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next());
        let status = check_character_toolchain(eng.as_deref());
        Ok(Json(JsonPayload {
            data: serde_json::to_value(status)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "native_discover_engine",
        description = "Discover installed Unreal Engine Build.version, .Build.cs module counts by domain, and .uplugin descriptors (metadata only, no private source)"
    )]
    fn native_discover_engine_tool(
        &self,
        Parameters(params): Parameters<NativeDiscoverEngineParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next())
            .ok_or_else(|| McpError::invalid_params("no Unreal Engine installation found", None))?;
        let rep = discover_engine_modules_and_plugins(&eng)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "native_metahuman_stack",
        description = "Inspect installed MetaHuman, RigLogic, Groom, ML Deformer, Mutable, Chaos Cloth/Flesh, and PoseSearch plugins in UE 5.8"
    )]
    fn native_metahuman_stack_tool(
        &self,
        Parameters(params): Parameters<NativeMetaHumanStackParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let eng = params
            .engine_root
            .map(PathBuf::from)
            .or_else(|| discover_unreal_engines().into_iter().next())
            .ok_or_else(|| McpError::invalid_params("no Unreal Engine installation found", None))?;
        let uproj = params.uproject_path.as_deref().map(Path::new);
        let rep = discover_metahuman_native_stack(&eng, uproj);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "shader_validate_hlsl",
        description = "Compile and validate standalone HLSL vertex, pixel, or compute shader code in an isolated temp dir via Windows SDK dxc.exe"
    )]
    fn shader_validate_hlsl_tool(
        &self,
        Parameters(params): Parameters<ShaderValidateParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let dxc_info = discover_dxc_compiler();
        let res = validate_hlsl_shader(&params.request)
            .map_err(|e| McpError::invalid_params(e.to_string(), None))?;
        Ok(Json(JsonPayload {
            data: json!({
                "compiler": dxc_info,
                "validation": res,
            }),
        }))
    }

    #[tool(
        name = "native_diagnose_log",
        description = "Parse Unreal UBT compiler, linker, shader, Blueprint runtime, plugin, or crash assert diagnostics with remediation hints"
    )]
    fn native_diagnose_log_tool(
        &self,
        Parameters(params): Parameters<NativeDiagnoseLogParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let rep = analyze_unreal_log(&params.log_text);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(rep)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }

    #[tool(
        name = "native_route_skills",
        description = "Route any multi-domain Unreal engineering prompt strictly to installed skills in registry/skills-v2.json"
    )]
    fn native_route_skills_tool(
        &self,
        Parameters(params): Parameters<NativeRouteParams>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let route = self
            .registry
            .route_native_engineering_prompt(&params.prompt);
        Ok(Json(JsonPayload {
            data: serde_json::to_value(route)
                .map_err(|e| McpError::internal_error(e.to_string(), None))?,
        }))
    }
    #[tool(
        name = "geometry_mesh_inspect",
        description = "Inspect an indexed triangle mesh for degenerates, duplicate faces, boundary/non-manifold edges, winding consistency, components, Euler characteristic, area and signed volume"
    )]
    fn geometry_mesh_inspect_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let mesh: MeshInput = decode_simulation_document(&params.document)?;
        simulation_payload(inspect(&mesh).map_err(kernel_error)?)
    }

    #[tool(
        name = "geometry_mesh_optimize",
        description = "Deterministically weld vertices, cluster-simplify to a triangle ratio and reorder triangles for vertex-cache locality, returning the optimized mesh and diagnostics"
    )]
    fn geometry_mesh_optimize_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: MeshOptimizeRequest = decode_simulation_document(&params.document)?;
        simulation_payload(optimize_mesh(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "geometry_sdf_mesh",
        description = "Evaluate a bounded signed-distance-field CSG graph (sphere, box, cylinder, torus, union, intersect, subtract, translate) and extract a closed Surface Nets triangle mesh"
    )]
    fn geometry_sdf_mesh_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: SdfMeshRequest = decode_simulation_document(&params.document)?;
        simulation_payload(mesh_sdf(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "terrain_erosion_simulate",
        description = "Run deterministic hydraulic droplet erosion or thermal talus relaxation on a bounded heightfield and return the eroded heights with a SHA-256 fingerprint"
    )]
    fn terrain_erosion_simulate_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: TerrainErosionRequest = decode_simulation_document(&params.document)?;
        simulation_payload(simulate_erosion(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "terrain_hydrology_analyze",
        description = "Fill heightfield depressions with priority-flood and compute D8 flow accumulation, outlet counts, river cells and top accumulation cells"
    )]
    fn terrain_hydrology_analyze_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: HydrologyParams = decode_simulation_document(&params.document)?;
        simulation_payload(analyze_hydrology(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "geometry_architecture_generate",
        description = "Generate a deterministic watertight-per-shell parametric building massing or facade kit with storeys, bay windows, glazing/mullions, cornices and flat, gable or hip roofs"
    )]
    fn geometry_architecture_generate_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: BuildingSpec = decode_simulation_document(&params.document)?;
        simulation_payload(generate_building(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "geometry_uv_pack",
        description = "Shelf-pack rectangular UV islands with padding and optional 90-degree rotation into a minimal-area atlas with optional power-of-two dimensions"
    )]
    fn geometry_uv_pack_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: UvPackRequest = decode_simulation_document(&params.document)?;
        simulation_payload(pack_uv(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_structure_analyze",
        description = "Analyze a node/member structure for connectivity, unsupported (falling) clusters, load-path tracing to supports, member load estimates with material capacities, redundancy, bridges and articulation points for collapse planning"
    )]
    fn physics_structure_analyze_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: StructureRequest = decode_simulation_document(&params.document)?;
        simulation_payload(analyze_structure(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_fracture_propagate",
        description = "Propagate impact strain through a fragment/bond graph, break overloaded bonds and run a progressive collapse cascade to predict dislodged debris counts, mass and size distribution before authoring a Geometry Collection"
    )]
    fn physics_fracture_propagate_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: FractureRequest = decode_simulation_document(&params.document)?;
        simulation_payload(propagate_fracture(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_material_validate",
        description = "Validate author-supplied material profiles against an engineering reference table (wood, glass, concrete, steel, ice, rubber, soil, mud, sand, snow, stone, brick), reporting range/consistency errors and derived fracture behaviour classes"
    )]
    fn physics_material_validate_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: MaterialValidateRequest = decode_simulation_document(&params.document)?;
        simulation_payload(validate_materials(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_budget_estimate",
        description = "Estimate per-frame physics cost (broadphase, narrowphase, solve, cloth, flesh, destruction, fluid) and memory for a workload across low/medium/high/cinematic/offline hardware tiers with reduction recommendations"
    )]
    fn physics_budget_estimate_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: PhysicsWorkload = decode_simulation_document(&params.document)?;
        simulation_payload(estimate_physics_budget(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_stability_check",
        description = "Check spring/rope/joint/contact constraints for explicit-integration stability (dt*omega < 2), XPBD compliance sizing, damping ratio and mass-ratio convergence risk, recommending substep counts"
    )]
    fn physics_stability_check_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: StabilityRequest = decode_simulation_document(&params.document)?;
        simulation_payload(check_stability(&request).map_err(kernel_error)?)
    }

    #[tool(
        name = "physics_consistency_verify",
        description = "Pre-flight physical consistency verification of a body document: mass/density plausibility, friction and restitution ranges, duplicate names, kinematic mass rules and total mass budgets"
    )]
    fn physics_consistency_verify_tool(
        &self,
        Parameters(params): Parameters<KernelDocument>,
    ) -> Result<Json<JsonPayload>, McpError> {
        let request: ConsistencyRequest = decode_simulation_document(&params.document)?;
        simulation_payload(verify_consistency(&request).map_err(kernel_error)?)
    }
}

pub async fn run_stdio_server(sdk_root: PathBuf) -> SdkResult<()> {
    let server = SdkMcpServer::new(sdk_root)?;
    let running = serve_server(server, stdio())
        .await
        .map_err(|e| sdk_core::SdkError::Bridge(format!("MCP server failed to start: {e}")))?;
    running
        .waiting()
        .await
        .map_err(|e| sdk_core::SdkError::Bridge(format!("MCP server exited with error: {e}")))?;
    Ok(())
}
