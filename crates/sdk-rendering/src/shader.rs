use sdk_core::{SdkError, SdkResult};
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct DxcCompilerInfo {
    pub installed: bool,
    pub dxc_path: Option<String>,
    pub version_output: Option<String>,
    pub discovery_source: String,
    pub ue_shader_conductor_dxcompiler_present: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct ShaderValidationRequest {
    pub hlsl_source: Option<String>,
    pub source_path: Option<String>,
    pub entry_point: String,
    pub profile: String,
    #[serde(default)]
    pub include_dirs: Vec<String>,
    #[serde(default)]
    pub emit_spirv: bool,
    #[serde(default = "default_shader_timeout_ms")]
    pub timeout_ms: u64,
}

fn default_shader_timeout_ms() -> u64 {
    10_000
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct ShaderDiagnostic {
    pub severity: String,
    pub line: Option<u32>,
    pub column: Option<u32>,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct ShaderValidationResult {
    pub valid: bool,
    pub compiler_path: Option<String>,
    pub entry_point: String,
    pub profile: String,
    pub target_format: String,
    pub output_bytes: u64,
    pub output_sha256: Option<String>,
    pub diagnostics: Vec<ShaderDiagnostic>,
    pub raw_compiler_stderr: String,
}

pub fn discover_dxc_compiler() -> DxcCompilerInfo {
    let mut candidates: Vec<(PathBuf, &'static str)> = Vec::new();
    if let Ok(p) = std::env::var("DXC_PATH")
        && !p.trim().is_empty()
    {
        candidates.push((PathBuf::from(p.trim()), "env_var"));
    }

    if let Ok(out) = Command::new("where.exe").arg("dxc.exe").output()
        && out.status.success()
    {
        for line in String::from_utf8_lossy(&out.stdout).lines() {
            let trimmed = line.trim();
            if !trimmed.is_empty() {
                candidates.push((PathBuf::from(trimmed), "path_lookup"));
            }
        }
    }

    let kits_bin = Path::new(r"C:\Program Files (x86)\Windows Kits\10\bin");
    if kits_bin.is_dir()
        && let Ok(entries) = std::fs::read_dir(kits_bin)
    {
        let mut versions: Vec<PathBuf> = entries
            .flatten()
            .map(|e| e.path())
            .filter(|p| p.is_dir())
            .collect();
        versions.sort();
        versions.reverse();
        for ver_dir in versions {
            let cand = ver_dir.join("x64").join("dxc.exe");
            if cand.is_file() {
                candidates.push((cand, "windows_sdk_10"));
            }
        }
    }

    let ue_sc_present =
        Path::new(r"D:\UE_5.8\Engine\Binaries\ThirdParty\ShaderConductor\Win64\dxcompiler.dll")
            .is_file();

    for (cand, src) in candidates {
        if cand.is_file()
            && let Ok(out) = Command::new(&cand).arg("--version").output()
        {
            let ver = format!(
                "{}{}",
                String::from_utf8_lossy(&out.stdout),
                String::from_utf8_lossy(&out.stderr)
            )
            .trim()
            .to_string();
            return DxcCompilerInfo {
                installed: true,
                dxc_path: Some(cand.display().to_string()),
                version_output: if ver.is_empty() { None } else { Some(ver) },
                discovery_source: src.into(),
                ue_shader_conductor_dxcompiler_present: ue_sc_present,
            };
        }
    }

    DxcCompilerInfo {
        installed: false,
        dxc_path: None,
        version_output: None,
        discovery_source: "not_found".into(),
        ue_shader_conductor_dxcompiler_present: ue_sc_present,
    }
}

fn parse_dxc_diagnostics(stderr: &str) -> Vec<ShaderDiagnostic> {
    let mut diags = Vec::new();
    for line in stderr.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let severity = if trimmed.contains("fatal error:") || trimmed.contains("error:") {
            "error"
        } else if trimmed.contains("warning:") {
            "warning"
        } else {
            "note"
        };

        let mut parsed_line = None;
        let mut parsed_col = None;
        // Look for `<path>:<line>:<col>: error:`
        let parts: Vec<&str> = trimmed.split(':').collect();
        for i in 0..parts.len().saturating_sub(2) {
            if let (Ok(ln), Ok(col)) = (
                parts[i].trim().parse::<u32>(),
                parts[i + 1].trim().parse::<u32>(),
            ) {
                parsed_line = Some(ln);
                parsed_col = Some(col);
                break;
            }
        }
        diags.push(ShaderDiagnostic {
            severity: severity.into(),
            line: parsed_line,
            column: parsed_col,
            message: trimmed.to_string(),
        });
    }
    diags
}

pub fn validate_hlsl_shader(req: &ShaderValidationRequest) -> SdkResult<ShaderValidationResult> {
    if req.entry_point.trim().is_empty() {
        return Err(SdkError::Workflow("entry_point must not be empty".into()));
    }
    if req.profile.trim().is_empty() {
        return Err(SdkError::Workflow("profile must not be empty".into()));
    }

    let info = discover_dxc_compiler();
    let Some(dxc_exe) = info.dxc_path.clone() else {
        return Err(SdkError::Workflow(
            "dxc.exe not found in DXC_PATH, PATH, or Windows Kits 10".into(),
        ));
    };

    let tmp_dir = tempfile::tempdir()?;
    let input_path = match (&req.source_path, &req.hlsl_source) {
        (Some(p), _) => {
            let sp = PathBuf::from(p);
            if !sp.is_file() {
                return Err(SdkError::Workflow(format!(
                    "shader source file not found: {p}"
                )));
            }
            sp
        }
        (None, Some(code)) => {
            let fp = tmp_dir.path().join("shader_input.hlsl");
            std::fs::write(&fp, code.as_bytes())?;
            fp
        }
        (None, None) => {
            return Err(SdkError::Workflow(
                "either hlsl_source or source_path must be supplied".into(),
            ));
        }
    };

    let out_ext = if req.emit_spirv { "spv" } else { "dxil" };
    let out_file = tmp_dir.path().join(format!("compiled.{out_ext}"));

    let mut cmd = Command::new(&dxc_exe);
    cmd.arg("-T")
        .arg(req.profile.trim())
        .arg("-E")
        .arg(req.entry_point.trim())
        .arg("-Fo")
        .arg(&out_file);
    if req.emit_spirv {
        cmd.arg("-spirv");
    }
    for inc in &req.include_dirs {
        cmd.arg("-I").arg(inc);
    }
    cmd.arg(&input_path)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    let mut child = cmd.spawn()?;
    let timeout = Duration::from_millis(req.timeout_ms.max(500));
    let start = Instant::now();
    loop {
        if child.try_wait()?.is_some() {
            break;
        }
        if start.elapsed() > timeout {
            let _ = child.kill();
            let _ = child.wait();
            return Err(SdkError::Timeout(req.timeout_ms));
        }
        std::thread::sleep(Duration::from_millis(15));
    }

    let output = child.wait_with_output()?;
    let stderr_text = String::from_utf8_lossy(&output.stderr).into_owned();
    let diagnostics = parse_dxc_diagnostics(&stderr_text);

    let (output_bytes, output_sha256) = if output.status.success() && out_file.is_file() {
        let bytes = std::fs::read(&out_file)?;
        (bytes.len() as u64, Some(sha256_hex(&bytes)))
    } else {
        (0, None)
    };

    Ok(ShaderValidationResult {
        valid: output.status.success() && output_bytes > 0,
        compiler_path: Some(dxc_exe),
        entry_point: req.entry_point.clone(),
        profile: req.profile.clone(),
        target_format: if req.emit_spirv { "SPIR-V" } else { "DXIL" }.into(),
        output_bytes,
        output_sha256,
        diagnostics,
        raw_compiler_stderr: stderr_text,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn req(code: &str, entry: &str, profile: &str) -> ShaderValidationRequest {
        ShaderValidationRequest {
            hlsl_source: Some(code.into()),
            source_path: None,
            entry_point: entry.into(),
            profile: profile.into(),
            include_dirs: vec![],
            emit_spirv: false,
            timeout_ms: 10_000,
        }
    }

    #[test]
    fn dxc_validates_all_seven_mandatory_shader_cases() {
        let info = discover_dxc_compiler();
        if !info.installed {
            return;
        }

        // 1. Valid vertex shader
        let vs = validate_hlsl_shader(&req(
            "struct VSOut { float4 pos : SV_Position; }; VSOut VSMain(float3 p : POSITION) { VSOut o; o.pos = float4(p, 1.0); return o; }",
            "VSMain",
            "vs_6_0",
        ))
        .unwrap();
        assert!(vs.valid, "VS stderr: {}", vs.raw_compiler_stderr);
        assert!(vs.output_bytes > 0);

        // 2. Valid pixel shader
        let ps = validate_hlsl_shader(&req(
            "float4 PSMain(float4 pos : SV_Position) : SV_Target { return float4(0.2, 0.4, 0.8, 1.0); }",
            "PSMain",
            "ps_6_0",
        ))
        .unwrap();
        assert!(ps.valid, "PS stderr: {}", ps.raw_compiler_stderr);

        // 3. Valid compute shader
        let cs = validate_hlsl_shader(&req(
            "RWStructuredBuffer<float> OutBuf : register(u0); [numthreads(64,1,1)] void CSMain(uint3 id : SV_DispatchThreadID) { OutBuf[id.x] = (float)id.x; }",
            "CSMain",
            "cs_6_0",
        ))
        .unwrap();
        assert!(cs.valid, "CS stderr: {}", cs.raw_compiler_stderr);

        // 4. Intentionally invalid HLSL
        let bad_syntax = validate_hlsl_shader(&req(
            "float4 Broken(float4 p : SV_Position) : SV_Target { return unknown_symbol_xyz; }",
            "Broken",
            "ps_6_0",
        ))
        .unwrap();
        assert!(!bad_syntax.valid);
        assert!(!bad_syntax.diagnostics.is_empty());

        // 5. Unsupported shader profile
        let bad_prof = validate_hlsl_shader(&req("void CSMain() {}", "CSMain", "cs_9_9")).unwrap();
        assert!(!bad_prof.valid);

        // 6. Invalid entry point
        let bad_entry = validate_hlsl_shader(&req(
            "float4 PSMain() : SV_Target { return 1.0.xxxx; }",
            "NonExistentEntry",
            "ps_6_0",
        ))
        .unwrap();
        assert!(!bad_entry.valid);

        // 7. Missing include dependency
        let missing_inc = validate_hlsl_shader(&req(
            "#include \"nonexistent_sdk_test_header.hlsli\"\nfloat4 PSMain() : SV_Target { return 1.0.xxxx; }",
            "PSMain",
            "ps_6_0",
        ))
        .unwrap();
        assert!(!missing_inc.valid);
    }
}
