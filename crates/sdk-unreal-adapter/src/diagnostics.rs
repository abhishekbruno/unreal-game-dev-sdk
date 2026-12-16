use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use std::process::Command;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DiagnosticFinding {
    pub category: String,
    pub severity: String,
    pub line_number: usize,
    pub message: String,
    pub remediation_hint: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UnrealLogDiagnosticReport {
    pub total_lines_scanned: usize,
    pub error_count: usize,
    pub warning_count: usize,
    pub findings: Vec<DiagnosticFinding>,
    pub clean_exit_detected: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NativeToolchainProbe {
    pub git_available: bool,
    pub git_primary_vcs: bool,
    pub lore_available: bool,
    pub lore_auto_migrate: bool,
    pub cdb_available: bool,
    pub windbg_available: bool,
    pub raddbg_available: bool,
    pub raddbg_cli_notes: String,
    pub detected_binaries: Vec<String>,
}

pub fn analyze_unreal_log(log_text: &str) -> UnrealLogDiagnosticReport {
    let mut findings = Vec::new();
    let mut error_count = 0usize;
    let mut warning_count = 0usize;
    let mut lines = 0usize;
    let mut clean_exit = false;

    for (idx, line) in log_text.lines().enumerate() {
        lines += 1;
        let ln = idx + 1;
        let lower = line.to_ascii_lowercase();

        if line.contains("Success - 0 error(s)") {
            clean_exit = true;
        }

        let finding = if line.contains(": error C") || line.contains(": fatal error C") {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "cpp_compile_error".into(),
                severity: "ERROR".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Check included UE headers, Build.cs PublicDependencyModuleNames, and UHT generated includes.".into(),
            })
        } else if line.contains("error LNK") {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "linker_error".into(),
                severity: "ERROR".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Add missing module dependency in .Build.cs or verify *_API DLLEXPORT macro on C++ class.".into(),
            })
        } else if lower.contains("logshadercompilers: error") {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "shader_compile_error".into(),
                severity: "ERROR".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Run `uesdk native shader-validate` on the USF/HLSL shader before launching Editor.".into(),
            })
        } else if lower.contains("logscript: error") || lower.contains("accessed none") {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "blueprint_runtime_error".into(),
                severity: "ERROR".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Guard Null object references with IsValid checks in Blueprint or C++ before dereferencing.".into(),
            })
        } else if lower.contains("fatal error")
            || lower.contains("assertion failed")
            || lower.contains("unhandled exception")
        {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "engine_crash_or_assert".into(),
                severity: "FATAL".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Inspect callstack, check `.pdb` debug symbols with Windows CDB/WinDbg or RAD Debugger on the crashing local process.".into(),
            })
        } else if lower.contains("logpluginmanager: error")
            || lower.contains("failed to load plugin")
        {
            error_count += 1;
            Some(DiagnosticFinding {
                category: "plugin_load_failure".into(),
                severity: "ERROR".into(),
                line_number: ln,
                message: line.trim().to_string(),
                remediation_hint: "Verify `.uplugin` Enabled state, engine version compatibility (5.8.4), and module compilation.".into(),
            })
        } else if lower.contains(": warning:") || lower.contains("logpython: warning") {
            warning_count += 1;
            None
        } else {
            None
        };

        if let Some(f) = finding {
            findings.push(f);
        }
    }

    UnrealLogDiagnosticReport {
        total_lines_scanned: lines,
        error_count,
        warning_count,
        findings,
        clean_exit_detected: clean_exit,
    }
}

fn find_on_path(exe: &str) -> Option<String> {
    Command::new("where.exe")
        .arg(exe)
        .output()
        .ok()
        .filter(|o| o.status.success())
        .and_then(|o| {
            String::from_utf8_lossy(&o.stdout)
                .lines()
                .next()
                .map(|l| l.trim().to_string())
        })
        .filter(|s| !s.is_empty())
}

pub fn probe_debugging_and_vcs_tools(_repo_root: &Path) -> NativeToolchainProbe {
    let mut detected = Vec::new();

    let git_path = find_on_path("git.exe");
    let git_available = git_path.is_some();
    if let Some(p) = git_path {
        detected.push(p);
    }

    let lore_path = find_on_path("lore.exe");
    let lore_available = lore_path.is_some();
    if let Some(p) = lore_path {
        detected.push(p);
    }

    let mut cdb_path = find_on_path("cdb.exe");
    if cdb_path.is_none() {
        let sdk_cdb =
            PathBuf::from(r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe");
        if sdk_cdb.is_file() {
            cdb_path = Some(sdk_cdb.display().to_string());
        }
    }
    let cdb_available = cdb_path.is_some();
    if let Some(p) = cdb_path {
        detected.push(p);
    }

    let windbg_path = find_on_path("windbg.exe");
    let windbg_available = windbg_path.is_some();
    if let Some(p) = windbg_path {
        detected.push(p);
    }

    let raddbg_path = find_on_path("raddbg.exe");
    let raddbg_available = raddbg_path.is_some();
    if let Some(p) = raddbg_path {
        detected.push(p);
    }

    NativeToolchainProbe {
        git_available,
        git_primary_vcs: true,
        lore_available,
        lore_auto_migrate: false,
        cdb_available,
        windbg_available,
        raddbg_available,
        raddbg_cli_notes: "RAD Debugger (EPIC-R06) is primarily a native GUI debugger; launch interactively or inspect local crash dumps/PDBs via cdb.exe when automated CLI symbol dump is needed.".into(),
        detected_binaries: detected,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn diagnoses_ubt_compile_linker_and_blueprint_errors() {
        let sample = "\
[1/2] Foo.cpp(42): error C2065: 'MissingVar': undeclared identifier
Foo.obj : error LNK2019: unresolved external symbol __declspec(dllimport)
LogScript: Error: Accessed None trying to read property TargetActor
LogShaderCompilers: Error: Shader compile failed
Assertion failed: Ptr != nullptr
";
        let rep = analyze_unreal_log(sample);
        assert_eq!(rep.error_count, 5);
        assert_eq!(rep.findings[0].category, "cpp_compile_error");
        assert_eq!(rep.findings[1].category, "linker_error");
        assert_eq!(rep.findings[2].category, "blueprint_runtime_error");
        assert_eq!(rep.findings[3].category, "shader_compile_error");
        assert_eq!(rep.findings[4].category, "engine_crash_or_assert");
    }
}
