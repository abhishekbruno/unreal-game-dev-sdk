use crate::{EngineBuildVersion, UprojectManifest};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EngineNativeDiscoveryReport {
    pub engine_root: String,
    pub engine_version: String,
    pub branch_name: String,
    pub has_public_source: bool,
    pub build_cs_module_count: usize,
    pub uplugin_count: usize,
    pub domain_module_counts: BTreeMap<String, usize>,
    pub sample_plugins: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EngineVersionCompatibility {
    pub installed_version: String,
    pub reference_version: String,
    pub exact_match: bool,
    pub major_minor_match: bool,
    pub warnings: Vec<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum NativePluginState {
    InstalledAndEnabled,
    AvailableDisabled,
    MissingDependency,
    Experimental,
    LegacyOnly,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MetaHumanPluginStatus {
    pub plugin_name: String,
    pub relative_uplugin_path: String,
    pub installed_on_disk: bool,
    pub enabled_in_uproject: bool,
    pub state: NativePluginState,
    pub notes: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MetaHumanNativeStackReport {
    pub engine_root: String,
    pub uproject_checked: Option<String>,
    pub riglogic_available: bool,
    pub metahuman_creator_available: bool,
    pub legacy_dna_policy: String,
    pub plugins: Vec<MetaHumanPluginStatus>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MlDeformerCompatibilityReport {
    pub ml_deformer_plugin_present: bool,
    pub neural_morph_model_supported: bool,
    pub maya_required_for_upstream_ml_deformer: bool,
    pub blender_alembic_workflow_status: String,
    pub notes: Vec<String>,
}

fn collect_files_with_suffix(root: &Path, suffix: &str, out: &mut Vec<PathBuf>) {
    let Ok(entries) = std::fs::read_dir(root) else {
        return;
    };
    for entry in entries.flatten() {
        let p = entry.path();
        if p.is_dir() {
            collect_files_with_suffix(&p, suffix, out);
        } else if let Some(name) = p.file_name().and_then(|s| s.to_str())
            && name.ends_with(suffix)
        {
            out.push(p);
        }
    }
}

fn classify_domain(path_str: &str) -> &'static str {
    let lower = path_str.to_ascii_lowercase();
    if lower.contains("metahuman") || lower.contains("riglogic") {
        "metahuman"
    } else if lower.contains("anim")
        || lower.contains("posesearch")
        || lower.contains("ikrig")
        || lower.contains("controlrig")
        || lower.contains("mldeformer")
        || lower.contains("motionwarping")
    {
        "character"
    } else if lower.contains("chaos") || lower.contains("physics") || lower.contains("cloth") {
        "physics"
    } else if lower.contains("render")
        || lower.contains("rhi")
        || lower.contains("shader")
        || lower.contains("niagara")
        || lower.contains("nanite")
        || lower.contains("lumen")
    {
        "rendering"
    } else if lower.contains("landscape")
        || lower.contains("pcg")
        || lower.contains("foliage")
        || lower.contains("water")
        || lower.contains("worldpartition")
    {
        "environment"
    } else if lower.contains("audio") || lower.contains("metasound") {
        "audio"
    } else if lower.contains("ai")
        || lower.contains("statetree")
        || lower.contains("mass")
        || lower.contains("gameplayabilities")
    {
        "gameplay_ai"
    } else if lower.contains("replication") || lower.contains("iris") || lower.contains("network") {
        "multiplayer"
    } else if lower.contains("\\core") || lower.contains("engine\\source\\runtime\\core") {
        "core"
    } else {
        "other"
    }
}

pub fn discover_engine_modules_and_plugins(
    engine_root: &Path,
) -> SdkResult<EngineNativeDiscoveryReport> {
    let build_path = engine_root
        .join("Engine")
        .join("Build")
        .join("Build.version");
    if !build_path.is_file() {
        return Err(SdkError::IdentityMismatch(format!(
            "missing Build.version under {}",
            engine_root.display()
        )));
    }
    let build_raw = std::fs::read_to_string(&build_path)?;
    let bv: EngineBuildVersion = serde_json::from_str(build_raw.trim_start_matches('\u{feff}'))?;
    let version = format!("{}.{}.{}", bv.major, bv.minor, bv.patch);

    let source_dir = engine_root.join("Engine").join("Source");
    let plugins_dir = engine_root.join("Engine").join("Plugins");
    let has_public_source = source_dir
        .join("Runtime")
        .join("Core")
        .join("Public")
        .is_dir();

    let mut build_cs = Vec::new();
    collect_files_with_suffix(&source_dir, ".Build.cs", &mut build_cs);
    let mut uplugins = Vec::new();
    collect_files_with_suffix(&plugins_dir, ".uplugin", &mut uplugins);

    let mut domain_counts: BTreeMap<String, usize> = BTreeMap::new();
    for b in &build_cs {
        let dom = classify_domain(&b.to_string_lossy());
        *domain_counts.entry(dom.to_string()).or_insert(0) += 1;
    }

    let mut sample_plugins: Vec<String> = uplugins
        .iter()
        .filter_map(|p| p.file_stem().and_then(|s| s.to_str()).map(str::to_string))
        .collect();
    sample_plugins.sort();
    sample_plugins.truncate(25);

    Ok(EngineNativeDiscoveryReport {
        engine_root: engine_root.display().to_string(),
        engine_version: version,
        branch_name: bv.branch_name,
        has_public_source,
        build_cs_module_count: build_cs.len(),
        uplugin_count: uplugins.len(),
        domain_module_counts: domain_counts,
        sample_plugins,
    })
}

pub fn check_engine_version_compatibility(
    installed: &str,
    reference: &str,
) -> EngineVersionCompatibility {
    let inst_parts: Vec<&str> = installed.trim().split('.').collect();
    let ref_parts: Vec<&str> = reference.trim().split('.').collect();
    let exact_match = installed.trim() == reference.trim();
    let major_minor_match = inst_parts.len() >= 2
        && ref_parts.len() >= 2
        && inst_parts[0] == ref_parts[0]
        && inst_parts[1] == ref_parts[1];

    let mut warnings = Vec::new();
    if !major_minor_match {
        warnings.push(format!(
            "Version skew: reference source '{reference}' does not match installed '{installed}'; verify APIs against installed D:\\UE_5.8 headers before relying on symbols"
        ));
    } else if !exact_match {
        warnings.push(format!(
            "Patch difference between installed '{installed}' and reference '{reference}'"
        ));
    }

    EngineVersionCompatibility {
        installed_version: installed.to_string(),
        reference_version: reference.to_string(),
        exact_match,
        major_minor_match,
        warnings,
    }
}

pub fn discover_metahuman_native_stack(
    engine_root: &Path,
    uproject: Option<&Path>,
) -> MetaHumanNativeStackReport {
    let enabled_set: BTreeSet<String> = uproject
        .and_then(|p| std::fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str::<UprojectManifest>(&s).ok())
        .map(|m| {
            m.plugins
                .into_iter()
                .filter(|p| p.enabled)
                .map(|p| p.name)
                .collect()
        })
        .unwrap_or_default();

    let specs = [
        (
            "MetaHumanCharacter",
            "Engine/Plugins/MetaHuman/MetaHumanCharacter/MetaHumanCharacter.uplugin",
            false,
            "UE 5.8 MetaHuman Character assembler",
        ),
        (
            "MetaHumanSDK",
            "Engine/Plugins/MetaHuman/MetaHumanSDK/MetaHumanSDK.uplugin",
            false,
            "Core MetaHuman SDK plugin",
        ),
        (
            "MetaHumanAnimator",
            "Engine/Plugins/MetaHuman/MetaHumanAnimator/MetaHuman.uplugin",
            false,
            "MetaHuman Animator & calibration tools",
        ),
        (
            "RigLogic",
            "Engine/Plugins/Animation/RigLogic/RigLogic.uplugin",
            false,
            "Runtime DNA + RigLogic evaluation matching OpenRigLogic MIT",
        ),
        (
            "HairStrands",
            "Engine/Plugins/Runtime/HairStrands/HairStrands.uplugin",
            false,
            "Groom strands (prefer cards/LOD1+ on 4 GB VRAM)",
        ),
        (
            "ControlRig",
            "Engine/Plugins/Animation/ControlRig/ControlRig.uplugin",
            false,
            "Procedural face/body control rig graph",
        ),
        (
            "IKRig",
            "Engine/Plugins/Animation/IKRig/IKRig.uplugin",
            false,
            "IK solving & skeletal retargeting",
        ),
        (
            "MLDeformerFramework",
            "Engine/Plugins/Animation/MLDeformer/MLDeformerFramework/MLDeformerFramework.uplugin",
            false,
            "Runtime neural morph/vertex deformation host",
        ),
        (
            "Mutable",
            "Engine/Plugins/Experimental/Mutable/Mutable.uplugin",
            true,
            "Customizable skeletal character runtime",
        ),
        (
            "ChaosCloth",
            "Engine/Plugins/ChaosCloth/ChaosCloth.uplugin",
            false,
            "Chaos Cloth simulation plugin",
        ),
        (
            "ChaosFlesh",
            "Engine/Plugins/Experimental/ChaosFlesh/ChaosFlesh.uplugin",
            true,
            "Experimental volumetric soft-body flesh simulation",
        ),
        (
            "PoseSearch",
            "Engine/Plugins/Animation/PoseSearch/PoseSearch.uplugin",
            false,
            "Motion Matching PoseSearch database runtime",
        ),
    ];

    let mut plugins = Vec::new();
    let mut riglogic_available = false;
    let mut mh_creator_available = false;

    for (name, rel, experimental, desc) in specs {
        let on_disk = engine_root.join(rel).is_file();
        let enabled = enabled_set.contains(name);
        if name == "RigLogic" && on_disk {
            riglogic_available = true;
        }
        if name == "MetaHumanCharacter" && on_disk {
            mh_creator_available = true;
        }
        let state = if !on_disk {
            NativePluginState::MissingDependency
        } else if experimental {
            NativePluginState::Experimental
        } else if enabled {
            NativePluginState::InstalledAndEnabled
        } else {
            NativePluginState::AvailableDisabled
        };

        plugins.push(MetaHumanPluginStatus {
            plugin_name: name.to_string(),
            relative_uplugin_path: rel.to_string(),
            installed_on_disk: on_disk,
            enabled_in_uproject: enabled,
            state,
            notes: desc.to_string(),
        });
    }

    MetaHumanNativeStackReport {
        engine_root: engine_root.display().to_string(),
        uproject_checked: uproject.map(|p| p.display().to_string()),
        riglogic_available,
        metahuman_creator_available: mh_creator_available,
        legacy_dna_policy:
            "QUARANTINED_LEGACY_PROPRIETARY: Prefer MIT OpenRigLogic; MetaHuman-DNA-Calibration is restricted to read-only legacy compatibility analysis."
                .into(),
        plugins,
    }
}

pub fn inspect_ml_deformer_workflow(engine_root: &Path) -> MlDeformerCompatibilityReport {
    let ml_present = engine_root
        .join("Engine/Plugins/Animation/MLDeformer/MLDeformerFramework/MLDeformerFramework.uplugin")
        .is_file();
    let nmm_present = engine_root
        .join("Engine/Plugins/Animation/MLDeformer/NeuralMorphModel/NeuralMorphModel.uplugin")
        .is_file();

    MlDeformerCompatibilityReport {
        ml_deformer_plugin_present: ml_present,
        neural_morph_model_supported: nmm_present,
        maya_required_for_upstream_ml_deformer: true,
        blender_alembic_workflow_status:
            "CONDITIONAL_EXPERIMENTAL: Blender can export baked Alembic (.abc) geometry caches and skeletal FBX poses, but upstream MayaMLDeformer scripts require Autodesk Maya and are NOT executed here."
                .into(),
        notes: vec![
            "Zero-cost compliance forbids purchasing Maya unless already legally licensed on the workstation."
                .into(),
            "Use UE 5.8 NeuralMorphModel with valid Alembic ground-truth caches when generating training sets outside Maya."
                .into(),
        ],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detects_590_vs_584_version_skew() {
        let compat = check_engine_version_compatibility("5.8.4", "5.9.0");
        assert!(!compat.exact_match);
        assert!(!compat.major_minor_match);
        assert!(!compat.warnings.is_empty());
    }

    #[test]
    fn metahuman_stack_marks_missing_engine_cleanly() {
        let missing = std::env::temp_dir().join("uesdk_nonexistent_engine_root");
        let rep = discover_metahuman_native_stack(&missing, None);
        assert!(!rep.riglogic_available);
        assert_eq!(rep.plugins.len(), 12);
        assert!(
            rep.plugins
                .iter()
                .all(|p| p.state == NativePluginState::MissingDependency)
        );
    }
}
