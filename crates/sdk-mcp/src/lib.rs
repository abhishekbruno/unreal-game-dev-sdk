use rmcp::{
    ErrorData as McpError,
    handler::server::wrapper::{Json, Parameters},
    schemars, serve_server, tool, tool_router,
    transport::io::stdio,
};
use sdk_assets::verify_disk_package;
use sdk_capabilities::CapabilityRegistry;
use sdk_core::{CapabilityPriority, CapabilityStatus, SdkResult, StudioId};
use sdk_orchestrator::ExecutionGateway;
use sdk_telemetry::TelemetryLogger;
use sdk_unreal_adapter::{LoopbackUnrealClient, inspect_uproject, probe_bridge_status};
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

#[derive(Debug, Serialize, schemars::JsonSchema)]
pub struct JsonPayload {
    pub data: Value,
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
