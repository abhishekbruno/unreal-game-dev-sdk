pub mod diagnostics;
pub mod native_source;
pub mod navigation;
pub mod runtime_exchange;
pub use diagnostics::*;
pub use native_source::*;

use reqwest::header::{ACCEPT, CONTENT_TYPE};
use reqwest::redirect::Policy;
use sdk_core::{ProjectIdentity, SdkError, SdkResult};
use sdk_security::{WindowsProcessInfo, validate_loopback_endpoint, verify_process_identity};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BridgeStatus {
    pub antigravity_cli_path: Option<String>,
    pub antigravity_version: Option<String>,
    pub bridge_plugin_dir: Option<String>,
    pub bridge_enabled: bool,
    pub endpoint: Option<String>,
    pub endpoint_reachable: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UprojectManifest {
    #[serde(rename = "FileVersion", default)]
    pub file_version: u32,
    #[serde(rename = "EngineAssociation", default)]
    pub engine_association: String,
    #[serde(rename = "Category", default)]
    pub category: String,
    #[serde(rename = "Plugins", default)]
    pub plugins: Vec<UprojectPlugin>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UprojectPlugin {
    #[serde(rename = "Name")]
    pub name: String,
    #[serde(rename = "Enabled", default)]
    pub enabled: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EngineBuildVersion {
    #[serde(rename = "MajorVersion")]
    pub major: u32,
    #[serde(rename = "MinorVersion")]
    pub minor: u32,
    #[serde(rename = "PatchVersion")]
    pub patch: u32,
    #[serde(rename = "BranchName", default)]
    pub branch_name: String,
}

pub fn inspect_uproject(uproject_path: &Path, engine_root: &Path) -> SdkResult<ProjectIdentity> {
    if !uproject_path.is_file() {
        return Err(SdkError::IdentityMismatch(format!(
            ".uproject does not exist: {}",
            uproject_path.display()
        )));
    }
    let raw = std::fs::read_to_string(uproject_path)?;
    let manifest: UprojectManifest = serde_json::from_str(&raw)?;
    let build_path = engine_root
        .join("Engine")
        .join("Build")
        .join("Build.version");
    if !build_path.is_file() {
        return Err(SdkError::IdentityMismatch(format!(
            "engine Build.version not found: {}",
            build_path.display()
        )));
    }
    let build_raw = std::fs::read_to_string(&build_path)?;
    let build_clean = build_raw.trim_start_matches('\u{feff}');
    let bv: EngineBuildVersion = serde_json::from_str(build_clean)?;
    let project_name = uproject_path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("UnknownProject")
        .to_string();

    Ok(ProjectIdentity {
        project_name,
        uproject_path: std::fs::canonicalize(uproject_path)?,
        engine_root: std::fs::canonicalize(engine_root)?,
        engine_version: format!("{}.{}.{}", bv.major, bv.minor, bv.patch),
        plugins: manifest
            .plugins
            .into_iter()
            .filter(|p| p.enabled)
            .map(|p| p.name)
            .collect(),
    })
}

pub fn probe_bridge_status(agy_path: Option<&Path>, endpoint: Option<&str>) -> BridgeStatus {
    let default_agy = dirs_home().map(|h| h.join(".gemini").join("bin").join("agy.exe"));
    let agy = agy_path
        .map(Path::to_path_buf)
        .or(default_agy)
        .filter(|p| p.is_file());

    let mut antigravity_version = None;
    let mut bridge_enabled = false;

    if let Some(ref exe) = agy {
        if let Ok(out) = Command::new(exe).arg("--version").output()
            && out.status.success()
        {
            antigravity_version = Some(String::from_utf8_lossy(&out.stdout).trim().to_string());
        }
        if let Ok(out) = Command::new(exe)
            .args(["plugin", "list", "--json"])
            .output()
            && out.status.success()
            && let Ok(plugins) = serde_json::from_slice::<Vec<Value>>(&out.stdout)
        {
            bridge_enabled = plugins.iter().any(|p| {
                p.get("name").and_then(|n| n.as_str()) == Some("unreal-antigravity-bridge")
                    && p.get("enabled").and_then(|e| e.as_bool()) == Some(true)
            });
        }
    }

    let bridge_dir = dirs_home()
        .map(|h| {
            h.join(".gemini")
                .join("config")
                .join("plugins")
                .join("unreal-antigravity-bridge")
        })
        .filter(|p| p.is_dir());

    let mut endpoint_reachable = false;
    if let Some(ep) = endpoint
        && let Ok(url) = validate_loopback_endpoint(ep)
        && let (Some(host), Some(port)) = (url.host_str(), url.port_or_known_default())
    {
        let addr = format!("{host}:{port}");
        endpoint_reachable = std::net::TcpStream::connect_timeout(
            &addr
                .parse()
                .unwrap_or_else(|_| "127.0.0.1:8000".parse().unwrap()),
            Duration::from_millis(500),
        )
        .is_ok();
    }

    BridgeStatus {
        antigravity_cli_path: agy.map(|p| p.display().to_string()),
        antigravity_version,
        bridge_plugin_dir: bridge_dir.map(|p| p.display().to_string()),
        bridge_enabled,
        endpoint: endpoint.map(str::to_string),
        endpoint_reachable,
    }
}

fn dirs_home() -> Option<PathBuf> {
    std::env::var_os("USERPROFILE")
        .or_else(|| std::env::var_os("HOME"))
        .map(PathBuf::from)
}

/// Inspects the Windows loopback listener on `port` using read-only PowerShell CIM queries.
pub fn inspect_windows_listener(port: u16) -> SdkResult<WindowsProcessInfo> {
    let script = format!(
        "$c = Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; \
         if (-not $c) {{ exit 2 }}; \
         $p = Get-CimInstance Win32_Process -Filter \"ProcessId=$($c.OwningProcess)\"; \
         [PSCustomObject]@{{ pid=$p.ProcessId; executable_path=$p.ExecutablePath; command_line=$p.CommandLine }} | ConvertTo-Json -Compress"
    );
    let out = Command::new("powershell")
        .args(["-NoProfile", "-NonInteractive", "-Command", &script])
        .output()?;
    if !out.status.success() {
        return Err(SdkError::Bridge(format!(
            "no active loopback listener found on port {port}"
        )));
    }
    let val: Value = serde_json::from_slice(&out.stdout)?;
    Ok(WindowsProcessInfo {
        pid: val["pid"].as_u64().unwrap_or(0) as u32,
        executable_path: val["executable_path"].as_str().unwrap_or("").to_string(),
        command_line: val["command_line"].as_str().unwrap_or("").to_string(),
    })
}

/// Loopback-only JSON-RPC 2.0 Streamable HTTP / SSE client for Unreal Engine MCP.
pub struct LoopbackUnrealClient {
    endpoint: String,
    http: reqwest::Client,
    session_id: tokio::sync::Mutex<Option<String>>,
    seq: AtomicU64,
}

impl LoopbackUnrealClient {
    pub fn new(endpoint: &str, timeout: Duration) -> SdkResult<Self> {
        validate_loopback_endpoint(endpoint)?;
        let http = reqwest::Client::builder()
            .redirect(Policy::none())
            .no_proxy()
            .timeout(timeout)
            .build()
            .map_err(|e| SdkError::Bridge(format!("failed to build HTTP client: {e}")))?;
        Ok(Self {
            endpoint: endpoint.to_string(),
            http,
            session_id: tokio::sync::Mutex::new(None),
            seq: AtomicU64::new(1),
        })
    }

    pub fn verify_listener_for_project(
        &self,
        expected_uproject: &Path,
        expected_engine: &Path,
    ) -> SdkResult<WindowsProcessInfo> {
        let url = validate_loopback_endpoint(&self.endpoint)?;
        let port = url.port_or_known_default().unwrap_or(8000);
        let proc_info = inspect_windows_listener(port)?;
        verify_process_identity(&proc_info, expected_uproject, expected_engine)?;
        Ok(proc_info)
    }

    pub async fn initialize(&self) -> SdkResult<Value> {
        let result = self
            .request(
                "initialize",
                Some(json!({
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": { "name": "unreal-game-dev-sdk-v2", "version": "2.0.0-alpha.1" }
                })),
            )
            .await?;
        self.notify("notifications/initialized", None).await?;
        Ok(result)
    }

    pub async fn list_toolsets(&self) -> SdkResult<Value> {
        self.call_mcp_tool("list_toolsets", json!({})).await
    }

    pub async fn describe_toolset(&self, toolset_name: &str) -> SdkResult<Value> {
        self.call_mcp_tool("describe_toolset", json!({ "toolset_name": toolset_name }))
            .await
    }

    pub async fn call_unreal_tool(
        &self,
        toolset_name: &str,
        tool_name: &str,
        arguments: Value,
    ) -> SdkResult<Value> {
        self.call_mcp_tool(
            "call_tool",
            json!({
                "toolset_name": toolset_name,
                "tool_name": tool_name,
                "arguments": arguments
            }),
        )
        .await
    }

    pub async fn call_mcp_tool(&self, name: &str, arguments: Value) -> SdkResult<Value> {
        self.request(
            "tools/call",
            Some(json!({ "name": name, "arguments": arguments })),
        )
        .await
    }

    async fn notify(&self, method: &str, params: Option<Value>) -> SdkResult<()> {
        let mut payload = json!({ "jsonrpc": "2.0", "method": method });
        if let Some(p) = params {
            payload["params"] = p;
        }
        let mut req = self
            .http
            .post(&self.endpoint)
            .header(CONTENT_TYPE, "application/json")
            .header(ACCEPT, "application/json, text/event-stream")
            .json(&payload);
        if let Some(sid) = self.session_id.lock().await.as_deref() {
            req = req.header("Mcp-Session-Id", sid);
        }
        req.send()
            .await
            .map_err(|e| SdkError::Bridge(format!("MCP notification '{method}' failed: {e}")))?;
        Ok(())
    }

    pub async fn request(&self, method: &str, params: Option<Value>) -> SdkResult<Value> {
        let id = self.seq.fetch_add(1, Ordering::Relaxed);
        let mut payload = json!({ "jsonrpc": "2.0", "id": id, "method": method });
        if let Some(p) = params {
            payload["params"] = p;
        }
        let mut req = self
            .http
            .post(&self.endpoint)
            .header(CONTENT_TYPE, "application/json")
            .header(ACCEPT, "application/json, text/event-stream")
            .json(&payload);
        if let Some(sid) = self.session_id.lock().await.as_deref() {
            req = req.header("Mcp-Session-Id", sid);
        }
        let resp = req
            .send()
            .await
            .map_err(|e| SdkError::Bridge(format!("MCP request '{method}' failed: {e}")))?;
        if let Some(sid_hdr) = resp.headers().get("Mcp-Session-Id")
            && let Ok(sid_str) = sid_hdr.to_str()
        {
            *self.session_id.lock().await = Some(sid_str.to_string());
        }
        let content_type = resp
            .headers()
            .get(CONTENT_TYPE)
            .and_then(|v| v.to_str().ok())
            .unwrap_or("")
            .to_string();
        let body = resp
            .text()
            .await
            .map_err(|e| SdkError::Bridge(format!("failed reading MCP response body: {e}")))?;

        let msg = if content_type.contains("text/event-stream") {
            parse_sse_jsonrpc(&body, id)?
        } else {
            serde_json::from_str::<Value>(&body)?
        };
        if let Some(err) = msg.get("error") {
            return Err(SdkError::Bridge(format!("JSON-RPC error: {err}")));
        }
        msg.get("result")
            .cloned()
            .ok_or_else(|| SdkError::Bridge("JSON-RPC response missing 'result'".into()))
    }
}

pub fn parse_sse_jsonrpc(body: &str, request_id: u64) -> SdkResult<Value> {
    let mut data_lines = Vec::new();
    for line in body.lines() {
        let trimmed = line.trim_end_matches('\r');
        if let Some(rest) = trimmed.strip_prefix("data:") {
            data_lines.push(rest.trim_start());
        } else if trimmed.is_empty() && !data_lines.is_empty() {
            let chunk = data_lines.join("\n");
            data_lines.clear();
            if let Ok(msg) = serde_json::from_str::<Value>(&chunk)
                && msg.get("id").and_then(|v| v.as_u64()) == Some(request_id)
            {
                return Ok(msg);
            }
        }
    }
    if !data_lines.is_empty() {
        let chunk = data_lines.join("\n");
        if let Ok(msg) = serde_json::from_str::<Value>(&chunk)
            && msg.get("id").and_then(|v| v.as_u64()) == Some(request_id)
        {
            return Ok(msg);
        }
    }
    Err(SdkError::Bridge(
        "SSE stream ended without matching JSON-RPC response".into(),
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_sse_response_for_matching_id() {
        let sse =
            "event: message\ndata: {\"jsonrpc\":\"2.0\",\"id\":1,\"result\":{\"ok\":true}}\n\n";
        let val = parse_sse_jsonrpc(sse, 1).unwrap();
        assert_eq!(val["result"]["ok"], true);
    }

    #[test]
    fn rejects_non_loopback_client() {
        assert!(
            LoopbackUnrealClient::new("http://192.168.1.10:8000/mcp", Duration::from_secs(5))
                .is_err()
        );
    }
}
