use sdk_core::{CapabilityStatus, ExecutionRequest, SdkError, SdkResult};
use sha2::{Digest, Sha256};
use std::net::IpAddr;
use std::path::Path;
use url::{Host, Url};

#[derive(Debug, Clone)]
pub struct WindowsProcessInfo {
    pub pid: u32,
    pub executable_path: String,
    pub command_line: String,
}

/// Validates that an MCP endpoint is strictly plain loopback HTTP without credentials, query, or fragment.
pub fn validate_loopback_endpoint(raw: &str) -> SdkResult<Url> {
    let parsed = Url::parse(raw)
        .map_err(|e| SdkError::SecurityViolation(format!("invalid MCP URL '{raw}': {e}")))?;
    if parsed.scheme() != "http"
        || !parsed.username().is_empty()
        || parsed.password().is_some()
        || parsed.query().is_some()
        || parsed.fragment().is_some()
    {
        return Err(SdkError::SecurityViolation(
            "only plain loopback HTTP MCP URLs without credentials/query/fragment are allowed"
                .into(),
        ));
    }
    if parsed.path().is_empty() || parsed.path() == "/" {
        return Err(SdkError::SecurityViolation(
            "MCP endpoint must include an explicit path (e.g. /mcp)".into(),
        ));
    }
    let is_loopback = match parsed.host() {
        Some(Host::Domain(domain)) => domain.eq_ignore_ascii_case("localhost"),
        Some(Host::Ipv4(ip)) => IpAddr::V4(ip).is_loopback(),
        Some(Host::Ipv6(ip)) => IpAddr::V6(ip).is_loopback(),
        None => false,
    };
    if !is_loopback {
        return Err(SdkError::SecurityViolation(format!(
            "non-loopback MCP endpoint rejected: {raw}"
        )));
    }
    Ok(parsed)
}

/// Normalizes a Windows path string for case-insensitive comparison without requiring disk existence.
pub fn normalize_windows_path(p: &str) -> String {
    p.replace('/', "\\")
        .trim_end_matches('\\')
        .to_ascii_lowercase()
}

/// Verifies that the running Unreal process matches the expected engine binary and single `.uproject`.
pub fn verify_process_identity(
    process: &WindowsProcessInfo,
    expected_uproject: &Path,
    expected_engine_root: &Path,
) -> SdkResult<()> {
    let expected_exe = expected_engine_root
        .join("Engine")
        .join("Binaries")
        .join("Win64")
        .join("UnrealEditor.exe");
    if normalize_windows_path(&process.executable_path)
        != normalize_windows_path(&expected_exe.to_string_lossy())
    {
        return Err(SdkError::IdentityMismatch(format!(
            "listener executable '{}' does not match expected '{}'",
            process.executable_path,
            expected_exe.display()
        )));
    }

    let uprojects = extract_uproject_args(&process.command_line);
    if uprojects.len() != 1 {
        return Err(SdkError::IdentityMismatch(format!(
            "expected exactly 1 .uproject argument in command line, found {}",
            uprojects.len()
        )));
    }

    let observed = normalize_windows_path(&uprojects[0]);
    let expected = normalize_windows_path(&expected_uproject.to_string_lossy());
    if observed != expected {
        return Err(SdkError::IdentityMismatch(format!(
            "active .uproject '{}' does not match intended '{}'",
            uprojects[0],
            expected_uproject.display()
        )));
    }

    Ok(())
}

fn extract_uproject_args(cmdline: &str) -> Vec<String> {
    let mut results = Vec::new();
    let mut chars = cmdline.chars().peekable();
    while let Some(c) = chars.next() {
        if c == '"' {
            let mut token = String::new();
            for nc in chars.by_ref() {
                if nc == '"' {
                    break;
                }
                token.push(nc);
            }
            if token.to_ascii_lowercase().ends_with(".uproject") {
                results.push(token);
            }
        } else if !c.is_whitespace() {
            let mut token = String::new();
            token.push(c);
            while let Some(&nc) = chars.peek() {
                if nc.is_whitespace() {
                    break;
                }
                token.push(nc);
                chars.next();
            }
            if token.to_ascii_lowercase().ends_with(".uproject") {
                results.push(token);
            }
        }
    }
    results
}

/// Enforces operator approval, dirty-world constraints, and capability readiness before dispatch.
pub fn enforce_execution_policy(
    req: &ExecutionRequest,
    status: CapabilityStatus,
    dirty_world: bool,
) -> SdkResult<()> {
    if matches!(status, CapabilityStatus::Blocked) {
        return Err(SdkError::CapabilityBlocked(req.capability_id.clone()));
    }
    if !req.read_only {
        if !req.operator_approved {
            return Err(SdkError::ApprovalRequired(req.capability_id.clone()));
        }
        if dirty_world {
            return Err(SdkError::DirtyWorldBlocked(req.capability_id.clone()));
        }
    }
    Ok(())
}

pub fn sha256_hex(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let digest = hasher.finalize();
    let mut out = String::with_capacity(64);
    for b in digest {
        out.push_str(&format!("{b:02x}"));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_non_loopback_and_malformed_urls() {
        assert!(validate_loopback_endpoint("http://127.0.0.1:8000/mcp").is_ok());
        assert!(validate_loopback_endpoint("http://localhost:51182/mcp").is_ok());
        assert!(validate_loopback_endpoint("http://[::1]:8000/mcp").is_ok());
        assert!(validate_loopback_endpoint("http://0.0.0.0:8000/mcp").is_err());
        assert!(validate_loopback_endpoint("http://192.168.1.50:8000/mcp").is_err());
        assert!(validate_loopback_endpoint("https://127.0.0.1:8000/mcp").is_err());
        assert!(validate_loopback_endpoint("http://user@127.0.0.1:8000/mcp").is_err());
        assert!(validate_loopback_endpoint("http://127.0.0.1:8000/mcp?foo=bar").is_err());
    }

    #[test]
    fn verifies_windows_process_identity() {
        let proc_info = WindowsProcessInfo {
            pid: 4242,
            executable_path: r"D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe".into(),
            command_line: r#""D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "D:\work\folder\unreal-game-dev-sdk\.local\SdkCertification\SdkCertification.uproject" -log"#.into(),
        };
        assert!(verify_process_identity(
            &proc_info,
            Path::new(r"D:\work\folder\unreal-game-dev-sdk\.local\SdkCertification\SdkCertification.uproject"),
            Path::new(r"D:\UE_5.8"),
        ).is_ok());

        assert!(
            verify_process_identity(
                &proc_info,
                Path::new(r"D:\Other\Other.uproject"),
                Path::new(r"D:\UE_5.8"),
            )
            .is_err()
        );
    }

    #[test]
    fn enforces_approval_and_dirty_world() {
        let req = ExecutionRequest {
            request_id: Default::default(),
            capability_id: "material-instances".into(),
            studio: sdk_core::StudioId::VisualStudio,
            arguments: serde_json::json!({}),
            operator_approved: false,
            read_only: false,
            timeout_ms: 5000,
            project_path: None,
        };
        assert!(matches!(
            enforce_execution_policy(&req, CapabilityStatus::PartiallyVerified, false),
            Err(SdkError::ApprovalRequired(_))
        ));
        let mut approved = req.clone();
        approved.operator_approved = true;
        assert!(matches!(
            enforce_execution_policy(&approved, CapabilityStatus::PartiallyVerified, true),
            Err(SdkError::DirtyWorldBlocked(_))
        ));
        assert!(
            enforce_execution_policy(&approved, CapabilityStatus::PartiallyVerified, false).is_ok()
        );
    }
}
