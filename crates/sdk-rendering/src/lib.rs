pub mod engineering;
pub mod shader;
pub mod simulation_budget;
pub use shader::*;

use chrono::{DateTime, Utc};
use sdk_assets::atomic_write_bytes;
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::Command;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum GpuVendor {
    Nvidia,
    Amd,
    Intel,
    Unknown,
}

#[derive(
    Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize, schemars::JsonSchema,
)]
#[serde(rename_all = "snake_case")]
pub enum UpscalingMethod {
    Native,
    Fxaa,
    Taa,
    Tsr,
    Dlss,
    Dlaa,
    Fsr,
    Xess,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RenderingProfileId {
    Eco,
    Performance,
    Balanced,
    Quality,
    Ultra,
    Cinematic,
    Adaptive,
    Custom,
}

impl RenderingProfileId {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Eco => "eco",
            Self::Performance => "performance",
            Self::Balanced => "balanced",
            Self::Quality => "quality",
            Self::Ultra => "ultra",
            Self::Cinematic => "cinematic",
            Self::Adaptive => "adaptive",
            Self::Custom => "custom",
        }
    }

    pub fn parse(raw: &str) -> SdkResult<Self> {
        match raw.trim().to_ascii_lowercase().as_str() {
            "eco" => Ok(Self::Eco),
            "performance" => Ok(Self::Performance),
            "balanced" => Ok(Self::Balanced),
            "quality" => Ok(Self::Quality),
            "ultra" => Ok(Self::Ultra),
            "cinematic" => Ok(Self::Cinematic),
            "adaptive" => Ok(Self::Adaptive),
            "custom" => Ok(Self::Custom),
            other => Err(SdkError::InvalidIdentifier(format!(
                "unknown rendering profile '{other}'"
            ))),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GpuDeviceInfo {
    pub name: String,
    pub vendor: GpuVendor,
    pub architecture: String,
    pub driver_version: String,
    pub dedicated_vram_mb: u64,
    pub shared_memory_mb: u64,
    pub free_vram_mb: Option<u64>,
    pub compute_capability: Option<String>,
    pub dx12_supported: bool,
    pub vulkan_supported: bool,
    pub shader_model: String,
    pub hardware_ray_tracing: bool,
    pub display_resolution: String,
    pub refresh_rate_hz: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CpuSystemInfo {
    pub cpu_name: String,
    pub physical_cores: u32,
    pub logical_processors: u32,
    pub system_ram_mb: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VendorPluginInventory {
    pub dlss_plugin: bool,
    pub dlss_fg_plugin: bool,
    pub reflex_plugin: bool,
    pub fsr_plugin: bool,
    pub xess_plugin: bool,
    pub niagara_plugin: bool,
    pub pcg_plugin: bool,
    pub geometry_scripting_plugin: bool,
    pub modeling_tools_plugin: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HardwareReport {
    pub generated_at: DateTime<Utc>,
    pub primary_gpu: GpuDeviceInfo,
    pub gpus: Vec<GpuDeviceInfo>,
    pub system: CpuSystemInfo,
    pub engine_version: Option<String>,
    pub plugins: VendorPluginInventory,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FeatureCompatibility {
    pub feature: String,
    pub hardware_supported: bool,
    pub plugin_installed: bool,
    pub usable: bool,
    pub reason: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CompatibilityMatrix {
    pub gpu_name: String,
    pub vram_mb: u64,
    pub features: Vec<FeatureCompatibility>,
    pub recommended_primary_upscaler: UpscalingMethod,
    pub fallback_upscaler: UpscalingMethod,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RenderingProfile {
    pub id: RenderingProfileId,
    pub objective: String,
    pub upscaler: UpscalingMethod,
    pub screen_percentage: u32,
    pub dynamic_resolution: bool,
    pub frame_generation: bool,
    pub texture_quality: u32,
    pub texture_pool_mb: u64,
    pub shadow_quality: u32,
    pub virtual_shadow_maps: bool,
    pub ambient_occlusion_levels: u32,
    pub contact_shadows: bool,
    pub volumetric_fog: bool,
    pub lumen_gi: bool,
    pub lumen_reflections: bool,
    pub lumen_hardware_rt: bool,
    pub nanite_enabled: bool,
    pub post_process_quality: u32,
    pub notes: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RenderingSelection {
    pub active_upscalers: Vec<UpscalingMethod>,
    pub frame_generation: bool,
    pub dlaa: bool,
    pub hardware_ray_tracing: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RenderingStatus {
    pub project_path: String,
    pub engine_version: Option<String>,
    pub rhi: String,
    pub lumen_gi_configured: bool,
    pub lumen_reflections_configured: bool,
    pub virtual_shadow_maps_configured: bool,
    pub static_lighting_allowed: bool,
    pub active_profile_hint: String,
    pub cvars: BTreeMap<String, String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RenderingApplyResult {
    pub applied: bool,
    pub profile: String,
    pub config_path: String,
    pub checkpoint_path: String,
    pub restart_required: bool,
    pub restart_reasons: Vec<String>,
    pub warnings: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct PerformanceSample {
    pub timestamp_s: f64,
    pub native_fps: f64,
    pub displayed_fps: f64,
    pub generated_fps: f64,
    pub gpu_frame_ms: f64,
    pub game_thread_ms: f64,
    pub render_thread_ms: f64,
    pub vram_used_mb: u64,
    pub vram_budget_mb: u64,
    pub draw_calls: Option<u32>,
    pub resolution: String,
    pub upscaler: UpscalingMethod,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum BottleneckKind {
    OnTarget,
    GpuBound,
    VramBound,
    CpuGameBound,
    CpuRenderBound,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PerformanceAnalysis {
    pub sample_count: usize,
    pub avg_native_fps: f64,
    pub avg_displayed_fps: f64,
    pub p1_low_native_fps: f64,
    pub avg_gpu_frame_ms: f64,
    pub avg_game_thread_ms: f64,
    pub avg_render_thread_ms: f64,
    pub peak_vram_used_mb: u64,
    pub vram_budget_mb: u64,
    pub bottleneck: BottleneckKind,
    pub meets_40fps_1080p_target: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AdaptiveTarget {
    pub target_fps: f64,
    pub hysteresis_deadband_fps: f64,
    pub min_screen_percentage: u32,
    pub max_vram_mb: u64,
    pub allow_frame_generation: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AdaptiveDecision {
    pub action: String,
    pub bottleneck: BottleneckKind,
    pub within_hysteresis: bool,
    pub updated_profile: RenderingProfile,
    pub restart_required: bool,
    pub rationale: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UpscalingBenchmarkRow {
    pub label: String,
    pub upscaler: UpscalingMethod,
    pub screen_percentage: u32,
    pub frame_generation: bool,
    pub avg_native_fps: f64,
    pub avg_displayed_fps: f64,
    pub p1_low_native_fps: f64,
    pub avg_gpu_ms: f64,
    pub peak_vram_mb: u64,
    pub native_fps_delta_pct: f64,
    pub notes: Vec<String>,
}

/// Discovers installed Unreal Engine 5.x installations on Windows without hardcoded paths.
pub fn discover_unreal_engines() -> Vec<PathBuf> {
    let mut candidates = Vec::new();
    if let Ok(env_root) = std::env::var("UE_ENGINE_ROOT") {
        let p = PathBuf::from(env_root);
        if p.join("Engine/Build/Build.version").is_file() {
            candidates.push(p);
        }
    }

    // Query HKCU\Software\Epic Games\Unreal Engine\Builds via reg.exe (read-only)
    if let Ok(out) = Command::new("reg")
        .args(["query", r"HKCU\Software\Epic Games\Unreal Engine\Builds"])
        .output()
        && out.status.success()
    {
        for line in String::from_utf8_lossy(&out.stdout).lines() {
            if let Some(idx) = line.find("REG_SZ") {
                let raw_path = line[idx + 6..].trim();
                let p = PathBuf::from(raw_path);
                if p.join("Engine/Build/Build.version").is_file() && !candidates.contains(&p) {
                    candidates.push(p);
                }
            }
        }
    }

    // Standard drives
    for base in [
        r"C:\Program Files\Epic Games",
        r"D:\Program Files\Epic Games",
        r"D:",
        r"C:",
    ] {
        if let Ok(entries) = std::fs::read_dir(base) {
            for entry in entries.flatten() {
                let p = entry.path();
                if p.join("Engine/Build/Build.version").is_file() && !candidates.contains(&p) {
                    candidates.push(p);
                }
            }
        }
    }
    candidates
}

fn infer_vendor(name: &str) -> GpuVendor {
    let low = name.to_ascii_lowercase();
    if low.contains("nvidia")
        || low.contains("geforce")
        || low.contains("rtx")
        || low.contains("gtx")
    {
        GpuVendor::Nvidia
    } else if low.contains("amd") || low.contains("radeon") {
        GpuVendor::Amd
    } else if low.contains("intel") || low.contains("arc") || low.contains("uhd") {
        GpuVendor::Intel
    } else {
        GpuVendor::Unknown
    }
}

fn infer_nvidia_arch(name: &str, compute_cap: Option<&str>) -> (String, bool) {
    let low = name.to_ascii_lowercase();
    if let Some(cc) = compute_cap {
        let trimmed = cc.trim();
        if trimmed.starts_with("10.") || trimmed.starts_with("12.") {
            return ("Blackwell".into(), true);
        }
        if trimmed == "8.9" {
            return ("Ada Lovelace".into(), true);
        }
        if trimmed.starts_with("8.") {
            return ("Ampere".into(), true);
        }
        if trimmed == "7.5" {
            return ("Turing".into(), low.contains("rtx"));
        }
    }
    if low.contains("rtx 50") {
        ("Blackwell".into(), true)
    } else if low.contains("rtx 40") {
        ("Ada Lovelace".into(), true)
    } else if low.contains("rtx 30") || low.contains("rtx 2050") {
        // RTX 2050 Mobile is GA107 Ampere (compute_cap 8.6)
        ("Ampere".into(), true)
    } else if low.contains("rtx 20") {
        ("Turing".into(), true)
    } else {
        ("Unknown".into(), false)
    }
}

fn parse_compute_cap_tuple(cc: Option<&str>) -> Option<(u32, u32)> {
    let s = cc?.trim();
    let (maj, min) = s.split_once('.')?;
    Some((maj.parse().ok()?, min.parse().ok()?))
}

fn query_nvidia_smi() -> BTreeMap<String, (String, u64, u64, String)> {
    let mut map = BTreeMap::new();
    if let Ok(out) = Command::new("nvidia-smi")
        .args([
            "--query-gpu=name,driver_version,memory.total,memory.free,compute_cap",
            "--format=csv,noheader,nounits",
        ])
        .output()
        && out.status.success()
    {
        for line in String::from_utf8_lossy(&out.stdout).lines() {
            let parts: Vec<&str> = line.split(',').map(str::trim).collect();
            if parts.len() >= 5 {
                let name = parts[0].to_ascii_lowercase();
                let driver = parts[1].to_string();
                let total_mb = parts[2].parse::<u64>().unwrap_or(0);
                let free_mb = parts[3].parse::<u64>().unwrap_or(0);
                let cc = parts[4].to_string();
                map.insert(name, (driver, total_mb, free_mb, cc));
            }
        }
    }
    map
}

fn scan_plugins(engine_root: Option<&Path>, project_root: Option<&Path>) -> VendorPluginInventory {
    let mut inv = VendorPluginInventory {
        dlss_plugin: false,
        dlss_fg_plugin: false,
        reflex_plugin: false,
        fsr_plugin: false,
        xess_plugin: false,
        niagara_plugin: false,
        pcg_plugin: false,
        geometry_scripting_plugin: false,
        modeling_tools_plugin: false,
    };

    let mut roots = Vec::new();
    if let Some(eng) = engine_root {
        roots.push(eng.join("Engine/Plugins"));
    }
    if let Some(proj) = project_root {
        roots.push(proj.join("Plugins"));
    }

    fn walk(dir: &Path, depth: usize, inv: &mut VendorPluginInventory) {
        if depth > 4 {
            return;
        }
        let Ok(entries) = std::fs::read_dir(dir) else {
            return;
        };
        for entry in entries.flatten() {
            let p = entry.path();
            if p.is_dir() {
                walk(&p, depth + 1, inv);
            } else if p.extension().and_then(|e| e.to_str()) == Some("uplugin") {
                let name = p
                    .file_stem()
                    .and_then(|s| s.to_str())
                    .unwrap_or("")
                    .to_ascii_lowercase();
                if name.contains("dlss") {
                    inv.dlss_plugin = true;
                    if name.contains("streamline") || name.contains("fg") {
                        inv.dlss_fg_plugin = true;
                    }
                }
                if name.contains("reflex") || name.contains("streamline") {
                    inv.reflex_plugin = true;
                }
                if name.contains("fsr") {
                    inv.fsr_plugin = true;
                }
                if name.contains("xess") {
                    inv.xess_plugin = true;
                }
                if name == "niagara" {
                    inv.niagara_plugin = true;
                }
                if name == "pcg" {
                    inv.pcg_plugin = true;
                }
                if name == "geometryscripting" {
                    inv.geometry_scripting_plugin = true;
                }
                if name == "modelingtoolseditormode" || name == "meshmodelingtoolset" {
                    inv.modeling_tools_plugin = true;
                }
            }
        }
    }

    for r in roots {
        if r.is_dir() {
            walk(&r, 0, &mut inv);
        }
    }
    inv
}

/// Inspects host GPU, CPU, RAM, display, and UE vendor/procedural plugins using native Windows APIs.
pub fn inspect_system_hardware(
    engine_root: Option<&Path>,
    project_root: Option<&Path>,
) -> SdkResult<HardwareReport> {
    let ps_script = r#"
$gpus = @(Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, AdapterRAM, VideoModeDescription, CurrentRefreshRate)
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name, NumberOfCores, NumberOfLogicalProcessors
$cs = Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
[PSCustomObject]@{ gpus=$gpus; cpu=$cpu; ram=$cs.TotalPhysicalMemory } | ConvertTo-Json -Depth 4 -Compress
"#;
    let out = Command::new("powershell")
        .args(["-NoProfile", "-NonInteractive", "-Command", ps_script])
        .output()?;
    if !out.status.success() {
        return Err(SdkError::Workflow(format!(
            "failed to query Windows hardware via CIM: {}",
            String::from_utf8_lossy(&out.stderr)
        )));
    }
    let val: serde_json::Value = serde_json::from_slice(&out.stdout)?;
    let nv_map = query_nvidia_smi();

    let mut gpus = Vec::new();
    if let Some(arr) = val["gpus"].as_array() {
        for g in arr {
            let name = g["Name"].as_str().unwrap_or("Unknown GPU").to_string();
            let vendor = infer_vendor(&name);
            let mut driver = g["DriverVersion"].as_str().unwrap_or("").to_string();
            let adapter_mb = g["AdapterRAM"].as_u64().unwrap_or(0) / (1024 * 1024);
            let mut vram_mb = adapter_mb;
            let mut free_mb = None;
            let mut compute_cap = None;
            if let Some((nv_drv, nv_total, nv_free, cc)) = nv_map.get(&name.to_ascii_lowercase()) {
                driver = format!("{driver} (NVIDIA {nv_drv})").trim().to_string();
                vram_mb = (*nv_total).max(adapter_mb);
                free_mb = Some(*nv_free);
                compute_cap = Some(cc.clone());
            }
            let (arch, rt) = match vendor {
                GpuVendor::Nvidia => infer_nvidia_arch(&name, compute_cap.as_deref()),
                GpuVendor::Amd => (
                    "RDNA".into(),
                    name.to_ascii_lowercase().contains("rx 6")
                        || name.to_ascii_lowercase().contains("rx 7"),
                ),
                GpuVendor::Intel => (
                    if name.to_ascii_lowercase().contains("arc") {
                        "Xe-HPG".into()
                    } else {
                        "Intel UHD Integrated".into()
                    },
                    name.to_ascii_lowercase().contains("arc"),
                ),
                GpuVendor::Unknown => ("Unknown".into(), false),
            };
            let mode = g["VideoModeDescription"].as_str().unwrap_or("1920 x 1080");
            let res = mode
                .split('x')
                .take(2)
                .collect::<Vec<_>>()
                .join("x")
                .replace(' ', "");
            let refresh = g["CurrentRefreshRate"].as_u64().unwrap_or(60) as u32;
            gpus.push(GpuDeviceInfo {
                name,
                vendor,
                architecture: arch,
                driver_version: driver,
                dedicated_vram_mb: vram_mb,
                shared_memory_mb: 0,
                free_vram_mb: free_mb,
                compute_capability: compute_cap,
                dx12_supported: true,
                vulkan_supported: vendor != GpuVendor::Unknown,
                shader_model: "SM6".into(),
                hardware_ray_tracing: rt,
                display_resolution: if res.is_empty() {
                    "1920x1080".into()
                } else {
                    res
                },
                refresh_rate_hz: refresh,
            });
        }
    }

    if gpus.is_empty() {
        return Err(SdkError::Workflow("no GPU devices reported by OS".into()));
    }

    // Prefer discrete GPU (NVIDIA/AMD/Arc) with highest VRAM as primary
    let primary_gpu = gpus
        .iter()
        .max_by_key(|g| {
            let discrete_bonus = match g.vendor {
                GpuVendor::Nvidia => 100_000,
                GpuVendor::Amd => 90_000,
                GpuVendor::Intel if g.architecture.contains("Xe") => 80_000,
                _ => 0,
            };
            discrete_bonus + g.dedicated_vram_mb
        })
        .cloned()
        .unwrap();

    let cpu_name = val["cpu"]["Name"]
        .as_str()
        .unwrap_or("Unknown CPU")
        .trim()
        .to_string();
    let physical_cores = val["cpu"]["NumberOfCores"].as_u64().unwrap_or(1) as u32;
    let logical_processors = val["cpu"]["NumberOfLogicalProcessors"]
        .as_u64()
        .unwrap_or(1) as u32;
    let system_ram_mb = val["ram"].as_u64().unwrap_or(0) / (1024 * 1024);

    let resolved_engine = engine_root
        .map(Path::to_path_buf)
        .or_else(|| discover_unreal_engines().into_iter().next());
    let engine_version = resolved_engine.as_ref().and_then(|eng| {
        let bv = eng.join("Engine/Build/Build.version");
        let raw = std::fs::read_to_string(bv).ok()?;
        let v: serde_json::Value = serde_json::from_str(raw.trim_start_matches('\u{feff}')).ok()?;
        Some(format!(
            "{}.{}.{}",
            v["MajorVersion"].as_u64()?,
            v["MinorVersion"].as_u64()?,
            v["PatchVersion"].as_u64()?
        ))
    });

    let plugins = scan_plugins(resolved_engine.as_deref(), project_root);

    Ok(HardwareReport {
        generated_at: Utc::now(),
        primary_gpu,
        gpus,
        system: CpuSystemInfo {
            cpu_name,
            physical_cores,
            logical_processors,
            system_ram_mb,
        },
        engine_version,
        plugins,
    })
}

/// Resolves exact hardware + plugin compatibility without inferring unsupported features from brand names.
pub fn resolve_gpu_compatibility(report: &HardwareReport) -> CompatibilityMatrix {
    let gpu = &report.primary_gpu;
    let p = &report.plugins;
    let cc = parse_compute_cap_tuple(gpu.compute_capability.as_deref());
    let is_nvidia_rtx = gpu.vendor == GpuVendor::Nvidia && gpu.hardware_ray_tracing;
    let is_ada_or_newer = is_nvidia_rtx && cc.is_some_and(|(maj, min)| (maj, min) >= (8, 9));
    let is_blackwell_or_newer = is_nvidia_rtx && cc.is_some_and(|(maj, _)| maj >= 10);

    let features = vec![
        FeatureCompatibility {
            feature: "Unreal TSR (Temporal Super Resolution)".into(),
            hardware_supported: gpu.dx12_supported,
            plugin_installed: true,
            usable: gpu.dx12_supported,
            reason: "Built-in UE 5.8 SM6 temporal upscaler; always available on DX12 SM6 GPUs."
                .into(),
        },
        FeatureCompatibility {
            feature: "Unreal TAA / FXAA / Native".into(),
            hardware_supported: true,
            plugin_installed: true,
            usable: true,
            reason: "Native Unreal Engine anti-aliasing and 100% render scale fallback.".into(),
        },
        FeatureCompatibility {
            feature: "NVIDIA DLSS Super Resolution & DLAA".into(),
            hardware_supported: is_nvidia_rtx,
            plugin_installed: p.dlss_plugin,
            usable: is_nvidia_rtx && p.dlss_plugin,
            reason: if !is_nvidia_rtx {
                "Requires NVIDIA RTX GPU with Tensor cores.".into()
            } else if !p.dlss_plugin {
                "Hardware supports DLSS SR/DLAA (note: DLAA improves AA quality, not FPS), but NVIDIA DLSS UE plugin is not installed.".into()
            } else {
                "Hardware and NVIDIA DLSS UE plugin verified.".into()
            },
        },
        FeatureCompatibility {
            feature: "NVIDIA DLSS Frame Generation".into(),
            hardware_supported: is_ada_or_newer,
            plugin_installed: p.dlss_fg_plugin,
            usable: is_ada_or_newer && p.dlss_fg_plugin,
            reason: if !is_ada_or_newer {
                format!(
                    "Unsupported on {} ({}, compute cap {:?}): requires RTX 40-series Ada Lovelace (compute cap >= 8.9) or newer.",
                    gpu.name, gpu.architecture, gpu.compute_capability
                )
            } else if !p.dlss_fg_plugin {
                "Hardware supports DLSS FG, but Streamline/DLSS FG UE plugin is not installed."
                    .into()
            } else {
                "Hardware and DLSS Frame Generation plugin verified.".into()
            },
        },
        FeatureCompatibility {
            feature: "NVIDIA DLSS Multi Frame Generation".into(),
            hardware_supported: is_blackwell_or_newer,
            plugin_installed: p.dlss_fg_plugin,
            usable: is_blackwell_or_newer && p.dlss_fg_plugin,
            reason: if !is_blackwell_or_newer {
                format!(
                    "Unsupported on {} ({}): requires RTX 50-series Blackwell (compute cap >= 10.0).",
                    gpu.name, gpu.architecture
                )
            } else if !p.dlss_fg_plugin {
                "Hardware supports MFG, but Streamline/DLSS MFG UE plugin is not installed.".into()
            } else {
                "Hardware and DLSS Multi Frame Generation verified.".into()
            },
        },
        FeatureCompatibility {
            feature: "NVIDIA Reflex Low Latency".into(),
            hardware_supported: gpu.vendor == GpuVendor::Nvidia,
            plugin_installed: p.reflex_plugin,
            usable: gpu.vendor == GpuVendor::Nvidia && p.reflex_plugin,
            reason: if p.reflex_plugin {
                "NVIDIA Reflex UE plugin installed.".into()
            } else {
                "NVIDIA GPU detected, but NVIDIA Reflex UE plugin is not installed.".into()
            },
        },
        FeatureCompatibility {
            feature: "AMD FSR Temporal/Spatial Upscaling".into(),
            hardware_supported: gpu.dx12_supported,
            plugin_installed: p.fsr_plugin,
            usable: gpu.dx12_supported && p.fsr_plugin,
            reason: if p.fsr_plugin {
                "AMD FSR UE plugin installed.".into()
            } else {
                "Cross-vendor SM6 hardware capable, but AMD FSR UE plugin is not installed.".into()
            },
        },
        FeatureCompatibility {
            feature: "Intel XeSS".into(),
            hardware_supported: gpu.dx12_supported,
            plugin_installed: p.xess_plugin,
            usable: gpu.dx12_supported && p.xess_plugin,
            reason: if p.xess_plugin {
                "Intel XeSS UE plugin installed.".into()
            } else {
                "SM6 hardware capable, but Intel XeSS UE plugin is not installed.".into()
            },
        },
        FeatureCompatibility {
            feature: "Hardware Ray Tracing (Lumen HWRT)".into(),
            hardware_supported: gpu.hardware_ray_tracing && gpu.dedicated_vram_mb >= 6144,
            plugin_installed: true,
            usable: gpu.hardware_ray_tracing && gpu.dedicated_vram_mb >= 6144,
            reason: if gpu.hardware_ray_tracing && gpu.dedicated_vram_mb < 6144 {
                format!(
                    "{} has RT cores, but {} MB VRAM is below 6 GB HWRT budget; prefer Lumen Software Ray Tracing for stable FPS.",
                    gpu.name, gpu.dedicated_vram_mb
                )
            } else if gpu.hardware_ray_tracing {
                "RT cores and >= 6 GB VRAM available for Lumen HWRT.".into()
            } else {
                "GPU lacks dedicated hardware ray tracing acceleration.".into()
            },
        },
    ];

    let recommended = if is_nvidia_rtx && p.dlss_plugin {
        UpscalingMethod::Dlss
    } else if p.fsr_plugin {
        UpscalingMethod::Fsr
    } else if p.xess_plugin {
        UpscalingMethod::Xess
    } else {
        UpscalingMethod::Tsr
    };

    CompatibilityMatrix {
        gpu_name: gpu.name.clone(),
        vram_mb: gpu.dedicated_vram_mb,
        features,
        recommended_primary_upscaler: recommended,
        fallback_upscaler: UpscalingMethod::Tsr,
    }
}

/// Validates that only one primary upscaling/AA pipeline is active and FG/DLAA constraints hold.
pub fn validate_rendering_selection(
    sel: &RenderingSelection,
    compat: &CompatibilityMatrix,
) -> SdkResult<()> {
    if sel.active_upscalers.len() > 1 {
        return Err(SdkError::Workflow(format!(
            "mutually exclusive upscalers cannot be active simultaneously: {:?}",
            sel.active_upscalers
        )));
    }
    if let Some(primary) = sel.active_upscalers.first() {
        match primary {
            UpscalingMethod::Dlss | UpscalingMethod::Dlaa => {
                let ok = compat
                    .features
                    .iter()
                    .find(|f| f.feature.contains("DLSS Super Resolution"))
                    .is_some_and(|f| f.usable);
                if !ok {
                    return Err(SdkError::CapabilityBlocked(
                        "DLSS/DLAA is unavailable on this hardware/plugin configuration".into(),
                    ));
                }
            }
            UpscalingMethod::Fsr => {
                let ok = compat
                    .features
                    .iter()
                    .find(|f| f.feature.contains("AMD FSR"))
                    .is_some_and(|f| f.usable);
                if !ok {
                    return Err(SdkError::CapabilityBlocked(
                        "AMD FSR plugin is not installed".into(),
                    ));
                }
            }
            UpscalingMethod::Xess => {
                let ok = compat
                    .features
                    .iter()
                    .find(|f| f.feature.contains("Intel XeSS"))
                    .is_some_and(|f| f.usable);
                if !ok {
                    return Err(SdkError::CapabilityBlocked(
                        "Intel XeSS plugin is not installed".into(),
                    ));
                }
            }
            _ => {}
        }
    }
    if sel.frame_generation {
        let fg_ok = compat
            .features
            .iter()
            .find(|f| f.feature == "NVIDIA DLSS Frame Generation")
            .is_some_and(|f| f.usable);
        if !fg_ok {
            return Err(SdkError::CapabilityBlocked(
                "Frame Generation is unsupported on this GPU or missing plugin".into(),
            ));
        }
    }
    Ok(())
}

/// Generates all 8 hardware-aware rendering profiles tailored to detected VRAM and GPU features.
pub fn generate_rendering_profiles(report: &HardwareReport) -> Vec<RenderingProfile> {
    let compat = resolve_gpu_compatibility(report);
    let vram = report.primary_gpu.dedicated_vram_mb;
    let low_vram = vram <= 4096;
    let pool_eco = if low_vram { 800 } else { 1200 };
    let pool_bal = if low_vram { 1250 } else { 2400 };
    let pool_qual = if low_vram { 1500 } else { 3200 };
    let pool_ultra = if low_vram { 1750 } else { 4096 };
    let upscaler = compat.recommended_primary_upscaler;
    let hwrt_ok = compat
        .features
        .iter()
        .find(|f| f.feature.contains("Hardware Ray Tracing"))
        .is_some_and(|f| f.usable);

    vec![
        RenderingProfile {
            id: RenderingProfileId::Eco,
            objective: "Minimum GPU/VRAM consumption and thermal footprint".into(),
            upscaler: UpscalingMethod::Fxaa,
            screen_percentage: 70,
            dynamic_resolution: true,
            frame_generation: false,
            texture_quality: 1,
            texture_pool_mb: pool_eco,
            shadow_quality: 1,
            virtual_shadow_maps: false,
            ambient_occlusion_levels: 1,
            contact_shadows: false,
            volumetric_fog: false,
            lumen_gi: false,
            lumen_reflections: false,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 1,
            notes: vec!["Disables Lumen GI & volumetric fog for lowest power/VRAM.".into()],
        },
        RenderingProfile {
            id: RenderingProfileId::Performance,
            objective: "Maximum practical native FPS (>= 60 FPS target at 1080p)".into(),
            upscaler: UpscalingMethod::Taa,
            screen_percentage: 75,
            dynamic_resolution: true,
            frame_generation: false,
            texture_quality: 2,
            texture_pool_mb: pool_bal,
            shadow_quality: 2,
            virtual_shadow_maps: false,
            ambient_occlusion_levels: 1,
            contact_shadows: true,
            volumetric_fog: false,
            lumen_gi: true,
            lumen_reflections: false,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 1,
            notes: vec![
                "Uses SSR fallback reflections and fast shadow maps to maximize native FPS.".into(),
            ],
        },
        RenderingProfile {
            id: RenderingProfileId::Balanced,
            objective: "Balanced visual fidelity and >= 40+ native FPS on 4 GB+ GPUs".into(),
            upscaler,
            screen_percentage: if low_vram { 77 } else { 85 },
            dynamic_resolution: false,
            frame_generation: false,
            texture_quality: 2,
            texture_pool_mb: pool_bal,
            shadow_quality: 2,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 2,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 2,
            notes: vec![format!(
                "Tuned for {vram} MB VRAM with Lumen Software RT and VSM."
            )],
        },
        RenderingProfile {
            id: RenderingProfileId::Quality,
            objective: "Detailed environments and crisp temporal reconstruction".into(),
            upscaler,
            screen_percentage: if low_vram { 85 } else { 100 },
            dynamic_resolution: false,
            frame_generation: false,
            texture_quality: if low_vram { 2 } else { 3 },
            texture_pool_mb: pool_qual,
            shadow_quality: 3,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 2,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 2,
            notes: vec![
                "Caps texture pool on <=4 GB VRAM GPUs to prevent streaming thrash.".into(),
            ],
        },
        RenderingProfile {
            id: RenderingProfileId::Ultra,
            objective: "High visual fidelity on capable hardware".into(),
            upscaler,
            screen_percentage: 100,
            dynamic_resolution: false,
            frame_generation: false,
            texture_quality: 3,
            texture_pool_mb: pool_ultra,
            shadow_quality: 3,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 3,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: hwrt_ok,
            nanite_enabled: true,
            post_process_quality: 3,
            notes: vec![if hwrt_ok {
                "Enables Lumen Hardware Ray Tracing.".into()
            } else {
                "HWRT disabled automatically due to < 6 GB VRAM or missing RT support.".into()
            }],
        },
        RenderingProfile {
            id: RenderingProfileId::Cinematic,
            objective: "Maximum presentation quality for still captures and offline sequences"
                .into(),
            upscaler: UpscalingMethod::Tsr,
            screen_percentage: 100,
            dynamic_resolution: false,
            frame_generation: false,
            texture_quality: 3,
            texture_pool_mb: pool_ultra,
            shadow_quality: 3,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 3,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: hwrt_ok,
            nanite_enabled: true,
            post_process_quality: 3,
            notes: vec!["Not intended for real-time 60 FPS gameplay on mid/entry GPUs.".into()],
        },
        RenderingProfile {
            id: RenderingProfileId::Adaptive,
            objective: "Dynamic hardware-aware optimization with hysteresis guard".into(),
            upscaler,
            screen_percentage: 80,
            dynamic_resolution: true,
            frame_generation: false,
            texture_quality: 2,
            texture_pool_mb: pool_bal,
            shadow_quality: 2,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 2,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 2,
            notes: vec!["Adjusts screen percentage and pass costs around target FPS.".into()],
        },
        RenderingProfile {
            id: RenderingProfileId::Custom,
            objective: "User-defined rendering configuration validated by SDK rules".into(),
            upscaler,
            screen_percentage: 85,
            dynamic_resolution: false,
            frame_generation: false,
            texture_quality: 2,
            texture_pool_mb: pool_bal,
            shadow_quality: 2,
            virtual_shadow_maps: true,
            ambient_occlusion_levels: 2,
            contact_shadows: true,
            volumetric_fog: true,
            lumen_gi: true,
            lumen_reflections: true,
            lumen_hardware_rt: false,
            nanite_enabled: true,
            post_process_quality: 2,
            notes: vec!["Baseline template for user overrides.".into()],
        },
    ]
}

/// Reads current rendering configuration from `Config/DefaultEngine.ini`.
pub fn read_rendering_status(
    uproject_path: &Path,
    engine_root: Option<&Path>,
) -> SdkResult<RenderingStatus> {
    let proj_dir = uproject_path
        .parent()
        .ok_or_else(|| SdkError::PathViolation("invalid .uproject path".into()))?;
    let ini_path = proj_dir.join("Config/DefaultEngine.ini");
    let raw = if ini_path.is_file() {
        std::fs::read_to_string(&ini_path)?
    } else {
        String::new()
    };

    let mut cvars = BTreeMap::new();
    for line in raw.lines() {
        let trimmed = line.trim();
        if let Some((k, v)) = trimmed.split_once('=') {
            let key = k.trim();
            if key.starts_with("r.") || key == "DefaultGraphicsRHI" {
                cvars.insert(key.to_string(), v.trim().to_string());
            }
        }
    }

    let rhi = cvars
        .get("DefaultGraphicsRHI")
        .cloned()
        .unwrap_or_else(|| "Default".into());
    let lumen_gi = cvars
        .get("r.DynamicGlobalIlluminationMethod")
        .is_some_and(|v| v == "1");
    let lumen_refl = cvars.get("r.ReflectionMethod").is_some_and(|v| v == "1");
    let vsm = cvars
        .get("r.Shadow.Virtual.Enable")
        .is_some_and(|v| v == "1");
    let static_allowed = cvars
        .get("r.AllowStaticLighting")
        .is_none_or(|v| !v.eq_ignore_ascii_case("false"));

    let engine_version = engine_root.and_then(|eng| {
        let bv = eng.join("Engine/Build/Build.version");
        let raw = std::fs::read_to_string(bv).ok()?;
        let v: serde_json::Value = serde_json::from_str(raw.trim_start_matches('\u{feff}')).ok()?;
        Some(format!(
            "{}.{}.{}",
            v["MajorVersion"].as_u64()?,
            v["MinorVersion"].as_u64()?,
            v["PatchVersion"].as_u64()?
        ))
    });

    Ok(RenderingStatus {
        project_path: uproject_path.display().to_string(),
        engine_version,
        rhi,
        lumen_gi_configured: lumen_gi,
        lumen_reflections_configured: lumen_refl,
        virtual_shadow_maps_configured: vsm,
        static_lighting_allowed: static_allowed,
        active_profile_hint: cvars
            .get("r.SDK.Profile")
            .cloned()
            .unwrap_or_else(|| "default".into()),
        cvars,
    })
}

fn rendering_checkpoint_path(uproject_path: &Path) -> SdkResult<PathBuf> {
    let proj_dir = uproject_path
        .parent()
        .ok_or_else(|| SdkError::PathViolation("invalid .uproject path".into()))?;
    Ok(proj_dir.join("Saved/SDKRenderingCheckpoint/DefaultEngine.ini.bak"))
}

/// Applies a validated rendering profile to `Config/DefaultEngine.ini` behind explicit approval and checkpointing.
pub fn apply_rendering_profile_guarded(
    uproject_path: &Path,
    profile: &RenderingProfile,
    compat: &CompatibilityMatrix,
    operator_approved: bool,
) -> SdkResult<RenderingApplyResult> {
    if !operator_approved {
        return Err(SdkError::ApprovalRequired(format!(
            "rendering profile apply '{}'",
            profile.id.as_str()
        )));
    }
    let selection = RenderingSelection {
        active_upscalers: vec![profile.upscaler],
        frame_generation: profile.frame_generation,
        dlaa: profile.upscaler == UpscalingMethod::Dlaa,
        hardware_ray_tracing: profile.lumen_hardware_rt,
    };
    validate_rendering_selection(&selection, compat)?;

    let proj_dir = uproject_path
        .parent()
        .ok_or_else(|| SdkError::PathViolation("invalid .uproject path".into()))?;
    let ini_path = proj_dir.join("Config/DefaultEngine.ini");
    let current = if ini_path.is_file() {
        std::fs::read_to_string(&ini_path)?
    } else {
        String::new()
    };

    let ckpt = rendering_checkpoint_path(uproject_path)?;
    atomic_write_bytes(&ckpt, current.as_bytes())?;

    let aa_method = match profile.upscaler {
        UpscalingMethod::Native => "0",
        UpscalingMethod::Fxaa => "1",
        UpscalingMethod::Taa => "2",
        UpscalingMethod::Tsr => "4",
        _ => "4",
    };

    let mut restart_reasons = Vec::new();
    let vsm_target = if profile.virtual_shadow_maps {
        "1"
    } else {
        "0"
    };
    if current.contains("r.Shadow.Virtual.Enable=")
        && !current.contains(&format!("r.Shadow.Virtual.Enable={vsm_target}"))
    {
        restart_reasons
            .push("Virtual Shadow Map setting change may require editor/game restart.".into());
    }

    let marker_begin = "; === BEGIN SDK V2.2 RENDERING PROFILE ===";
    let marker_end = "; === END SDK V2.2 RENDERING PROFILE ===";
    let cleaned = if let (Some(a), Some(b)) = (current.find(marker_begin), current.find(marker_end))
    {
        let before = current[..a].trim_end();
        let after = current[b + marker_end.len()..].trim_start();
        if after.is_empty() {
            before.to_string()
        } else {
            format!("{before}\n{after}")
        }
    } else {
        current.trim_end().to_string()
    };

    let block = format!(
        "\n{marker_begin}\n[/Script/Engine.RendererSettings]\n\
         r.SDK.Profile={}\n\
         r.AntiAliasingMethod={aa_method}\n\
         r.ScreenPercentage={}\n\
         r.DynamicRes.OperationMode={}\n\
         r.Streaming.PoolSize={}\n\
         r.Shadow.Virtual.Enable={vsm_target}\n\
         r.AmbientOcclusionLevels={}\n\
         r.VolumetricFog={}\n\
         r.DynamicGlobalIlluminationMethod={}\n\
         r.ReflectionMethod={}\n\
         r.Lumen.HardwareRayTracing={}\n\
         {marker_end}\n",
        profile.id.as_str(),
        profile.screen_percentage,
        if profile.dynamic_resolution { 1 } else { 0 },
        profile.texture_pool_mb,
        profile.ambient_occlusion_levels,
        if profile.volumetric_fog { 1 } else { 0 },
        if profile.lumen_gi { 1 } else { 0 },
        if profile.lumen_reflections { 1 } else { 0 },
        if profile.lumen_hardware_rt { 1 } else { 0 },
    );

    let updated = format!("{cleaned}\n{block}");
    atomic_write_bytes(&ini_path, updated.as_bytes())?;

    Ok(RenderingApplyResult {
        applied: true,
        profile: profile.id.as_str().into(),
        config_path: ini_path.display().to_string(),
        checkpoint_path: ckpt.display().to_string(),
        restart_required: !restart_reasons.is_empty(),
        restart_reasons,
        warnings: profile.notes.clone(),
    })
}

/// Restores `Config/DefaultEngine.ini` from the saved rendering checkpoint.
pub fn rollback_rendering_config(uproject_path: &Path) -> SdkResult<String> {
    let ckpt = rendering_checkpoint_path(uproject_path)?;
    if !ckpt.is_file() {
        return Err(SdkError::Workflow(format!(
            "no rendering checkpoint found at {}",
            ckpt.display()
        )));
    }
    let proj_dir = uproject_path
        .parent()
        .ok_or_else(|| SdkError::PathViolation("invalid .uproject path".into()))?;
    let ini_path = proj_dir.join("Config/DefaultEngine.ini");
    let bytes = std::fs::read(&ckpt)?;
    atomic_write_bytes(&ini_path, &bytes)?;
    Ok(ini_path.display().to_string())
}

/// Analyzes real GPU/thread/FPS performance samples without equating FG with native throughput.
pub fn analyze_performance_samples(
    samples: &[PerformanceSample],
) -> SdkResult<PerformanceAnalysis> {
    if samples.is_empty() {
        return Err(SdkError::Workflow("no performance samples provided".into()));
    }
    let n = samples.len() as f64;
    let avg_native_fps = samples.iter().map(|s| s.native_fps).sum::<f64>() / n;
    let avg_displayed_fps = samples.iter().map(|s| s.displayed_fps).sum::<f64>() / n;
    let avg_gpu_frame_ms = samples.iter().map(|s| s.gpu_frame_ms).sum::<f64>() / n;
    let avg_game_thread_ms = samples.iter().map(|s| s.game_thread_ms).sum::<f64>() / n;
    let avg_render_thread_ms = samples.iter().map(|s| s.render_thread_ms).sum::<f64>() / n;

    let mut sorted_native: Vec<f64> = samples.iter().map(|s| s.native_fps).collect();
    sorted_native.sort_by(f64::total_cmp);
    let p1_idx = ((sorted_native.len() as f64) * 0.01).floor() as usize;
    let p1_low_native_fps = sorted_native[p1_idx.min(sorted_native.len() - 1)];

    let peak_vram_used_mb = samples.iter().map(|s| s.vram_used_mb).max().unwrap_or(0);
    let vram_budget_mb = samples
        .iter()
        .map(|s| s.vram_budget_mb)
        .filter(|b| *b > 0)
        .min()
        .unwrap_or(4096);

    let bottleneck = if peak_vram_used_mb > (vram_budget_mb * 92) / 100 {
        BottleneckKind::VramBound
    } else if avg_gpu_frame_ms >= avg_game_thread_ms && avg_gpu_frame_ms >= avg_render_thread_ms {
        if avg_native_fps < 40.0 {
            BottleneckKind::GpuBound
        } else {
            BottleneckKind::OnTarget
        }
    } else if avg_render_thread_ms > avg_game_thread_ms && avg_native_fps < 40.0 {
        BottleneckKind::CpuRenderBound
    } else if avg_native_fps < 40.0 {
        BottleneckKind::CpuGameBound
    } else {
        BottleneckKind::OnTarget
    };

    let is_1080p_or_higher = samples.iter().any(|s| {
        s.resolution.contains("1920")
            || s.resolution.contains("2560")
            || s.resolution.contains("3840")
    });

    Ok(PerformanceAnalysis {
        sample_count: samples.len(),
        avg_native_fps,
        avg_displayed_fps,
        p1_low_native_fps,
        avg_gpu_frame_ms,
        avg_game_thread_ms,
        avg_render_thread_ms,
        peak_vram_used_mb,
        vram_budget_mb,
        bottleneck,
        meets_40fps_1080p_target: avg_native_fps >= 40.0 && is_1080p_or_higher,
    })
}

/// Applies hysteresis-guarded adaptive tuning steps based on the measured bottleneck.
pub fn plan_adaptive_adjustment(
    current: &RenderingProfile,
    analysis: &PerformanceAnalysis,
    target: &AdaptiveTarget,
) -> AdaptiveDecision {
    let mut next = current.clone();
    next.id = RenderingProfileId::Adaptive;
    let delta = analysis.avg_native_fps - target.target_fps;

    if delta.abs() <= target.hysteresis_deadband_fps
        && analysis.peak_vram_used_mb <= target.max_vram_mb
    {
        return AdaptiveDecision {
            action: "HOLD".into(),
            bottleneck: BottleneckKind::OnTarget,
            within_hysteresis: true,
            updated_profile: next,
            restart_required: false,
            rationale: format!(
                "Native FPS ({:.1}) is within +/-{:.1} FPS hysteresis band of {:.1} FPS target.",
                analysis.avg_native_fps, target.hysteresis_deadband_fps, target.target_fps
            ),
        };
    }

    if analysis.peak_vram_used_mb > target.max_vram_mb {
        next.texture_pool_mb = next.texture_pool_mb.saturating_sub(256).max(768);
        next.texture_quality = next.texture_quality.saturating_sub(1).max(1);
        return AdaptiveDecision {
            action: "REDUCE_VRAM_PRESSURE".into(),
            bottleneck: BottleneckKind::VramBound,
            within_hysteresis: false,
            updated_profile: next,
            restart_required: false,
            rationale: "Peak VRAM exceeded budget; reduced streaming pool size and texture tier."
                .into(),
        };
    }

    if delta < -target.hysteresis_deadband_fps {
        if next.screen_percentage > target.min_screen_percentage {
            next.screen_percentage = next
                .screen_percentage
                .saturating_sub(8)
                .max(target.min_screen_percentage);
            return AdaptiveDecision {
                action: "LOWER_SCREEN_PERCENTAGE".into(),
                bottleneck: analysis.bottleneck,
                within_hysteresis: false,
                updated_profile: next,
                restart_required: false,
                rationale: "Below target FPS; lowered internal screen percentage while preserving geometry and lighting.".into(),
            };
        } else if next.volumetric_fog {
            next.volumetric_fog = false;
            return AdaptiveDecision {
                action: "DISABLE_VOLUMETRIC_FOG".into(),
                bottleneck: analysis.bottleneck,
                within_hysteresis: false,
                updated_profile: next,
                restart_required: false,
                rationale:
                    "At minimum screen percentage; disabled volumetric fog to recover GPU headroom."
                        .into(),
            };
        }
    }

    if delta > target.hysteresis_deadband_fps + 8.0 && next.screen_percentage < 100 {
        next.screen_percentage = (next.screen_percentage + 5).min(100);
        return AdaptiveDecision {
            action: "RAISE_SCREEN_PERCENTAGE".into(),
            bottleneck: BottleneckKind::OnTarget,
            within_hysteresis: false,
            updated_profile: next,
            restart_required: false,
            rationale: "Headroom above target FPS; increased internal render scale.".into(),
        };
    }

    AdaptiveDecision {
        action: "HOLD".into(),
        bottleneck: analysis.bottleneck,
        within_hysteresis: false,
        updated_profile: next,
        restart_required: false,
        rationale: "No safe non-destructive adjustment remaining.".into(),
    }
}

/// Compares multiple upscaling configurations against a Native 100% baseline.
pub fn compare_upscaling_runs(
    runs: &[(String, UpscalingMethod, u32, bool, Vec<PerformanceSample>)],
) -> SdkResult<Vec<UpscalingBenchmarkRow>> {
    let mut rows = Vec::new();
    let mut analyses = Vec::new();
    for (label, upscaler, sp, fg, samples) in runs {
        let a = analyze_performance_samples(samples)?;
        analyses.push((label.clone(), *upscaler, *sp, *fg, a));
    }
    let baseline_native = analyses
        .iter()
        .find(|(_, u, sp, fg, _)| *u == UpscalingMethod::Native && *sp == 100 && !*fg)
        .or_else(|| analyses.first())
        .map(|(_, _, _, _, a)| a.avg_native_fps)
        .unwrap_or(1.0)
        .max(0.01);

    for (label, upscaler, sp, fg, a) in analyses {
        let mut notes = Vec::new();
        if upscaler == UpscalingMethod::Dlaa {
            notes.push(
                "DLAA renders at 100% native resolution for AA clarity; does not increase FPS."
                    .into(),
            );
        }
        if fg {
            notes.push("Frame Generation raises displayed FPS only; native FPS reflects simulation/base rendering.".into());
        }
        rows.push(UpscalingBenchmarkRow {
            label,
            upscaler,
            screen_percentage: sp,
            frame_generation: fg,
            avg_native_fps: a.avg_native_fps,
            avg_displayed_fps: a.avg_displayed_fps,
            p1_low_native_fps: a.p1_low_native_fps,
            avg_gpu_ms: a.avg_gpu_frame_ms,
            peak_vram_mb: a.peak_vram_used_mb,
            native_fps_delta_pct: ((a.avg_native_fps - baseline_native) / baseline_native) * 100.0,
            notes,
        });
    }
    Ok(rows)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_rtx_2050_report(with_dlss_plugin: bool) -> HardwareReport {
        HardwareReport {
            generated_at: Utc::now(),
            primary_gpu: GpuDeviceInfo {
                name: "NVIDIA GeForce RTX 2050".into(),
                vendor: GpuVendor::Nvidia,
                architecture: "Ampere".into(),
                driver_version: "621.47".into(),
                dedicated_vram_mb: 4096,
                shared_memory_mb: 0,
                free_vram_mb: Some(3800),
                compute_capability: Some("8.6".into()),
                dx12_supported: true,
                vulkan_supported: true,
                shader_model: "SM6".into(),
                hardware_ray_tracing: true,
                display_resolution: "1920x1080".into(),
                refresh_rate_hz: 144,
            },
            gpus: vec![],
            system: CpuSystemInfo {
                cpu_name: "11th Gen Intel(R) Core(TM) i5-11400H".into(),
                physical_cores: 6,
                logical_processors: 12,
                system_ram_mb: 16384,
            },
            engine_version: Some("5.8.4".into()),
            plugins: VendorPluginInventory {
                dlss_plugin: with_dlss_plugin,
                dlss_fg_plugin: false,
                reflex_plugin: false,
                fsr_plugin: false,
                xess_plugin: false,
                niagara_plugin: true,
                pcg_plugin: true,
                geometry_scripting_plugin: true,
                modeling_tools_plugin: true,
            },
        }
    }

    #[test]
    fn rtx_2050_allows_dlss_sr_when_plugin_present_but_blocks_fg() {
        let report = sample_rtx_2050_report(true);
        let compat = resolve_gpu_compatibility(&report);
        let dlss_sr = compat
            .features
            .iter()
            .find(|f| f.feature.contains("DLSS Super Resolution"))
            .unwrap();
        let fg = compat
            .features
            .iter()
            .find(|f| f.feature == "NVIDIA DLSS Frame Generation")
            .unwrap();
        assert!(dlss_sr.usable);
        assert!(!fg.hardware_supported);
        assert!(!fg.usable);
    }

    #[test]
    fn rejects_mutually_exclusive_upscalers_and_unsupported_fg() {
        let report = sample_rtx_2050_report(false);
        let compat = resolve_gpu_compatibility(&report);
        let bad = RenderingSelection {
            active_upscalers: vec![UpscalingMethod::Tsr, UpscalingMethod::Taa],
            frame_generation: false,
            dlaa: false,
            hardware_ray_tracing: false,
        };
        assert!(validate_rendering_selection(&bad, &compat).is_err());

        let bad_fg = RenderingSelection {
            active_upscalers: vec![UpscalingMethod::Tsr],
            frame_generation: true,
            dlaa: false,
            hardware_ray_tracing: false,
        };
        assert!(validate_rendering_selection(&bad_fg, &compat).is_err());
    }

    #[test]
    fn guarded_apply_and_rollback_preserve_ini() {
        let dir = tempfile::tempdir().unwrap();
        let uproj = dir.path().join("Test.uproject");
        std::fs::write(&uproj, "{}").unwrap();
        let cfg = dir.path().join("Config");
        std::fs::create_dir_all(&cfg).unwrap();
        let ini = cfg.join("DefaultEngine.ini");
        std::fs::write(&ini, "[URL]\nGameName=Test\n").unwrap();

        let report = sample_rtx_2050_report(false);
        let compat = resolve_gpu_compatibility(&report);
        let profiles = generate_rendering_profiles(&report);
        let bal = profiles
            .iter()
            .find(|p| p.id == RenderingProfileId::Balanced)
            .unwrap();

        assert!(apply_rendering_profile_guarded(&uproj, bal, &compat, false).is_err());
        let res = apply_rendering_profile_guarded(&uproj, bal, &compat, true).unwrap();
        assert!(res.applied);
        assert!(
            std::fs::read_to_string(&ini)
                .unwrap()
                .contains("r.SDK.Profile=balanced")
        );

        rollback_rendering_config(&uproj).unwrap();
        assert_eq!(
            std::fs::read_to_string(&ini).unwrap(),
            "[URL]\nGameName=Test\n"
        );
    }

    #[test]
    fn adaptive_hysteresis_prevents_oscillation() {
        let report = sample_rtx_2050_report(false);
        let profiles = generate_rendering_profiles(&report);
        let adaptive = profiles
            .iter()
            .find(|p| p.id == RenderingProfileId::Adaptive)
            .unwrap();

        let samples = vec![PerformanceSample {
            timestamp_s: 1.0,
            native_fps: 41.5,
            displayed_fps: 41.5,
            generated_fps: 0.0,
            gpu_frame_ms: 21.0,
            game_thread_ms: 6.0,
            render_thread_ms: 8.0,
            vram_used_mb: 2400,
            vram_budget_mb: 4096,
            draw_calls: Some(1200),
            resolution: "1920x1080".into(),
            upscaler: UpscalingMethod::Tsr,
        }];
        let analysis = analyze_performance_samples(&samples).unwrap();
        let decision = plan_adaptive_adjustment(
            adaptive,
            &analysis,
            &AdaptiveTarget {
                target_fps: 40.0,
                hysteresis_deadband_fps: 3.0,
                min_screen_percentage: 65,
                max_vram_mb: 3600,
                allow_frame_generation: false,
            },
        );
        assert!(decision.within_hysteresis);
        assert_eq!(decision.action, "HOLD");
    }
}
