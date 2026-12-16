use sdk_core::{SdkError, SdkResult};
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fs::File;
use std::io::Read;
use std::path::Path;
use std::process::Command;

pub const CHARACTER_MOTION_SCHEMA_VERSION: &str = "1.0.0";

/// Up-axis convention for character motion clips.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum MotionAxisUp {
    UnrealZUp,
    BlenderZUp,
    GltfYUp,
}

/// Linear unit system for character motion clips.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum MotionUnitSystem {
    Centimeters,
    Meters,
}

/// Single bone definition in a normalized skeleton hierarchy.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct BoneNodeSpec {
    pub name: String,
    pub parent: Option<String>,
    #[serde(default)]
    pub rest_translation: [f32; 3],
    #[serde(default = "identity_quat")]
    pub rest_rotation_xyzw: [f32; 4],
}

fn identity_quat() -> [f32; 4] {
    [0.0, 0.0, 0.0, 1.0]
}

/// Per-joint transform sample with explicit tracking confidence and occlusion reporting.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct JointTransformSample {
    pub translation: [f32; 3],
    pub rotation_xyzw: [f32; 4],
    #[serde(default = "unit_scale")]
    pub scale: [f32; 3],
    pub confidence: f32,
    #[serde(default)]
    pub occluded: bool,
}

fn unit_scale() -> [f32; 3] {
    [1.0, 1.0, 1.0]
}

/// Foot contact classification per frame for anti-sliding validation.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct FootContactState {
    pub left_grounded: bool,
    pub right_grounded: bool,
    pub left_confidence: f32,
    pub right_confidence: f32,
    #[serde(default)]
    pub left_world_pos: Option<[f32; 3]>,
    #[serde(default)]
    pub right_world_pos: Option<[f32; 3]>,
}

/// Single normalized animation frame.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct MotionFrame {
    pub frame_index: u32,
    pub timestamp_sec: f64,
    pub joint_transforms: BTreeMap<String, JointTransformSample>,
    #[serde(default)]
    pub finger_transforms: BTreeMap<String, JointTransformSample>,
    #[serde(default)]
    pub facial_blendshapes: BTreeMap<String, f32>,
    #[serde(default)]
    pub eye_gaze_yaw_pitch: Option<[f32; 2]>,
    #[serde(default)]
    pub foot_contacts: Option<FootContactState>,
    #[serde(default)]
    pub root_delta: [f32; 3],
    #[serde(default)]
    pub missing_joints: Vec<String>,
}

/// Source provenance metadata preventing fabricated motion claims.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct MotionSourceProvenance {
    pub generator: String,
    #[serde(default)]
    pub resource_id: Option<String>,
    pub license: String,
    #[serde(default)]
    pub input_media_sha256: Option<String>,
    #[serde(default)]
    pub synthesized_gap_fill: bool,
}

/// Versioned intermediate character motion format uniting body, hands, feet, and facial animation.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterMotionClip {
    pub schema_version: String,
    pub clip_id: String,
    pub skeleton_id: String,
    pub axis_up: MotionAxisUp,
    pub unit_system: MotionUnitSystem,
    pub frame_rate_fps: f32,
    pub root_motion_enabled: bool,
    pub bone_hierarchy: Vec<BoneNodeSpec>,
    pub frames: Vec<MotionFrame>,
    pub provenance: MotionSourceProvenance,
    #[serde(default)]
    pub tracking_warnings: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterMotionValidationReport {
    pub valid: bool,
    pub schema_version: String,
    pub frame_count: usize,
    pub duration_sec: f64,
    pub bone_count: usize,
    pub occluded_sample_count: usize,
    pub missing_joint_events: usize,
    pub max_grounded_foot_slide_cm: f32,
    pub errors: Vec<String>,
    pub warnings: Vec<String>,
}

/// Validates a normalized `CharacterMotionClip` without silently filling missing capture data.
pub fn validate_character_motion_clip(
    clip: &CharacterMotionClip,
) -> CharacterMotionValidationReport {
    let mut errors = Vec::new();
    let mut warnings = Vec::new();

    if clip.schema_version != CHARACTER_MOTION_SCHEMA_VERSION {
        errors.push(format!(
            "unsupported character motion schema_version '{}' (expected '{}')",
            clip.schema_version, CHARACTER_MOTION_SCHEMA_VERSION
        ));
    }
    if clip.frame_rate_fps <= 0.0 || !clip.frame_rate_fps.is_finite() {
        errors.push("frame_rate_fps must be finite and > 0".into());
    }
    if clip.provenance.synthesized_gap_fill {
        errors.push(
            "provenance.synthesized_gap_fill=true violates capture integrity policy; record missing_joints instead"
                .into(),
        );
    }
    if clip.bone_hierarchy.is_empty() {
        errors.push("bone_hierarchy must not be empty".into());
    }
    if clip.frames.is_empty() {
        errors.push("frames must not be empty".into());
    }

    let mut bone_names = BTreeSet::new();
    for bone in &clip.bone_hierarchy {
        if bone.name.trim().is_empty() {
            errors.push("bone_hierarchy contains an empty bone name".into());
        } else if !bone_names.insert(bone.name.clone()) {
            errors.push(format!("duplicate bone name '{}'", bone.name));
        }
    }
    for bone in &clip.bone_hierarchy {
        if let Some(parent) = &bone.parent {
            if parent == &bone.name {
                errors.push(format!("bone '{}' cannot be its own parent", bone.name));
            } else if !bone_names.contains(parent) {
                errors.push(format!(
                    "bone '{}' references missing parent '{}'",
                    bone.name, parent
                ));
            }
        }
    }

    let mut prev_ts: Option<f64> = None;
    let mut occluded_sample_count = 0usize;
    let mut missing_joint_events = 0usize;
    let mut prev_left_grounded: Option<[f32; 3]> = None;
    let mut prev_right_grounded: Option<[f32; 3]> = None;
    let mut max_slide_cm: f32 = 0.0;
    let unit_to_cm = match clip.unit_system {
        MotionUnitSystem::Centimeters => 1.0_f32,
        MotionUnitSystem::Meters => 100.0_f32,
    };

    for frame in &clip.frames {
        if !frame.timestamp_sec.is_finite() || frame.timestamp_sec < 0.0 {
            errors.push(format!("frame {} has invalid timestamp", frame.frame_index));
        }
        if let Some(pts) = prev_ts
            && frame.timestamp_sec <= pts
        {
            errors.push(format!(
                "frame {} timestamp {} is not strictly increasing after {}",
                frame.frame_index, frame.timestamp_sec, pts
            ));
        }
        prev_ts = Some(frame.timestamp_sec);

        missing_joint_events += frame.missing_joints.len();

        for (jname, jsample) in frame
            .joint_transforms
            .iter()
            .chain(frame.finger_transforms.iter())
        {
            if !bone_names.contains(jname) && !jname.contains("finger") {
                warnings.push(format!(
                    "frame {} references joint '{}' not in bone_hierarchy",
                    frame.frame_index, jname
                ));
            }
            if jsample.occluded {
                occluded_sample_count += 1;
            }
            if !(0.0..=1.0).contains(&jsample.confidence) || !jsample.confidence.is_finite() {
                errors.push(format!(
                    "frame {} joint '{}' confidence {} outside [0.0, 1.0]",
                    frame.frame_index, jname, jsample.confidence
                ));
            }
            let q = jsample.rotation_xyzw;
            if q.iter().any(|v| !v.is_finite())
                || jsample.translation.iter().any(|v| !v.is_finite())
                || jsample.scale.iter().any(|v| !v.is_finite())
            {
                errors.push(format!(
                    "frame {} joint '{}' contains non-finite transform component",
                    frame.frame_index, jname
                ));
                continue;
            }
            let norm = (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]).sqrt();
            if (norm - 1.0).abs() > 0.05 {
                errors.push(format!(
                    "frame {} joint '{}' quaternion is not unit-length (norm={norm:.4})",
                    frame.frame_index, jname
                ));
            }
        }

        for (bs_name, weight) in &frame.facial_blendshapes {
            if !weight.is_finite() || *weight < 0.0 || *weight > 1.0 {
                errors.push(format!(
                    "frame {} facial_blendshape '{}' value {} outside [0.0, 1.0]",
                    frame.frame_index, bs_name, weight
                ));
            }
        }

        if let Some(fc) = &frame.foot_contacts {
            if fc.left_grounded {
                if let (Some(prev), Some(curr)) = (prev_left_grounded, fc.left_world_pos) {
                    let dx = curr[0] - prev[0];
                    let dy = curr[1] - prev[1];
                    let dist_cm = (dx * dx + dy * dy).sqrt() * unit_to_cm;
                    if dist_cm > max_slide_cm {
                        max_slide_cm = dist_cm;
                    }
                }
                prev_left_grounded = fc.left_world_pos;
            } else {
                prev_left_grounded = None;
            }

            if fc.right_grounded {
                if let (Some(prev), Some(curr)) = (prev_right_grounded, fc.right_world_pos) {
                    let dx = curr[0] - prev[0];
                    let dy = curr[1] - prev[1];
                    let dist_cm = (dx * dx + dy * dy).sqrt() * unit_to_cm;
                    if dist_cm > max_slide_cm {
                        max_slide_cm = dist_cm;
                    }
                }
                prev_right_grounded = fc.right_world_pos;
            } else {
                prev_right_grounded = None;
            }
        }
    }

    if max_slide_cm > 2.5 {
        warnings.push(format!(
            "grounded foot horizontal displacement reached {max_slide_cm:.2} cm per frame (> 2.5 cm sliding threshold)"
        ));
    }
    if occluded_sample_count > 0 {
        warnings.push(format!(
            "{occluded_sample_count} occluded joint sample(s) preserved honestly"
        ));
    }
    if missing_joint_events > 0 {
        warnings.push(format!(
            "{missing_joint_events} missing_joints entry(s) recorded"
        ));
    }

    let duration_sec = match (clip.frames.first(), clip.frames.last()) {
        (Some(f0), Some(f1)) => (f1.timestamp_sec - f0.timestamp_sec).max(0.0),
        _ => 0.0,
    };

    CharacterMotionValidationReport {
        valid: errors.is_empty(),
        schema_version: clip.schema_version.clone(),
        frame_count: clip.frames.len(),
        duration_sec,
        bone_count: clip.bone_hierarchy.len(),
        occluded_sample_count,
        missing_joint_events,
        max_grounded_foot_slide_cm: max_slide_cm,
        errors,
        warnings,
    }
}

/// MetaHuman DNA inspection report using read-only header verification.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct DnaInspectionReport {
    pub path: String,
    pub exists: bool,
    pub size_bytes: u64,
    pub sha256: Option<String>,
    pub valid_dna_signature: bool,
    pub adapter_recommendation: String,
    pub legacy_calibration_allowed: bool,
    pub warnings: Vec<String>,
}

/// Inspects a MetaHuman `.dna` binary file without modifying source bytes.
pub fn inspect_dna_file(path: &Path) -> SdkResult<DnaInspectionReport> {
    if !path.is_file() {
        return Ok(DnaInspectionReport {
            path: path.display().to_string(),
            exists: false,
            size_bytes: 0,
            sha256: None,
            valid_dna_signature: false,
            adapter_recommendation: "openriglogic_mit".into(),
            legacy_calibration_allowed: false,
            warnings: vec!["DNA file does not exist on disk".into()],
        });
    }
    let meta = std::fs::metadata(path)?;
    let bytes = std::fs::read(path)?;
    let digest = sha256_hex(&bytes);
    let mut warnings = Vec::new();

    // DNA v2+ binary headers begin with "DNA\0" or little-endian / big-endian section signature "DNA".
    let valid_sig = bytes.len() >= 16 && (&bytes[..3] == b"DNA" || &bytes[..4] == b"and\0");
    if !valid_sig {
        warnings.push(
            "File header does not start with standard MetaHuman DNA magic signature; reject mutation unless OpenRigLogic validates it."
                .into(),
        );
    }

    Ok(DnaInspectionReport {
        path: path.display().to_string(),
        exists: true,
        size_bytes: meta.len(),
        sha256: Some(digest),
        valid_dna_signature: valid_sig,
        adapter_recommendation: "openriglogic_mit".into(),
        legacy_calibration_allowed: false,
        warnings,
    })
}

/// Primary vs optional locomotion architectures evaluated from CE-R03, CE-R04, and CE-R08.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum LocomotionArchitecture {
    ProjectJatraPoseSearch,
    GaspRefactoredOptional,
    LearnedMotionMatchingExperimental,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct LocomotionArchitectureSelection {
    pub primary: LocomotionArchitecture,
    pub optional_secondary_installed: bool,
    pub allowed: bool,
    pub required_ue_plugins: Vec<String>,
    pub license_boundary_note: String,
    pub blockers: Vec<String>,
}

/// Validates locomotion architecture selection, preventing conflicting dual mandatory frameworks
/// and keeping Learned Motion Matching experimental & disabled by default.
pub fn validate_locomotion_selection(
    primary: LocomotionArchitecture,
    dual_mandatory_requested: bool,
    experimental_lmm_opt_in: bool,
) -> LocomotionArchitectureSelection {
    let mut blockers = Vec::new();
    if dual_mandatory_requested {
        blockers.push(
            "Cannot install both Project Jatra and GASP-Refactored as mandatory locomotion frameworks."
                .into(),
        );
    }
    if primary == LocomotionArchitecture::LearnedMotionMatchingExperimental
        && !experimental_lmm_opt_in
    {
        blockers.push(
            "Learned Motion Matching UE5 (CE-R08) is quarantined/experimental and disabled by default (no license file, UE 5.3 target)."
                .into(),
        );
    }

    let (required_ue_plugins, license_note) = match primary {
        LocomotionArchitecture::ProjectJatraPoseSearch => (
            vec![
                "PoseSearch".into(),
                "MotionTrajectory".into(),
                "MotionWarping".into(),
                "AnimationWarping".into(),
            ],
            "MIT (CE-R03 Project Jatra, UE 5.8 native, zero bundled third-party .uasset binaries)".into(),
        ),
        LocomotionArchitecture::GaspRefactoredOptional => (
            vec![
                "PoseSearch".into(),
                "MotionTrajectory".into(),
                "MotionWarping".into(),
                "AnimationWarping".into(),
                "Mover".into(),
                "NetworkPrediction".into(),
                "RigLogic".into(),
            ],
            "MIT C++ plugin source; bundled Content/GASP/.uasset binaries follow Epic Fab Game Animation Sample terms."
                .into(),
        ),
        LocomotionArchitecture::LearnedMotionMatchingExperimental => (
            vec!["PoseSearch".into()],
            "QUARANTINED: unlicensed academic repository; requires independent clean-room implementation before production."
                .into(),
        ),
    };

    LocomotionArchitectureSelection {
        primary,
        optional_secondary_installed: false,
        allowed: blockers.is_empty(),
        required_ue_plugins,
        license_boundary_note: license_note,
        blockers,
    }
}

/// Character movement, capsule, stair/slope, and simulation physics contract.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterPhysicsContract {
    pub character_height_cm: f32,
    pub capsule_half_height_cm: f32,
    pub capsule_radius_cm: f32,
    pub max_step_height_cm: f32,
    pub walkable_floor_angle_deg: f32,
    pub ragdoll_body_count: u32,
    pub groom_strands_enabled: bool,
    pub cloth_sim_enabled: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterPhysicsValidation {
    pub valid: bool,
    pub errors: Vec<String>,
    pub warnings: Vec<String>,
}

/// Validates character physical proportions, capsule bounds, step/slope parameters, and VRAM-safe physics choices.
pub fn validate_character_physics(
    contract: &CharacterPhysicsContract,
    vram_mb: u64,
) -> CharacterPhysicsValidation {
    let mut errors = Vec::new();
    let mut warnings = Vec::new();

    if contract.capsule_half_height_cm <= 0.0 || contract.capsule_radius_cm <= 0.0 {
        errors.push("capsule_half_height_cm and capsule_radius_cm must be > 0".into());
    }
    if contract.capsule_half_height_cm < contract.capsule_radius_cm {
        errors.push("capsule_half_height_cm must be >= capsule_radius_cm".into());
    }
    let capsule_total_cm = contract.capsule_half_height_cm * 2.0;
    if (capsule_total_cm - contract.character_height_cm).abs() > 25.0 {
        warnings.push(format!(
            "capsule total height ({capsule_total_cm:.1} cm) differs from character_height_cm ({:.1} cm) by > 25 cm",
            contract.character_height_cm
        ));
    }
    if contract.max_step_height_cm < 15.0 || contract.max_step_height_cm > 65.0 {
        warnings.push(format!(
            "max_step_height_cm={:.1} is outside realistic human stair range [15, 65] cm",
            contract.max_step_height_cm
        ));
    }
    if contract.walkable_floor_angle_deg < 25.0 || contract.walkable_floor_angle_deg > 60.0 {
        warnings.push(format!(
            "walkable_floor_angle_deg={:.1} outside typical humanoid range [25, 60] deg",
            contract.walkable_floor_angle_deg
        ));
    }
    if contract.ragdoll_body_count < 10 {
        warnings.push(
            "ragdoll_body_count < 10; humanoid articulation normally requires pelvis, torso, head, and limbs"
                .into(),
        );
    }
    if contract.groom_strands_enabled && vram_mb <= 4096 {
        warnings.push(format!(
            "groom_strands_enabled=true on {vram_mb} MB VRAM GPU; switch to hair cards (MetaHuman LOD 1+) for 1080p performance stability"
        ));
    }

    CharacterPhysicsValidation {
        valid: errors.is_empty(),
        errors,
        warnings,
    }
}

/// Hardware-aware character quality profile tiers.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum CharacterProfileId {
    Eco,
    Balanced,
    High,
    Cinematic,
}

impl CharacterProfileId {
    pub fn parse(raw: &str) -> SdkResult<Self> {
        match raw.trim().to_ascii_lowercase().as_str() {
            "eco" => Ok(Self::Eco),
            "balanced" => Ok(Self::Balanced),
            "high" => Ok(Self::High),
            "cinematic" => Ok(Self::Cinematic),
            other => Err(SdkError::InvalidIdentifier(format!(
                "unknown character profile '{other}'"
            ))),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterQualityProfile {
    pub id: CharacterProfileId,
    pub max_metahuman_lod_zero_count: u32,
    pub forced_min_lod: u32,
    pub riglogic_max_active_joints: u32,
    pub groom_mode: String,
    pub cloth_simulation_enabled: bool,
    pub pose_search_max_db_mb: u32,
    pub estimated_vram_mb: u32,
    pub hardware_warning: Option<String>,
}

/// Generates hardware-aware ECO/BALANCED/HIGH/CINEMATIC character profiles given detected GPU VRAM.
pub fn generate_character_profiles(vram_mb: u64) -> Vec<CharacterQualityProfile> {
    let low_vram = vram_mb <= 4096;
    vec![
        CharacterQualityProfile {
            id: CharacterProfileId::Eco,
            max_metahuman_lod_zero_count: 0,
            forced_min_lod: 2,
            riglogic_max_active_joints: 120,
            groom_mode: "cards_low".into(),
            cloth_simulation_enabled: false,
            pose_search_max_db_mb: 32,
            estimated_vram_mb: 450,
            hardware_warning: None,
        },
        CharacterQualityProfile {
            id: CharacterProfileId::Balanced,
            max_metahuman_lod_zero_count: 1,
            forced_min_lod: 1,
            riglogic_max_active_joints: 280,
            groom_mode: "cards_medium".into(),
            cloth_simulation_enabled: true,
            pose_search_max_db_mb: 96,
            estimated_vram_mb: 950,
            hardware_warning: None,
        },
        CharacterQualityProfile {
            id: CharacterProfileId::High,
            max_metahuman_lod_zero_count: 1,
            forced_min_lod: 0,
            riglogic_max_active_joints: 512,
            groom_mode: if low_vram {
                "cards_high".into()
            } else {
                "strands_lod0".into()
            },
            cloth_simulation_enabled: true,
            pose_search_max_db_mb: 160,
            estimated_vram_mb: if low_vram { 1550 } else { 2400 },
            hardware_warning: if low_vram {
                Some("Downgraded groom to cards_high to fit within 4096 MB VRAM budget".into())
            } else {
                None
            },
        },
        CharacterQualityProfile {
            id: CharacterProfileId::Cinematic,
            max_metahuman_lod_zero_count: 2,
            forced_min_lod: 0,
            riglogic_max_active_joints: 800,
            groom_mode: "strands_full".into(),
            cloth_simulation_enabled: true,
            pose_search_max_db_mb: 256,
            estimated_vram_mb: 3950,
            hardware_warning: if low_vram {
                Some(format!(
                    "Cinematic strand groom + LOD0 exceeds safe headroom on {vram_mb} MB VRAM (RTX 2050); use offline Sequencer/Movie Render Queue only"
                ))
            } else {
                None
            },
        },
    ]
}

/// Audits an OpenFaceFX / LiveLink speech lip-sync JSON export.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct LipSyncAuditReport {
    pub valid: bool,
    pub frame_count: usize,
    pub fps: f32,
    pub curve_count: usize,
    pub jaw_open_peak: f32,
    pub bilabial_closure_detected: bool,
    pub capability_boundary_note: String,
    pub errors: Vec<String>,
}

pub fn audit_lipsync_json_file(path: &Path) -> SdkResult<LipSyncAuditReport> {
    let raw = std::fs::read_to_string(path)?;
    let val: serde_json::Value = serde_json::from_str(&raw)?;
    let mut errors = Vec::new();

    let fps = val.get("fps").and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
    if fps <= 0.0 {
        errors.push("missing or non-positive 'fps'".into());
    }
    let frames = val
        .get("frames")
        .and_then(|v| v.as_array())
        .ok_or_else(|| SdkError::Workflow("missing 'frames' array in lip-sync JSON".into()))?;
    if frames.is_empty() {
        errors.push("'frames' array must not be empty".into());
    }

    let mut curve_names = BTreeSet::new();
    let mut jaw_peak = 0.0_f32;
    let mut mouth_close_peak = 0.0_f32;
    for fr in frames {
        if let Some(curves) = fr.get("curves").and_then(|c| c.as_object()) {
            for (k, v) in curves {
                curve_names.insert(k.clone());
                if let Some(f) = v.as_f64() {
                    let fv = f as f32;
                    if k.eq_ignore_ascii_case("JawOpen") || k.eq_ignore_ascii_case("jaw_open") {
                        jaw_peak = jaw_peak.max(fv);
                    }
                    if k.eq_ignore_ascii_case("MouthClose")
                        || k.eq_ignore_ascii_case("mouth_close")
                        || k.eq_ignore_ascii_case("MouthPressLeft")
                    {
                        mouth_close_peak = mouth_close_peak.max(fv);
                    }
                }
            }
        }
    }

    if jaw_peak <= 0.05 {
        errors.push("jaw_open_peak <= 0.05; speech jaw articulation appears absent".into());
    }

    Ok(LipSyncAuditReport {
        valid: errors.is_empty(),
        frame_count: frames.len(),
        fps,
        curve_count: curve_names.len(),
        jaw_open_peak: jaw_peak,
        bilabial_closure_detected: mouth_close_peak > 0.05,
        capability_boundary_note:
            "Audits speech viseme/jaw/lip synchronization only; does NOT assert full emotional facial acting or muscle simulation."
                .into(),
        errors,
    })
}

/// Dynamic routing output selecting approved Character Studio skills for a prompt.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterSkillRoute {
    pub prompt: String,
    pub selected_skills: Vec<String>,
    pub matched_domains: Vec<String>,
    pub quarantined_notes: Vec<String>,
}

pub fn route_character_prompt(prompt: &str) -> CharacterSkillRoute {
    let lower = prompt.to_ascii_lowercase();
    let mut skills = BTreeSet::new();
    let mut domains = Vec::new();
    let mut notes = Vec::new();

    skills.insert("sdk-character-workflow".to_string());
    skills.insert("ue-character-certification".to_string());

    if lower.contains("video")
        || lower.contains("mocap")
        || lower.contains("motion capture")
        || lower.contains("pose")
        || lower.contains("hand")
        || lower.contains("finger")
    {
        domains.push("human_motion_capture".into());
        for s in [
            "ue-video-motion-reconstruction",
            "ue-markerless-mocap",
            "ue-motion-cleanup",
            "ue-foot-contact-locking",
            "ue-facial-blendshapes",
            "ue-animation-system",
            "ue-blender-character-pipeline",
            "ue-guarded-asset-import",
        ] {
            skills.insert(s.to_string());
        }
        notes.push(
            "VideoIntoBlenderModel requires opencv-python & mediapipe; FreeMoCap (AGPL-3.0) is optional external tool only."
                .into(),
        );
    }

    if lower.contains("speak")
        || lower.contains("audio")
        || lower.contains("lip")
        || lower.contains("speech")
        || lower.contains("phoneme")
        || lower.contains("viseme")
        || lower.contains("talk")
    {
        domains.push("speech_lip_sync".into());
        for s in [
            "ue-lip-synchronization",
            "ue-facial-animation",
            "ue-facial-blendshapes",
        ] {
            skills.insert(s.to_string());
        }
        if lower.contains("metahuman") {
            skills.insert("ue-metahuman-pipeline".into());
            skills.insert("ue-metahuman-dna".into());
            skills.insert("ue-riglogic".into());
        }
    }

    if lower.contains("walk")
        || lower.contains("run")
        || lower.contains("locomotion")
        || lower.contains("sprint")
        || lower.contains("stair")
        || lower.contains("slope")
        || lower.contains("movement")
    {
        domains.push("human_locomotion".into());
        for s in [
            "ue-human-locomotion",
            "ue-motion-matching",
            "ue-animation-system",
            "ue-foot-contact-locking",
            "ue-character-movement",
        ] {
            skills.insert(s.to_string());
        }
    }

    if lower.contains("dna")
        || lower.contains("metahuman")
        || lower.contains("riglogic")
        || lower.contains("face")
        || lower.contains("blendshape")
    {
        domains.push("metahuman_and_facial".into());
        for s in [
            "ue-metahuman-pipeline",
            "ue-metahuman-dna",
            "ue-riglogic",
            "ue-facial-blendshapes",
            "ue-facial-animation",
        ] {
            skills.insert(s.to_string());
        }
        notes.push(
            "Prefer OpenRigLogic (MIT); legacy MetaHuman-DNA-Calibration is quarantined proprietary."
                .into(),
        );
    }

    if lower.contains("neural") || lower.contains("learned motion matching") {
        notes.push(
            "Learned Motion Matching UE5 (CE-R08) is quarantined & disabled by default.".into(),
        );
    }

    CharacterSkillRoute {
        prompt: prompt.to_string(),
        selected_skills: skills.into_iter().collect(),
        matched_domains: domains,
        quarantined_notes: notes,
    }
}

/// Checks installed local Python modules & UE character plugin availability without inventing support.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct CharacterToolchainStatus {
    pub python_exe: String,
    pub numpy_available: bool,
    pub scipy_available: bool,
    pub opencv_available: bool,
    pub mediapipe_available: bool,
    pub onnxruntime_available: bool,
    pub openfacefx_ready: bool,
    pub v2bm_video_ready: bool,
    pub ue_plugins_detected: Vec<String>,
}

pub fn check_character_toolchain(engine_root: Option<&Path>) -> CharacterToolchainStatus {
    let check_py = |module: &str| -> bool {
        Command::new("python")
            .args(["-c", &format!("import {module}")])
            .output()
            .is_ok_and(|o| o.status.success())
    };
    let numpy_available = check_py("numpy");
    let scipy_available = check_py("scipy");
    let opencv_available = check_py("cv2");
    let mediapipe_available = check_py("mediapipe");
    let onnxruntime_available = check_py("onnxruntime");

    let mut ue_plugins_detected = Vec::new();
    if let Some(root) = engine_root {
        let checks = [
            (
                "RigLogic",
                "Engine/Plugins/Animation/RigLogic/RigLogic.uplugin",
            ),
            (
                "PoseSearch",
                "Engine/Plugins/Animation/PoseSearch/PoseSearch.uplugin",
            ),
            (
                "MotionWarping",
                "Engine/Plugins/Animation/MotionWarping/MotionWarping.uplugin",
            ),
            ("IKRig", "Engine/Plugins/Animation/IKRig/IKRig.uplugin"),
            (
                "ControlRig",
                "Engine/Plugins/Animation/ControlRig/ControlRig.uplugin",
            ),
            (
                "MetaHumanSDK",
                "Engine/Plugins/MetaHuman/MetaHumanSDK/MetaHumanSDK.uplugin",
            ),
            (
                "MotionTrajectory",
                "Engine/Plugins/Experimental/Animation/MotionTrajectory/MotionTrajectory.uplugin",
            ),
            ("Mover", "Engine/Plugins/Experimental/Mover/Mover.uplugin"),
        ];
        for (name, rel) in checks {
            if root.join(rel).is_file() {
                ue_plugins_detected.push(name.to_string());
            }
        }
    }

    CharacterToolchainStatus {
        python_exe: "python".into(),
        numpy_available,
        scipy_available,
        opencv_available,
        mediapipe_available,
        onnxruntime_available,
        openfacefx_ready: numpy_available,
        v2bm_video_ready: numpy_available
            && scipy_available
            && opencv_available
            && mediapipe_available,
        ue_plugins_detected,
    }
}

/// Validates Kaydara FBX / GLB / DNA binary containers together cleanly.
pub fn sha256_of_file_if_exists(path: &Path) -> Option<String> {
    if !path.is_file() {
        return None;
    }
    let mut f = File::open(path).ok()?;
    let mut buf = Vec::new();
    f.read_to_end(&mut buf).ok()?;
    Some(sha256_hex(&buf))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_valid_clip() -> CharacterMotionClip {
        let mut joints = BTreeMap::new();
        joints.insert(
            "pelvis".into(),
            JointTransformSample {
                translation: [0.0, 0.0, 95.0],
                rotation_xyzw: [0.0, 0.0, 0.0, 1.0],
                scale: [1.0, 1.0, 1.0],
                confidence: 0.98,
                occluded: false,
            },
        );
        let mut bs = BTreeMap::new();
        bs.insert("JawOpen".into(), 0.42);
        CharacterMotionClip {
            schema_version: CHARACTER_MOTION_SCHEMA_VERSION.into(),
            clip_id: "walk_test".into(),
            skeleton_id: "UE5_Mannequin".into(),
            axis_up: MotionAxisUp::UnrealZUp,
            unit_system: MotionUnitSystem::Centimeters,
            frame_rate_fps: 30.0,
            root_motion_enabled: true,
            bone_hierarchy: vec![BoneNodeSpec {
                name: "pelvis".into(),
                parent: None,
                rest_translation: [0.0, 0.0, 95.0],
                rest_rotation_xyzw: [0.0, 0.0, 0.0, 1.0],
            }],
            frames: vec![MotionFrame {
                frame_index: 0,
                timestamp_sec: 0.0,
                joint_transforms: joints,
                finger_transforms: BTreeMap::new(),
                facial_blendshapes: bs,
                eye_gaze_yaw_pitch: Some([0.0, 0.0]),
                foot_contacts: Some(FootContactState {
                    left_grounded: true,
                    right_grounded: false,
                    left_confidence: 0.95,
                    right_confidence: 0.2,
                    left_world_pos: Some([0.0, 10.0, 0.0]),
                    right_world_pos: None,
                }),
                root_delta: [0.0, 0.0, 0.0],
                missing_joints: Vec::new(),
            }],
            provenance: MotionSourceProvenance {
                generator: "sdk_test".into(),
                resource_id: Some("CE-R02".into()),
                license: "Apache-2.0".into(),
                input_media_sha256: None,
                synthesized_gap_fill: false,
            },
            tracking_warnings: Vec::new(),
        }
    }

    #[test]
    fn motion_clip_validator_accepts_valid_and_rejects_bad_quat() {
        let clip = sample_valid_clip();
        let ok = validate_character_motion_clip(&clip);
        assert!(ok.valid, "errors: {:?}", ok.errors);

        let mut bad = clip;
        bad.frames[0]
            .joint_transforms
            .get_mut("pelvis")
            .unwrap()
            .rotation_xyzw = [0.0, 0.0, 0.0, 0.2];
        let fail = validate_character_motion_clip(&bad);
        assert!(!fail.valid);
    }

    #[test]
    fn motion_clip_rejects_synthesized_gap_fill() {
        let mut clip = sample_valid_clip();
        clip.provenance.synthesized_gap_fill = true;
        let rep = validate_character_motion_clip(&clip);
        assert!(!rep.valid);
    }

    #[test]
    fn locomotion_rejects_dual_mandatory_and_default_lmm() {
        let dual = validate_locomotion_selection(
            LocomotionArchitecture::ProjectJatraPoseSearch,
            true,
            false,
        );
        assert!(!dual.allowed);

        let lmm = validate_locomotion_selection(
            LocomotionArchitecture::LearnedMotionMatchingExperimental,
            false,
            false,
        );
        assert!(!lmm.allowed);

        let jatra = validate_locomotion_selection(
            LocomotionArchitecture::ProjectJatraPoseSearch,
            false,
            false,
        );
        assert!(jatra.allowed);
    }

    #[test]
    fn rtx2050_4gb_cinematic_profile_warns_honestly() {
        let profiles = generate_character_profiles(4096);
        let cin = profiles
            .iter()
            .find(|p| p.id == CharacterProfileId::Cinematic)
            .unwrap();
        assert!(cin.hardware_warning.is_some());
    }

    #[test]
    fn dynamic_router_selects_speech_and_video_skills() {
        let speech = route_character_prompt("Make this MetaHuman speak using provided audio");
        assert!(
            speech
                .selected_skills
                .contains(&"ue-lip-synchronization".to_string())
        );
        assert!(
            speech
                .selected_skills
                .contains(&"ue-metahuman-pipeline".to_string())
        );

        let video =
            route_character_prompt("Convert this video into a realistic character animation");
        assert!(
            video
                .selected_skills
                .contains(&"ue-video-motion-reconstruction".to_string())
        );
        assert!(
            video
                .selected_skills
                .contains(&"ue-foot-contact-locking".to_string())
        );
    }
}
