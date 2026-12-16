use base64::{Engine as _, engine::general_purpose::STANDARD as B64};
use clap::{Args, Parser, Subcommand};
use sdk_assets::{
    AssetPipelineJobSpec, CharacterMotionClip, CharacterPhysicsContract, LocomotionArchitecture,
    atomic_write_bytes, audit_lipsync_json_file, check_character_toolchain,
    discover_blender_installation, generate_character_profiles, inspect_dna_file,
    inspect_fbx_header, inspect_glb_header, preflight_asset_pipeline_job, route_character_prompt,
    validate_character_motion_clip, validate_character_physics, validate_locomotion_selection,
    verify_disk_package,
};
use sdk_capabilities::CapabilityRegistry;
use sdk_certification::{BenchmarkSuiteReport, run_benchmark_suite};
use sdk_core::{SdkError, SdkResult, StudioId, discover_sdk_root, is_valid_identifier, safe_child};
use sdk_mcp::run_stdio_server;
use sdk_rendering::{
    AdaptiveTarget, PerformanceSample, RenderingProfileId, ShaderValidationRequest,
    UpscalingMethod, analyze_performance_samples, apply_rendering_profile_guarded,
    compare_upscaling_runs, discover_dxc_compiler, discover_unreal_engines,
    generate_rendering_profiles, inspect_system_hardware, plan_adaptive_adjustment,
    read_rendering_status, resolve_gpu_compatibility, rollback_rendering_config,
    validate_hlsl_shader,
};
use sdk_security::sha256_hex;
use sdk_unreal_adapter::{
    analyze_unreal_log, discover_engine_modules_and_plugins, discover_metahuman_native_stack,
    inspect_ml_deformer_workflow, inspect_uproject, probe_bridge_status,
    probe_debugging_and_vcs_tools,
};
use sdk_visual::{
    AtmosphereWeatherSpec, ExpertQualityGateInput, MaterialSpec, VisualCertificationInput,
    certify_visual_quality, compare_before_after, evaluate_expert_quality_gate,
    inspect_visual_evidence, validate_atmosphere_spec, validate_material_spec,
};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::process::Command;

#[derive(Parser)]
#[command(
    name = "uesdk",
    version,
    about = "Unreal Game Development SDK V2 — Rust CLI & Antigravity MCP Control Plane"
)]
struct Cli {
    /// Explicit SDK root path (auto-discovered from current directory or executable when omitted)
    #[arg(long, global = true)]
    sdk_root: Option<PathBuf>,

    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Check local Unreal Engine, Antigravity CLI, Rust toolchain, and bridge prerequisites
    Doctor(DoctorArgs),
    /// Install validated SDK V2 skills into a workspace and/or global Antigravity scope
    Install(InstallArgs),
    /// Report installed SDK V2 skill status
    Status(WorkspaceScopeArgs),
    /// Manage and inspect SDK V2 skills
    Skills(SkillsArgs),
    /// Discover and inspect SDK V2 capabilities
    Capabilities(CapabilitiesArgs),
    /// Check Antigravity bridge and optional loopback Unreal MCP listener status
    Bridge(BridgeArgs),
    /// Inspect an Unreal .uproject and engine installation (read-only)
    Project(ProjectArgs),
    /// Run or report Rust vs Python parity and performance benchmarks
    Benchmark(BenchmarkArgs),
    /// Roll back workspace SDK skills to the prior snapshot
    Rollback(WorkspaceOnlyArgs),
    /// Remove SDK-managed skills from a workspace and/or global Antigravity scope
    Uninstall(InstallArgs),
    /// Start the official rmcp stdio MCP server
    McpServe,
    /// Inspect local GPU hardware and rendering capabilities
    Gpu(GpuArgs),
    /// Inspect, apply, optimize, benchmark, and roll back rendering settings
    Rendering(RenderingArgs),
    /// Validate PBR material specifications
    Materials(MaterialsArgs),
    /// Inspect and validate local Unreal/GLB assets
    Assets(AssetsArgs),
    /// Inspect, compare, benchmark, and certify visual evidence
    Visual(VisualArgs),
    /// Capture, analyze, and report GPU/runtime performance telemetry
    Performance(PerformanceArgs),
    /// Character engineering: MetaHuman DNA, motion schemas, locomotion, lip-sync, and profiles
    Character(CharacterArgs),
    /// Native Unreal engine discovery, MetaHuman stack, DXC shader validation, and diagnostics
    Native(NativeArgs),
}

#[derive(Args)]
struct DoctorArgs {
    #[arg(long)]
    engine: Option<PathBuf>,
    #[arg(long)]
    agy: Option<PathBuf>,
}

#[derive(Args)]
struct InstallArgs {
    #[arg(long)]
    workspace: Option<PathBuf>,
    #[arg(long)]
    global: bool,
}

#[derive(Args)]
struct WorkspaceScopeArgs {
    #[arg(long)]
    workspace: Option<PathBuf>,
    #[arg(long)]
    global: bool,
}

#[derive(Args)]
struct WorkspaceOnlyArgs {
    #[arg(long)]
    workspace: PathBuf,
}

#[derive(Args)]
struct SkillsArgs {
    #[command(subcommand)]
    action: SkillsSubcommand,
}

#[derive(Subcommand)]
enum SkillsSubcommand {
    List {
        #[arg(long)]
        studio: Option<String>,
    },
    Validate,
}

#[derive(Args)]
struct CapabilitiesArgs {
    #[command(subcommand)]
    action: CapabilitiesSubcommand,
}

#[derive(Subcommand)]
enum CapabilitiesSubcommand {
    List {
        #[arg(long)]
        studio: Option<String>,
        #[arg(long)]
        status: Option<String>,
        #[arg(long)]
        query: Option<String>,
    },
    Inspect {
        id: String,
    },
}

#[derive(Args)]
struct BridgeArgs {
    #[command(subcommand)]
    action: BridgeSubcommand,
}

#[derive(Subcommand)]
enum BridgeSubcommand {
    Status {
        #[arg(long)]
        endpoint: Option<String>,
        #[arg(long)]
        agy: Option<PathBuf>,
    },
}

#[derive(Args)]
struct ProjectArgs {
    #[command(subcommand)]
    action: ProjectSubcommand,
}

#[derive(Subcommand)]
enum ProjectSubcommand {
    Inspect {
        #[arg(long)]
        uproject: PathBuf,
        #[arg(long)]
        engine: PathBuf,
    },
}

#[derive(Args)]
struct BenchmarkArgs {
    #[command(subcommand)]
    action: BenchmarkSubcommand,
}

#[derive(Args)]
struct GpuArgs {
    #[command(subcommand)]
    action: GpuSubcommand,
}

#[derive(Subcommand)]
enum GpuSubcommand {
    Inspect {
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        project: Option<PathBuf>,
    },
    Capabilities {
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        project: Option<PathBuf>,
    },
}

#[derive(Args)]
struct RenderingArgs {
    #[command(subcommand)]
    action: RenderingSubcommand,
}

#[derive(Subcommand)]
enum RenderingSubcommand {
    Status {
        #[arg(long)]
        uproject: PathBuf,
        #[arg(long)]
        engine: Option<PathBuf>,
    },
    Compatibility {
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        project: Option<PathBuf>,
    },
    Profiles {
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        project: Option<PathBuf>,
    },
    Apply {
        #[arg(long)]
        uproject: PathBuf,
        #[arg(long)]
        profile: String,
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        approve: bool,
    },
    Optimize {
        #[arg(long)]
        uproject: PathBuf,
        #[arg(long)]
        samples: PathBuf,
        #[arg(long, default_value_t = 40.0)]
        target_fps: f64,
        #[arg(long, default_value = "adaptive")]
        profile: String,
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        approve: bool,
    },
    Benchmark {
        #[arg(long)]
        input: PathBuf,
    },
    Rollback {
        #[arg(long)]
        uproject: PathBuf,
    },
}

#[derive(Args)]
struct MaterialsArgs {
    #[command(subcommand)]
    action: MaterialsSubcommand,
}

#[derive(Subcommand)]
enum MaterialsSubcommand {
    Validate {
        #[arg(long)]
        spec: PathBuf,
    },
}

#[derive(Args)]
struct AssetsArgs {
    #[command(subcommand)]
    action: AssetsSubcommand,
}

#[derive(Subcommand)]
enum AssetsSubcommand {
    Inspect {
        #[arg(long)]
        path: PathBuf,
    },
    Validate {
        #[arg(long)]
        path: PathBuf,
    },
    BlenderCheck {
        #[arg(long)]
        blender: Option<PathBuf>,
    },
    PipelinePreflight {
        #[arg(long)]
        spec: PathBuf,
        #[arg(long)]
        blender: Option<PathBuf>,
    },
}

#[derive(Args)]
struct VisualArgs {
    #[command(subcommand)]
    action: VisualSubcommand,
}

#[derive(Subcommand)]
enum VisualSubcommand {
    Inspect {
        #[arg(long)]
        dir: PathBuf,
    },
    Benchmark {
        #[arg(long)]
        input: PathBuf,
    },
    Compare {
        #[arg(long)]
        before: PathBuf,
        #[arg(long)]
        after: PathBuf,
    },
    Certify {
        #[arg(long)]
        input: PathBuf,
    },
    AtmosphereCheck {
        #[arg(long)]
        spec: PathBuf,
    },
    ExpertGate {
        #[arg(long)]
        input: PathBuf,
    },
}

#[derive(Args)]
struct PerformanceArgs {
    #[command(subcommand)]
    action: PerformanceSubcommand,
}

#[derive(Subcommand)]
enum PerformanceSubcommand {
    Capture {
        #[arg(long)]
        uproject: PathBuf,
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        output: Option<PathBuf>,
    },
    Analyze {
        #[arg(long)]
        input: PathBuf,
    },
    Report {
        #[arg(long)]
        input: PathBuf,
    },
}

#[derive(Args)]
struct CharacterArgs {
    #[command(subcommand)]
    action: CharacterSubcommand,
}

#[derive(Subcommand)]
enum CharacterSubcommand {
    ValidateMotion {
        #[arg(long)]
        input: PathBuf,
    },
    InspectDna {
        #[arg(long)]
        path: PathBuf,
    },
    CheckDeps {
        #[arg(long)]
        engine: Option<PathBuf>,
    },
    Profiles {
        #[arg(long)]
        vram_mb: Option<u64>,
    },
    Route {
        #[arg(long)]
        prompt: String,
    },
    LocomotionSelect {
        #[arg(long, default_value = "jatra")]
        arch: String,
        #[arg(long)]
        dual_mandatory: bool,
        #[arg(long)]
        experimental_lmm_opt_in: bool,
    },
    PhysicsCheck {
        #[arg(long)]
        spec: PathBuf,
        #[arg(long)]
        vram_mb: Option<u64>,
    },
    LipsyncAudit {
        #[arg(long)]
        input: PathBuf,
    },
}

#[derive(Args)]
struct NativeArgs {
    #[command(subcommand)]
    action: NativeSubcommand,
}

#[derive(Subcommand)]
enum NativeSubcommand {
    DiscoverEngine {
        #[arg(long)]
        engine: Option<PathBuf>,
    },
    MetahumanStack {
        #[arg(long)]
        engine: Option<PathBuf>,
        #[arg(long)]
        uproject: Option<PathBuf>,
    },
    ShaderCompiler,
    ShaderValidate {
        #[arg(long)]
        source: PathBuf,
        #[arg(long, default_value = "ps_6_0")]
        profile: String,
        #[arg(long, default_value = "main")]
        entry: String,
        #[arg(long)]
        spirv: bool,
    },
    DiagnoseLog {
        #[arg(long)]
        log: PathBuf,
    },
    ToolchainStatus {
        #[arg(long)]
        repo: Option<PathBuf>,
    },
    Route {
        #[arg(long)]
        prompt: String,
    },
}

#[derive(Subcommand)]
enum BenchmarkSubcommand {
    Run {
        #[arg(long, default_value_t = 25)]
        iterations: usize,
        #[arg(long)]
        include_python: bool,
    },
    Report,
}

#[derive(Debug, Serialize, Deserialize)]
struct RollbackSnapshot {
    schema: u32,
    skills: BTreeMap<String, RollbackSkillEntry>,
}

#[derive(Debug, Serialize, Deserialize)]
struct RollbackSkillEntry {
    previous_b64: String,
    current_sha256: String,
}

fn resolve_sdk_root(explicit: Option<PathBuf>) -> SdkResult<PathBuf> {
    if let Some(p) = explicit {
        return Ok(std::fs::canonicalize(p)?);
    }
    if let Ok(cwd) = std::env::current_dir()
        && let Ok(found) = discover_sdk_root(&cwd)
    {
        return Ok(found);
    }
    if let Ok(exe) = std::env::current_exe()
        && let Ok(found) = discover_sdk_root(&exe)
    {
        return Ok(found);
    }
    Err(SdkError::Registry(
        "unable to locate SDK root; pass --sdk-root <path>".into(),
    ))
}

fn collect_v2_skills(
    sdk_root: &Path,
    reg: &CapabilityRegistry,
) -> SdkResult<Vec<(String, PathBuf)>> {
    let mut out = Vec::new();
    let mut seen = BTreeSet::new();
    for sk in reg.skills() {
        if !is_valid_identifier(&sk.name) || !seen.insert(sk.name.clone()) {
            return Err(SdkError::Registry(format!(
                "invalid or duplicate V2 skill: {}",
                sk.name
            )));
        }
        let full = safe_child(sdk_root, Path::new(&sk.path))?;
        if !full.is_file() {
            return Err(SdkError::Registry(format!(
                "missing skill markdown file: {}",
                full.display()
            )));
        }
        let text = std::fs::read_to_string(&full)?;
        let expected_prefix = format!("---\nname: {}\ndescription: ", sk.name);
        if !text.replace("\r\n", "\n").starts_with(&expected_prefix) {
            return Err(SdkError::Registry(format!(
                "skill '{}' lacks canonical YAML frontmatter",
                sk.name
            )));
        }
        out.push((sk.name.clone(), full));
    }
    Ok(out)
}

fn copy_skill_dir_recursive(src_dir: &Path, dst_dir: &Path) -> SdkResult<()> {
    std::fs::create_dir_all(dst_dir)?;
    for entry in std::fs::read_dir(src_dir)? {
        let entry = entry?;
        let name = entry.file_name();
        let src_path = entry.path();
        let dst_path = dst_dir.join(&name);
        if src_path.is_dir() {
            copy_skill_dir_recursive(&src_path, &dst_path)?;
        } else if src_path.is_file() {
            let bytes = std::fs::read(&src_path)?;
            atomic_write_bytes(&dst_path, &bytes)?;
        }
    }
    Ok(())
}

fn global_skills_dir() -> SdkResult<PathBuf> {
    let home = std::env::var_os("USERPROFILE")
        .or_else(|| std::env::var_os("HOME"))
        .ok_or_else(|| SdkError::Registry("USERPROFILE/HOME not set".into()))?;
    Ok(PathBuf::from(home)
        .join(".gemini")
        .join("config")
        .join("skills"))
}

fn install_global_orchestrator(sdk_root: &Path) -> SdkResult<()> {
    let src_dir = sdk_root
        .join("antigravity")
        .join("skills")
        .join("unreal-game-development-sdk");
    let src_skill = src_dir.join("SKILL.md");
    if !src_skill.is_file() {
        return Err(SdkError::Registry(format!(
            "missing top-level orchestration skill: {}",
            src_skill.display()
        )));
    }
    let dst_dir = global_skills_dir()?.join("unreal-game-development-sdk");
    let marker = dst_dir.join(".unreal-sdk-v2-sha256");
    let expected_bytes = std::fs::read(&src_skill)?;
    let expected_hash = sha256_hex(&expected_bytes);

    if dst_dir.exists() {
        let existing = dst_dir.join("SKILL.md");
        if !marker.is_file() {
            return Err(SdkError::SecurityViolation(format!(
                "refusing to overwrite unmanaged global skill at {}",
                dst_dir.display()
            )));
        }
        let recorded = std::fs::read_to_string(&marker)?;
        let current = std::fs::read(&existing)?;
        if sha256_hex(&current) != recorded.trim() {
            return Err(SdkError::SecurityViolation(
                "global unreal-game-development-sdk SKILL.md was modified locally".into(),
            ));
        }
    }

    copy_skill_dir_recursive(&src_dir, &dst_dir)?;
    atomic_write_bytes(&marker, format!("{expected_hash}\n").as_bytes())?;
    println!(
        "global unreal-game-development-sdk installed -> {}",
        dst_dir.display()
    );
    Ok(())
}

fn uninstall_global_orchestrator() -> SdkResult<()> {
    let dst_dir = global_skills_dir()?.join("unreal-game-development-sdk");
    if !dst_dir.exists() {
        println!("global unreal-game-development-sdk absent");
        return Ok(());
    }
    let marker = dst_dir.join(".unreal-sdk-v2-sha256");
    let skill = dst_dir.join("SKILL.md");
    if !marker.is_file() || !skill.is_file() {
        return Err(SdkError::SecurityViolation(
            "refusing to remove unmanaged global skill".into(),
        ));
    }
    let recorded = std::fs::read_to_string(&marker)?;
    let current = std::fs::read(&skill)?;
    if sha256_hex(&current) != recorded.trim() {
        return Err(SdkError::SecurityViolation(
            "refusing to remove locally edited global skill".into(),
        ));
    }
    std::fs::remove_dir_all(&dst_dir)?;
    println!("global unreal-game-development-sdk removed");
    Ok(())
}

fn install_workspace_skills(
    sdk_root: &Path,
    workspace: &Path,
    reg: &CapabilityRegistry,
) -> SdkResult<()> {
    let root = std::fs::canonicalize(workspace)?;
    if !root.is_dir() {
        return Err(SdkError::PathViolation(
            "workspace must be an existing directory".into(),
        ));
    }
    let skills_root = root.join(".agents").join("skills");
    std::fs::create_dir_all(&skills_root)?;
    let v2_skills = collect_v2_skills(sdk_root, reg)?;

    let mut rollback_map = BTreeMap::new();
    let mut needs_rollback = false;

    for (name, src_md) in &v2_skills {
        let target_dir = skills_root.join(name);
        let target_md = target_dir.join("SKILL.md");
        let marker = target_dir.join(".unreal-sdk-v2-sha256");
        let new_bytes = std::fs::read(src_md)?;
        let new_hash = sha256_hex(&new_bytes);

        if target_dir.exists() {
            if !marker.is_file() || !target_md.is_file() {
                return Err(SdkError::SecurityViolation(format!(
                    "existing skill is not managed by SDK V2: {name}"
                )));
            }
            let old_bytes = std::fs::read(&target_md)?;
            let recorded = std::fs::read_to_string(&marker)?;
            if sha256_hex(&old_bytes) != recorded.trim() {
                return Err(SdkError::SecurityViolation(format!(
                    "local SDK V2 skill was edited: {name}"
                )));
            }
            if old_bytes != new_bytes {
                needs_rollback = true;
            }
            rollback_map.insert(
                name.clone(),
                RollbackSkillEntry {
                    previous_b64: B64.encode(&old_bytes),
                    current_sha256: new_hash,
                },
            );
        }
    }

    if needs_rollback {
        let snap = RollbackSnapshot {
            schema: 2,
            skills: rollback_map,
        };
        let snap_path = root.join(".agents").join(".unreal-sdk-v2-rollback.json");
        atomic_write_bytes(&snap_path, &serde_json::to_vec_pretty(&snap)?)?;
    }

    for (name, src_md) in &v2_skills {
        let src_dir = src_md.parent().unwrap();
        let target_dir = skills_root.join(name);
        let new_bytes = std::fs::read(src_md)?;
        let new_hash = sha256_hex(&new_bytes);
        copy_skill_dir_recursive(src_dir, &target_dir)?;
        atomic_write_bytes(
            &target_dir.join(".unreal-sdk-v2-sha256"),
            format!("{new_hash}\n").as_bytes(),
        )?;
        println!("{name} installed");
    }

    Ok(())
}

fn uninstall_workspace_skills(
    sdk_root: &Path,
    workspace: &Path,
    reg: &CapabilityRegistry,
) -> SdkResult<()> {
    let root = std::fs::canonicalize(workspace)?;
    let skills_root = root.join(".agents").join("skills");
    let v2_skills = collect_v2_skills(sdk_root, reg)?;

    for (name, _) in &v2_skills {
        let target_dir = skills_root.join(name);
        if target_dir.exists() {
            let target_md = target_dir.join("SKILL.md");
            let marker = target_dir.join(".unreal-sdk-v2-sha256");
            if !marker.is_file() || !target_md.is_file() {
                return Err(SdkError::SecurityViolation(format!(
                    "refusing to uninstall unmanaged skill: {name}"
                )));
            }
            let bytes = std::fs::read(&target_md)?;
            let recorded = std::fs::read_to_string(&marker)?;
            if sha256_hex(&bytes) != recorded.trim() {
                return Err(SdkError::SecurityViolation(format!(
                    "local SDK V2 skill was edited; refusing uninstall: {name}"
                )));
            }
        }
    }

    for (name, _) in &v2_skills {
        let target_dir = skills_root.join(name);
        if target_dir.exists() {
            std::fs::remove_dir_all(&target_dir)?;
            println!("{name} absent");
        }
    }
    Ok(())
}

fn rollback_workspace_skills(workspace: &Path) -> SdkResult<()> {
    let root = std::fs::canonicalize(workspace)?;
    let snap_path = root.join(".agents").join(".unreal-sdk-v2-rollback.json");
    if !snap_path.is_file() {
        return Err(SdkError::Registry(
            "no SDK V2 rollback snapshot present".into(),
        ));
    }
    let snap: RollbackSnapshot = serde_json::from_str(&std::fs::read_to_string(&snap_path)?)?;
    if snap.schema != 2 {
        return Err(SdkError::Registry(
            "unsupported rollback snapshot schema".into(),
        ));
    }
    let skills_root = root.join(".agents").join("skills");
    for (name, entry) in &snap.skills {
        let target_dir = skills_root.join(name);
        let target_md = target_dir.join("SKILL.md");
        let marker = target_dir.join(".unreal-sdk-v2-sha256");
        let prev_bytes = B64
            .decode(&entry.previous_b64)
            .map_err(|e| SdkError::Registry(format!("invalid rollback payload: {e}")))?;
        let current_bytes = std::fs::read(&target_md)?;
        let cur_hash = sha256_hex(&current_bytes);
        if cur_hash != entry.current_sha256 && cur_hash != sha256_hex(&prev_bytes) {
            return Err(SdkError::SecurityViolation(format!(
                "installed skill '{name}' differs from rollback snapshot"
            )));
        }
        atomic_write_bytes(&target_md, &prev_bytes)?;
        atomic_write_bytes(&marker, format!("{}\n", sha256_hex(&prev_bytes)).as_bytes())?;
        println!("{name} rolled_back");
    }
    std::fs::remove_file(snap_path)?;
    Ok(())
}

#[tokio::main]
async fn main() {
    if let Err(err) = run().await {
        eprintln!("error: {err}");
        std::process::exit(1);
    }
}

async fn run() -> SdkResult<()> {
    let cli = Cli::parse();
    let sdk_root = resolve_sdk_root(cli.sdk_root)?;

    match cli.command {
        Commands::Doctor(args) => {
            let bridge = probe_bridge_status(args.agy.as_deref(), None);
            let rustc_bin = std::env::var_os("USERPROFILE")
                .map(|h| {
                    PathBuf::from(h)
                        .join(".cargo")
                        .join("bin")
                        .join("rustc.exe")
                })
                .filter(|p| p.is_file())
                .unwrap_or_else(|| PathBuf::from("rustc"));
            let rustc_ver = Command::new(rustc_bin)
                .arg("--version")
                .output()
                .ok()
                .filter(|o| o.status.success())
                .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string());
            let python_ver = Command::new("python")
                .arg("--version")
                .output()
                .ok()
                .filter(|o| o.status.success())
                .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string());
            let git_ok = Command::new("git")
                .arg("--version")
                .output()
                .map(|o| o.status.success())
                .unwrap_or(false);
            let resolved_engine = args
                .engine
                .or_else(|| discover_unreal_engines().into_iter().next());
            let engine_version = resolved_engine.as_deref().and_then(|eng| {
                let bv = eng.join("Engine").join("Build").join("Build.version");
                std::fs::read_to_string(bv).ok().and_then(|raw| {
                    let clean = raw.trim_start_matches('\u{feff}');
                    serde_json::from_str::<serde_json::Value>(clean)
                        .ok()
                        .map(|v| {
                            format!(
                                "{}.{}.{}",
                                v["MajorVersion"], v["MinorVersion"], v["PatchVersion"]
                            )
                        })
                })
            });
            println!(
                "{}",
                serde_json::to_string_pretty(&json!({
                    "sdk_version": env!("CARGO_PKG_VERSION"),
                    "sdk_root": sdk_root,
                    "rustc": rustc_ver,
                    "python": python_ver,
                    "git_available": git_ok,
                    "antigravity_cli": bridge.antigravity_version,
                    "bridge_enabled": bridge.bridge_enabled,
                    "bridge_plugin_dir": bridge.bridge_plugin_dir,
                    "unreal_version": engine_version,
                }))?
            );
        }
        Commands::Install(args) => {
            let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
            if args.workspace.is_none() && !args.global {
                return Err(SdkError::Registry(
                    "specify --workspace <path> and/or --global".into(),
                ));
            }
            if let Some(ws) = args.workspace {
                install_workspace_skills(&sdk_root, &ws, &reg)?;
            }
            if args.global {
                install_global_orchestrator(&sdk_root)?;
            }
        }
        Commands::Uninstall(args) => {
            let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
            if args.workspace.is_none() && !args.global {
                return Err(SdkError::Registry(
                    "specify --workspace <path> and/or --global".into(),
                ));
            }
            if let Some(ws) = args.workspace {
                uninstall_workspace_skills(&sdk_root, &ws, &reg)?;
            }
            if args.global {
                uninstall_global_orchestrator()?;
            }
        }
        Commands::Status(args) => {
            let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
            if let Some(ws) = args.workspace {
                let skills_root = std::fs::canonicalize(&ws)?.join(".agents").join("skills");
                for sk in reg.skills() {
                    let state = if skills_root.join(&sk.name).join("SKILL.md").is_file() {
                        "active"
                    } else {
                        "absent"
                    };
                    println!("{} {}", sk.name, state);
                }
            }
            if args.global {
                let g = global_skills_dir()?.join("unreal-game-development-sdk");
                println!(
                    "global unreal-game-development-sdk {}",
                    if g.join("SKILL.md").is_file() {
                        "active"
                    } else {
                        "absent"
                    }
                );
            }
        }
        Commands::Rollback(args) => {
            rollback_workspace_skills(&args.workspace)?;
        }
        Commands::Skills(args) => {
            let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
            match args.action {
                SkillsSubcommand::List { studio } => {
                    let studio_filter: Option<StudioId> = studio
                        .as_deref()
                        .map(|s| serde_json::from_value(json!(s)))
                        .transpose()?;
                    let items: Vec<_> = reg
                        .skills()
                        .iter()
                        .filter(|s| studio_filter.is_none_or(|st| s.studio == st))
                        .collect();
                    println!("{}", serde_json::to_string_pretty(&items)?);
                }
                SkillsSubcommand::Validate => {
                    let validated = collect_v2_skills(&sdk_root, &reg)?;
                    println!(
                        "{}",
                        serde_json::to_string_pretty(&json!({
                            "valid": true,
                            "skill_count": validated.len(),
                            "capability_summary": reg.summary()
                        }))?
                    );
                }
            }
        }
        Commands::Capabilities(args) => {
            let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
            match args.action {
                CapabilitiesSubcommand::List {
                    studio,
                    status,
                    query,
                } => {
                    let st_filter = studio
                        .as_deref()
                        .map(|s| serde_json::from_value(json!(s)))
                        .transpose()?;
                    let status_filter = status
                        .as_deref()
                        .map(|s| serde_json::from_value(json!(s.to_ascii_uppercase())))
                        .transpose()?;
                    let items = reg.filter(st_filter, status_filter, None, query.as_deref());
                    println!("{}", serde_json::to_string_pretty(&items)?);
                }
                CapabilitiesSubcommand::Inspect { id } => {
                    let cap = reg.get(&id)?;
                    println!("{}", serde_json::to_string_pretty(cap)?);
                }
            }
        }
        Commands::Bridge(args) => match args.action {
            BridgeSubcommand::Status { endpoint, agy } => {
                let status = probe_bridge_status(agy.as_deref(), endpoint.as_deref());
                println!("{}", serde_json::to_string_pretty(&status)?);
            }
        },
        Commands::Project(args) => match args.action {
            ProjectSubcommand::Inspect { uproject, engine } => {
                let info = inspect_uproject(&uproject, &engine)?;
                println!("{}", serde_json::to_string_pretty(&info)?);
            }
        },
        Commands::Benchmark(args) => match args.action {
            BenchmarkSubcommand::Run {
                iterations,
                include_python,
            } => {
                let report = run_benchmark_suite(&sdk_root, iterations, include_python).await?;
                println!("{}", serde_json::to_string_pretty(&report)?);
            }
            BenchmarkSubcommand::Report => {
                let path = sdk_root
                    .join("reports")
                    .join("local")
                    .join("benchmark-metrics.json");
                if !path.is_file() {
                    return Err(SdkError::Registry(
                        "no benchmark metrics recorded yet; run `uesdk benchmark run` first".into(),
                    ));
                }
                let report: BenchmarkSuiteReport =
                    serde_json::from_str(&std::fs::read_to_string(&path)?)?;
                println!("{}", serde_json::to_string_pretty(&report)?);
            }
        },
        Commands::McpServe => {
            run_stdio_server(sdk_root).await?;
        }
        Commands::Gpu(args) => match args.action {
            GpuSubcommand::Inspect { engine, project } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let proj_root = project.as_deref().and_then(|p| p.parent());
                let hw = inspect_system_hardware(eng.as_deref(), proj_root)?;
                println!("{}", serde_json::to_string_pretty(&hw)?);
            }
            GpuSubcommand::Capabilities { engine, project } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let proj_root = project.as_deref().and_then(|p| p.parent());
                let hw = inspect_system_hardware(eng.as_deref(), proj_root)?;
                let compat = resolve_gpu_compatibility(&hw);
                println!("{}", serde_json::to_string_pretty(&compat)?);
            }
        },
        Commands::Rendering(args) => match args.action {
            RenderingSubcommand::Status { uproject, engine } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let st = read_rendering_status(&uproject, eng.as_deref())?;
                println!("{}", serde_json::to_string_pretty(&st)?);
            }
            RenderingSubcommand::Compatibility { engine, project } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let proj_root = project.as_deref().and_then(|p| p.parent());
                let hw = inspect_system_hardware(eng.as_deref(), proj_root)?;
                let compat = resolve_gpu_compatibility(&hw);
                println!("{}", serde_json::to_string_pretty(&compat)?);
            }
            RenderingSubcommand::Profiles { engine, project } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let proj_root = project.as_deref().and_then(|p| p.parent());
                let hw = inspect_system_hardware(eng.as_deref(), proj_root)?;
                let profiles = generate_rendering_profiles(&hw);
                println!("{}", serde_json::to_string_pretty(&profiles)?);
            }
            RenderingSubcommand::Apply {
                uproject,
                profile,
                engine,
                approve,
            } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let hw = inspect_system_hardware(eng.as_deref(), uproject.parent())?;
                let compat = resolve_gpu_compatibility(&hw);
                let pid = RenderingProfileId::parse(&profile)?;
                let prof = generate_rendering_profiles(&hw)
                    .into_iter()
                    .find(|p| p.id == pid)
                    .ok_or_else(|| SdkError::Registry("profile not found".into()))?;
                let res = apply_rendering_profile_guarded(&uproject, &prof, &compat, approve)?;
                println!("{}", serde_json::to_string_pretty(&res)?);
            }
            RenderingSubcommand::Optimize {
                uproject,
                samples,
                target_fps,
                profile,
                engine,
                approve,
            } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let hw = inspect_system_hardware(eng.as_deref(), uproject.parent())?;
                let compat = resolve_gpu_compatibility(&hw);
                let pid = RenderingProfileId::parse(&profile)?;
                let base_prof = generate_rendering_profiles(&hw)
                    .into_iter()
                    .find(|p| p.id == pid)
                    .ok_or_else(|| SdkError::Registry("profile not found".into()))?;
                let sample_list: Vec<PerformanceSample> =
                    serde_json::from_str(&std::fs::read_to_string(&samples)?)?;
                let analysis = analyze_performance_samples(&sample_list)?;
                let decision = plan_adaptive_adjustment(
                    &base_prof,
                    &analysis,
                    &AdaptiveTarget {
                        target_fps,
                        hysteresis_deadband_fps: 3.0,
                        min_screen_percentage: 65,
                        max_vram_mb: hw.primary_gpu.dedicated_vram_mb.saturating_sub(256),
                        allow_frame_generation: false,
                    },
                );
                let applied = if approve && decision.action != "HOLD" {
                    Some(apply_rendering_profile_guarded(
                        &uproject,
                        &decision.updated_profile,
                        &compat,
                        true,
                    )?)
                } else {
                    None
                };
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "analysis": analysis,
                        "decision": decision,
                        "applied": applied,
                    }))?
                );
            }
            RenderingSubcommand::Benchmark { input } => {
                #[derive(Deserialize)]
                struct BenchmarkInputRow {
                    label: String,
                    upscaler: UpscalingMethod,
                    screen_percentage: u32,
                    frame_generation: bool,
                    samples: Vec<PerformanceSample>,
                }
                let raw: Vec<BenchmarkInputRow> =
                    serde_json::from_str(&std::fs::read_to_string(&input)?)?;
                let tuples: Vec<_> = raw
                    .into_iter()
                    .map(|r| {
                        (
                            r.label,
                            r.upscaler,
                            r.screen_percentage,
                            r.frame_generation,
                            r.samples,
                        )
                    })
                    .collect();
                let rows = compare_upscaling_runs(&tuples)?;
                println!("{}", serde_json::to_string_pretty(&rows)?);
            }
            RenderingSubcommand::Rollback { uproject } => {
                let path = rollback_rendering_config(&uproject)?;
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "rolled_back": true,
                        "config_path": path,
                    }))?
                );
            }
        },
        Commands::Materials(args) => match args.action {
            MaterialsSubcommand::Validate { spec } => {
                let raw = std::fs::read_to_string(&spec)?;
                let specs: Vec<MaterialSpec> = if raw.trim_start().starts_with('[') {
                    serde_json::from_str(&raw)?
                } else {
                    vec![serde_json::from_str(&raw)?]
                };
                let results: Vec<_> = specs.iter().map(validate_material_spec).collect();
                let all_valid = results.iter().all(|r| r.valid);
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "all_valid": all_valid,
                        "results": results,
                    }))?
                );
                if !all_valid {
                    return Err(SdkError::Workflow(
                        "one or more material specs failed validation".into(),
                    ));
                }
            }
        },
        Commands::Assets(args) => match args.action {
            AssetsSubcommand::Inspect { path } => {
                let pkg = verify_disk_package(&path)?;
                let ext = path
                    .extension()
                    .and_then(|e| e.to_str())
                    .map(|e| e.to_ascii_lowercase());
                let glb = if ext.as_deref() == Some("glb") && path.is_file() {
                    Some(inspect_glb_header(&path)?)
                } else {
                    None
                };
                let fbx = if ext.as_deref() == Some("fbx") && path.is_file() {
                    Some(inspect_fbx_header(&path)?)
                } else {
                    None
                };
                println!(
                    "{}",
                    serde_json::to_string_pretty(
                        &json!({ "package": pkg, "glb": glb, "fbx": fbx })
                    )?
                );
            }
            AssetsSubcommand::Validate { path } => {
                let pkg = verify_disk_package(&path)?;
                if !pkg.exists || pkg.size_bytes == 0 {
                    return Err(SdkError::Workflow(format!(
                        "asset missing or empty: {}",
                        path.display()
                    )));
                }
                let ext = path
                    .extension()
                    .and_then(|e| e.to_str())
                    .map(|e| e.to_ascii_lowercase());
                let mut fbx_info = None;
                if ext.as_deref() == Some("glb") {
                    let glb = inspect_glb_header(&path)?;
                    if !glb.valid {
                        return Err(SdkError::Workflow("invalid GLB binary header".into()));
                    }
                } else if ext.as_deref() == Some("fbx") {
                    let fbx = inspect_fbx_header(&path)?;
                    if !fbx.valid {
                        return Err(SdkError::Workflow("invalid FBX header".into()));
                    }
                    fbx_info = Some(fbx);
                }
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({ "package": pkg, "fbx": fbx_info }))?
                );
            }
            AssetsSubcommand::BlenderCheck { blender } => {
                let info = discover_blender_installation(blender.as_deref());
                println!("{}", serde_json::to_string_pretty(&info)?);
                if !info.installed {
                    return Err(SdkError::Workflow(
                        "Blender executable not discovered".into(),
                    ));
                }
            }
            AssetsSubcommand::PipelinePreflight { spec, blender } => {
                let raw = std::fs::read_to_string(&spec)?;
                let parsed: AssetPipelineJobSpec =
                    serde_json::from_str(raw.trim_start_matches('\u{feff}'))?;
                let hw = inspect_system_hardware(None, None).ok();
                let vram = hw.as_ref().map(|h| h.primary_gpu.dedicated_vram_mb);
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
                let preflight =
                    preflight_asset_pipeline_job(&parsed, vram, uccb_available, blender.as_deref());
                println!("{}", serde_json::to_string_pretty(&preflight)?);
                if !preflight.allowed {
                    return Err(SdkError::Workflow(format!(
                        "asset pipeline preflight blocked: {}",
                        preflight.blockers.join("; ")
                    )));
                }
            }
        },
        Commands::Visual(args) => match args.action {
            VisualSubcommand::Inspect { dir } => {
                let rep = inspect_visual_evidence(&dir)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            VisualSubcommand::Benchmark { input } => {
                let cert: VisualCertificationInput =
                    serde_json::from_str(&std::fs::read_to_string(&input)?)?;
                let rep = certify_visual_quality(&cert)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            VisualSubcommand::Compare { before, after } => {
                let rep = compare_before_after(&before, &after)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            VisualSubcommand::Certify { input } => {
                let cert: VisualCertificationInput =
                    serde_json::from_str(&std::fs::read_to_string(&input)?)?;
                let rep = certify_visual_quality(&cert)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            VisualSubcommand::AtmosphereCheck { spec } => {
                let raw = std::fs::read_to_string(&spec)?;
                let specs: Vec<AtmosphereWeatherSpec> = if raw.trim_start().starts_with('[') {
                    serde_json::from_str(&raw)?
                } else {
                    vec![serde_json::from_str(&raw)?]
                };
                let results: Vec<_> = specs.iter().map(validate_atmosphere_spec).collect();
                let all_valid = results.iter().all(|r| r.valid);
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "all_valid": all_valid,
                        "results": results,
                    }))?
                );
                if !all_valid {
                    return Err(SdkError::Workflow(
                        "one or more atmosphere specs failed validation".into(),
                    ));
                }
            }
            VisualSubcommand::ExpertGate { input } => {
                let raw = std::fs::read_to_string(&input)?;
                let parsed: ExpertQualityGateInput =
                    serde_json::from_str(raw.trim_start_matches('\u{feff}'))?;
                let report = evaluate_expert_quality_gate(&parsed)?;
                println!("{}", serde_json::to_string_pretty(&report)?);
            }
        },
        Commands::Performance(args) => match args.action {
            PerformanceSubcommand::Capture {
                uproject,
                engine,
                output,
            } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let hw = inspect_system_hardware(eng.as_deref(), uproject.parent())?;
                let status = read_rendering_status(&uproject, eng.as_deref())?;
                let payload = json!({
                    "hardware": hw,
                    "rendering_status": status,
                });
                if let Some(out_path) = output {
                    atomic_write_bytes(&out_path, &serde_json::to_vec_pretty(&payload)?)?;
                }
                println!("{}", serde_json::to_string_pretty(&payload)?);
            }
            PerformanceSubcommand::Analyze { input } => {
                let sample_list: Vec<PerformanceSample> =
                    serde_json::from_str(&std::fs::read_to_string(&input)?)?;
                let analysis = analyze_performance_samples(&sample_list)?;
                println!("{}", serde_json::to_string_pretty(&analysis)?);
            }
            PerformanceSubcommand::Report { input } => {
                let sample_list: Vec<PerformanceSample> =
                    serde_json::from_str(&std::fs::read_to_string(&input)?)?;
                let analysis = analyze_performance_samples(&sample_list)?;
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "summary": format!(
                            "Avg Native: {:.1} FPS | Avg Displayed: {:.1} FPS | 1% Low: {:.1} FPS | GPU: {:.2} ms | Bottleneck: {:?}",
                            analysis.avg_native_fps,
                            analysis.avg_displayed_fps,
                            analysis.p1_low_native_fps,
                            analysis.avg_gpu_frame_ms,
                            analysis.bottleneck
                        ),
                        "analysis": analysis,
                    }))?
                );
            }
        },
        Commands::Character(args) => match args.action {
            CharacterSubcommand::ValidateMotion { input } => {
                let raw = std::fs::read_to_string(&input)?;
                let clip: CharacterMotionClip =
                    serde_json::from_str(raw.trim_start_matches('\u{feff}'))?;
                let rep = validate_character_motion_clip(&clip);
                println!("{}", serde_json::to_string_pretty(&rep)?);
                if !rep.valid {
                    return Err(SdkError::Workflow(format!(
                        "character motion validation failed: {}",
                        rep.errors.join("; ")
                    )));
                }
            }
            CharacterSubcommand::InspectDna { path } => {
                let rep = inspect_dna_file(&path)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            CharacterSubcommand::CheckDeps { engine } => {
                let eng = engine.or_else(|| discover_unreal_engines().into_iter().next());
                let rep = check_character_toolchain(eng.as_deref());
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            CharacterSubcommand::Profiles { vram_mb } => {
                let vram = vram_mb.unwrap_or_else(|| {
                    inspect_system_hardware(None, None)
                        .map(|h| h.primary_gpu.dedicated_vram_mb)
                        .unwrap_or(4096)
                });
                let profiles = generate_character_profiles(vram);
                println!("{}", serde_json::to_string_pretty(&profiles)?);
            }
            CharacterSubcommand::Route { prompt } => {
                let route = route_character_prompt(&prompt);
                println!("{}", serde_json::to_string_pretty(&route)?);
            }
            CharacterSubcommand::LocomotionSelect {
                arch,
                dual_mandatory,
                experimental_lmm_opt_in,
            } => {
                let parsed = match arch.trim().to_ascii_lowercase().as_str() {
                    "jatra" | "project-jatra" => LocomotionArchitecture::ProjectJatraPoseSearch,
                    "gasp" | "gasp-refactored" => LocomotionArchitecture::GaspRefactoredOptional,
                    "lmm" | "learned-motion-matching" => {
                        LocomotionArchitecture::LearnedMotionMatchingExperimental
                    }
                    other => {
                        return Err(SdkError::InvalidIdentifier(format!(
                            "unknown locomotion architecture '{other}'"
                        )));
                    }
                };
                let sel =
                    validate_locomotion_selection(parsed, dual_mandatory, experimental_lmm_opt_in);
                println!("{}", serde_json::to_string_pretty(&sel)?);
                if !sel.allowed {
                    return Err(SdkError::Workflow(format!(
                        "locomotion selection blocked: {}",
                        sel.blockers.join("; ")
                    )));
                }
            }
            CharacterSubcommand::PhysicsCheck { spec, vram_mb } => {
                let raw = std::fs::read_to_string(&spec)?;
                let parsed: CharacterPhysicsContract =
                    serde_json::from_str(raw.trim_start_matches('\u{feff}'))?;
                let vram = vram_mb.unwrap_or(4096);
                let rep = validate_character_physics(&parsed, vram);
                println!("{}", serde_json::to_string_pretty(&rep)?);
                if !rep.valid {
                    return Err(SdkError::Workflow(format!(
                        "character physics validation failed: {}",
                        rep.errors.join("; ")
                    )));
                }
            }
            CharacterSubcommand::LipsyncAudit { input } => {
                let rep = audit_lipsync_json_file(&input)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
                if !rep.valid {
                    return Err(SdkError::Workflow(format!(
                        "lip-sync audit failed: {}",
                        rep.errors.join("; ")
                    )));
                }
            }
        },
        Commands::Native(args) => match args.action {
            NativeSubcommand::DiscoverEngine { engine } => {
                let eng = engine
                    .or_else(|| discover_unreal_engines().into_iter().next())
                    .ok_or_else(|| {
                        SdkError::IdentityMismatch("no Unreal Engine installation found".into())
                    })?;
                let rep = discover_engine_modules_and_plugins(&eng)?;
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            NativeSubcommand::MetahumanStack { engine, uproject } => {
                let eng = engine
                    .or_else(|| discover_unreal_engines().into_iter().next())
                    .ok_or_else(|| {
                        SdkError::IdentityMismatch("no Unreal Engine installation found".into())
                    })?;
                let stack = discover_metahuman_native_stack(&eng, uproject.as_deref());
                let ml_def = inspect_ml_deformer_workflow(&eng);
                println!(
                    "{}",
                    serde_json::to_string_pretty(&json!({
                        "metahuman_stack": stack,
                        "ml_deformer": ml_def,
                    }))?
                );
            }
            NativeSubcommand::ShaderCompiler => {
                let info = discover_dxc_compiler();
                println!("{}", serde_json::to_string_pretty(&info)?);
            }
            NativeSubcommand::ShaderValidate {
                source,
                profile,
                entry,
                spirv,
            } => {
                let req = ShaderValidationRequest {
                    hlsl_source: None,
                    source_path: Some(source.display().to_string()),
                    entry_point: entry,
                    profile,
                    include_dirs: vec![],
                    emit_spirv: spirv,
                    timeout_ms: 10_000,
                };
                let res = validate_hlsl_shader(&req)?;
                println!("{}", serde_json::to_string_pretty(&res)?);
                if !res.valid {
                    return Err(SdkError::Workflow(format!(
                        "shader validation failed: {}",
                        res.raw_compiler_stderr
                    )));
                }
            }
            NativeSubcommand::DiagnoseLog { log } => {
                let text = std::fs::read_to_string(&log)?;
                let rep = analyze_unreal_log(&text);
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            NativeSubcommand::ToolchainStatus { repo } => {
                let r = repo.unwrap_or_else(|| sdk_root.clone());
                let rep = probe_debugging_and_vcs_tools(&r);
                println!("{}", serde_json::to_string_pretty(&rep)?);
            }
            NativeSubcommand::Route { prompt } => {
                let reg = CapabilityRegistry::load_from_root(&sdk_root)?;
                let route = reg.route_native_engineering_prompt(&prompt);
                println!("{}", serde_json::to_string_pretty(&route)?);
            }
        },
    }
    Ok(())
}
