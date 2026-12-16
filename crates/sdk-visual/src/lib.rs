pub mod quality_gate;
pub use quality_gate::*;

use chrono::{DateTime, Utc};
use sdk_assets::verify_disk_package;
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::path::Path;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum ArtStyle {
    Realistic,
    Photorealistic,
    Stylized,
    Historical,
    Urban,
    Industrial,
    Military,
    Natural,
    Fantasy,
    SciFi,
    Archviz,
    OpenWorld,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct EnvironmentalSpec {
    pub project_name: String,
    pub style: ArtStyle,
    pub artistic_direction: String,
    pub architectural_language: String,
    pub environmental_context: String,
    pub real_world_scale_cm_per_unit: f32,
    pub geometry_complexity: String,
    pub material_palette: Vec<String>,
    pub lighting_direction: String,
    pub storytelling_elements: Vec<String>,
    pub performance_budget_fps: f64,
    pub visual_acceptance_criteria: Vec<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum MaterialClass {
    PaintedMetal,
    BrushedMetal,
    RustedSteel,
    Aluminum,
    Concrete,
    Asphalt,
    Brick,
    Wood,
    Glass,
    Plastic,
    Rubber,
    Fabric,
    Stone,
    Soil,
    Mud,
    Water,
    Vegetation,
    Ceramic,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct MaterialSpec {
    pub name: String,
    pub style: ArtStyle,
    pub material_class: MaterialClass,
    pub metallic: f32,
    pub roughness_min: f32,
    pub roughness_max: f32,
    pub emissive_strength: f32,
    pub has_normal_map: bool,
    pub has_orm_map: bool,
    pub imperfection_layers: Vec<String>,
    pub depth_technique: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MaterialValidationResult {
    pub name: String,
    pub valid: bool,
    pub errors: Vec<String>,
    pub warnings: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OwnedActorRecord {
    pub label: String,
    pub asset_path: Option<String>,
    pub owner: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AssetOwnershipManifest {
    pub project_name: String,
    pub managed_tag: String,
    pub actors: Vec<OwnedActorRecord>,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct VisualCritiqueIssue {
    pub category: String,
    pub severity: String,
    pub observation: String,
    pub remediation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct VisualRubricScore {
    pub geometry_and_structural_detail: u8, // /20
    pub material_and_surface_realism: u8,   // /20
    pub lighting_and_shadows: u8,           // /15
    pub architectural_accuracy: u8,         // /10
    pub atmospheric_rendering: u8,          // /10
    pub environmental_storytelling: u8,     // /5
    pub visual_composition: u8,             // /10
    pub image_reconstruction_quality: u8,   // /5
    pub performance_and_stability: u8,      // /5
}

impl VisualRubricScore {
    pub fn total(&self) -> u16 {
        u16::from(self.geometry_and_structural_detail)
            + u16::from(self.material_and_surface_realism)
            + u16::from(self.lighting_and_shadows)
            + u16::from(self.architectural_accuracy)
            + u16::from(self.atmospheric_rendering)
            + u16::from(self.environmental_storytelling)
            + u16::from(self.visual_composition)
            + u16::from(self.image_reconstruction_quality)
            + u16::from(self.performance_and_stability)
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScreenshotEvidenceItem {
    pub angle: String,
    pub path: String,
    pub exists: bool,
    pub size_bytes: u64,
    pub sha256: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VisualEvidenceReport {
    pub directory: String,
    pub screenshot_count: usize,
    pub multi_angle_verified: bool,
    pub items: Vec<ScreenshotEvidenceItem>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VisualComparisonReport {
    pub before_count: usize,
    pub after_count: usize,
    pub before_total_bytes: u64,
    pub after_total_bytes: u64,
    pub matched_angles: Vec<String>,
    pub valid: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct VisualCertificationInput {
    pub project_name: String,
    pub spec: EnvironmentalSpec,
    pub materials: Vec<MaterialSpec>,
    pub evidence_dir: String,
    pub measured_native_fps: f64,
    pub agent_rubric: VisualRubricScore,
    pub critique_issues: Vec<VisualCritiqueIssue>,
    pub human_rating_out_of_10: Option<f32>,
    pub human_accepted: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VisualCertificationReport {
    pub generated_at: DateTime<Utc>,
    pub project_name: String,
    pub automated_validation_passed: bool,
    pub material_failures: Vec<String>,
    pub multi_angle_evidence_verified: bool,
    pub meets_performance_floor: bool,
    pub agent_score_total: u16,
    pub agent_rating_out_of_10: f32,
    pub human_rating_out_of_10: Option<f32>,
    pub human_accepted: bool,
    pub status: String,
    pub open_critique_issues: Vec<VisualCritiqueIssue>,
}

/// Validates a 10-point environmental art direction specification.
pub fn validate_environmental_spec(spec: &EnvironmentalSpec) -> SdkResult<()> {
    if spec.project_name.trim().is_empty()
        || spec.artistic_direction.trim().is_empty()
        || spec.architectural_language.trim().is_empty()
        || spec.environmental_context.trim().is_empty()
        || spec.lighting_direction.trim().is_empty()
    {
        return Err(SdkError::Workflow(
            "environmental spec is missing required art-direction fields".into(),
        ));
    }
    if spec.real_world_scale_cm_per_unit <= 0.0 {
        return Err(SdkError::Workflow(
            "real_world_scale_cm_per_unit must be positive".into(),
        ));
    }
    if spec.material_palette.is_empty() || spec.visual_acceptance_criteria.is_empty() {
        return Err(SdkError::Workflow(
            "environmental spec requires material_palette and visual_acceptance_criteria".into(),
        ));
    }
    Ok(())
}

/// Validates a material specification against PBR rules and art-style context.
pub fn validate_material_spec(spec: &MaterialSpec) -> MaterialValidationResult {
    let mut errors = Vec::new();
    let mut warnings = Vec::new();

    if !(0.0..=1.0).contains(&spec.metallic) {
        errors.push(format!("metallic {} outside [0.0, 1.0]", spec.metallic));
    }
    if !(0.0..=1.0).contains(&spec.roughness_min)
        || !(0.0..=1.0).contains(&spec.roughness_max)
        || spec.roughness_min > spec.roughness_max
    {
        errors.push(format!(
            "invalid roughness range [{}, {}]",
            spec.roughness_min, spec.roughness_max
        ));
    }

    let is_dielectric = matches!(
        spec.material_class,
        MaterialClass::Concrete
            | MaterialClass::Asphalt
            | MaterialClass::Brick
            | MaterialClass::Wood
            | MaterialClass::Glass
            | MaterialClass::Plastic
            | MaterialClass::Rubber
            | MaterialClass::Fabric
            | MaterialClass::Stone
            | MaterialClass::Soil
            | MaterialClass::Mud
            | MaterialClass::Water
            | MaterialClass::Vegetation
            | MaterialClass::Ceramic
    );
    if is_dielectric && spec.metallic > 0.12 {
        errors.push(format!(
            "dielectric material {:?} has non-physical metallic {}",
            spec.material_class, spec.metallic
        ));
    }

    let is_metal = matches!(
        spec.material_class,
        MaterialClass::BrushedMetal | MaterialClass::Aluminum
    );
    if is_metal && spec.metallic < 0.75 {
        warnings.push(format!(
            "bare metal {:?} has low metallic {}; expected >= 0.75",
            spec.material_class, spec.metallic
        ));
    }

    let realistic_context = !matches!(
        spec.style,
        ArtStyle::Stylized | ArtStyle::Fantasy | ArtStyle::SciFi
    );
    if realistic_context {
        if (spec.roughness_max - spec.roughness_min) < 0.04
            && spec.material_class != MaterialClass::Glass
        {
            errors.push("realistic material has uniform roughness without variation".into());
        }
        if !spec.has_normal_map && spec.material_class != MaterialClass::Water {
            errors.push("realistic material lacks normal map detail".into());
        }
        if !spec.has_orm_map && spec.imperfection_layers.is_empty() {
            errors.push("realistic material lacks ORM/imperfection data".into());
        }
        if spec.emissive_strength > 3.5 {
            errors.push(format!(
                "excessive emissive strength {:.2} for realistic environment (cap 3.5)",
                spec.emissive_strength
            ));
        }
    }

    MaterialValidationResult {
        name: spec.name.clone(),
        valid: errors.is_empty(),
        errors,
        warnings,
    }
}

/// Guards against destructive scene-clearing operations that would delete user-owned actors.
pub fn check_destructive_clear_guard(
    manifest: &AssetOwnershipManifest,
    target_labels: &[String],
    operator_approved: bool,
) -> SdkResult<()> {
    let sdk_owned: BTreeSet<&str> = manifest
        .actors
        .iter()
        .filter(|a| a.owner == "sdk")
        .map(|a| a.label.as_str())
        .collect();
    let unmanaged: Vec<&str> = target_labels
        .iter()
        .map(String::as_str)
        .filter(|lbl| !sdk_owned.contains(lbl))
        .collect();
    if !unmanaged.is_empty() && !operator_approved {
        return Err(SdkError::SecurityViolation(format!(
            "refusing to delete user/unmanaged actors without approval: {:?}",
            unmanaged
        )));
    }
    Ok(())
}

/// Scans a screenshot directory and enforces multi-angle visual evidence (>= 3 distinct PNG/JPG captures).
pub fn inspect_visual_evidence(dir: &Path) -> SdkResult<VisualEvidenceReport> {
    if !dir.is_dir() {
        return Err(SdkError::Workflow(format!(
            "visual evidence directory missing: {}",
            dir.display()
        )));
    }
    let mut items = Vec::new();
    let mut entries: Vec<_> = std::fs::read_dir(dir)?
        .flatten()
        .map(|e| e.path())
        .filter(|p| {
            p.is_file()
                && p.extension().and_then(|e| e.to_str()).is_some_and(|e| {
                    matches!(e.to_ascii_lowercase().as_str(), "png" | "jpg" | "jpeg")
                })
        })
        .collect();
    entries.sort();

    for p in entries {
        let info = verify_disk_package(&p)?;
        let angle = p
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("unknown")
            .to_string();
        items.push(ScreenshotEvidenceItem {
            angle,
            path: info.path,
            exists: info.exists,
            size_bytes: info.size_bytes,
            sha256: info.sha256,
        });
    }

    let valid_count = items
        .iter()
        .filter(|i| i.exists && i.size_bytes > 1024)
        .count();
    Ok(VisualEvidenceReport {
        directory: dir.display().to_string(),
        screenshot_count: items.len(),
        multi_angle_verified: valid_count >= 3,
        items,
    })
}

/// Compares before and after screenshot evidence folders.
pub fn compare_before_after(
    before_dir: &Path,
    after_dir: &Path,
) -> SdkResult<VisualComparisonReport> {
    let before = inspect_visual_evidence(before_dir)?;
    let after = inspect_visual_evidence(after_dir)?;
    let before_angles: BTreeSet<String> = before.items.iter().map(|i| i.angle.clone()).collect();
    let matched_angles: Vec<String> = after
        .items
        .iter()
        .filter(|i| before_angles.contains(&i.angle))
        .map(|i| i.angle.clone())
        .collect();
    Ok(VisualComparisonReport {
        before_count: before.screenshot_count,
        after_count: after.screenshot_count,
        before_total_bytes: before.items.iter().map(|i| i.size_bytes).sum(),
        after_total_bytes: after.items.iter().map(|i| i.size_bytes).sum(),
        matched_angles,
        valid: before.multi_angle_verified && after.multi_angle_verified,
    })
}

/// Certifies automated visual checks separately from human acceptance.
pub fn certify_visual_quality(
    input: &VisualCertificationInput,
) -> SdkResult<VisualCertificationReport> {
    validate_environmental_spec(&input.spec)?;
    let mut material_failures = Vec::new();
    for m in &input.materials {
        let res = validate_material_spec(m);
        if !res.valid {
            material_failures.push(format!("{}: {}", m.name, res.errors.join("; ")));
        }
    }
    let evidence = inspect_visual_evidence(Path::new(&input.evidence_dir))?;
    let meets_perf = input.measured_native_fps >= input.spec.performance_budget_fps;
    let automated_ok = material_failures.is_empty() && evidence.multi_angle_verified && meets_perf;
    let total = input.agent_rubric.total();
    let agent_rating = (f32::from(total)) / 10.0;
    let status = if automated_ok
        && input.human_accepted
        && input.human_rating_out_of_10.is_some_and(|r| r >= 8.0)
    {
        "HUMAN_AND_AUTOMATED_CERTIFIED"
    } else if automated_ok {
        "AUTOMATED_VERIFIED_AWAITING_HUMAN_ACCEPTANCE"
    } else {
        "FAILED_AUTOMATED_GATES"
    };

    Ok(VisualCertificationReport {
        generated_at: Utc::now(),
        project_name: input.project_name.clone(),
        automated_validation_passed: automated_ok,
        material_failures,
        multi_angle_evidence_verified: evidence.multi_angle_verified,
        meets_performance_floor: meets_perf,
        agent_score_total: total,
        agent_rating_out_of_10: agent_rating,
        human_rating_out_of_10: input.human_rating_out_of_10,
        human_accepted: input.human_accepted,
        status: status.into(),
        open_critique_issues: input.critique_issues.clone(),
    })
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct AtmosphereWeatherSpec {
    pub name: String,
    pub style: ArtStyle,
    pub weather_state: String,
    pub time_of_day_hours: f32,
    pub solar_kelvin: f32,
    pub global_fog_density: f32,
    pub local_fog_extinction: f32,
    pub volumetric_clouds_enabled: bool,
    pub bloom_intensity: f32,
    pub exposure_min_brightness: f32,
    pub exposure_max_brightness: f32,
    pub requires_third_party_sky_pack: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AtmosphereValidationResult {
    pub name: String,
    pub valid: bool,
    pub errors: Vec<String>,
    pub warnings: Vec<String>,
}

/// Validates atmospheric scattering, volumetric fog/cloud, weather, day/night, and exposure bounds (₹0 native policy).
pub fn validate_atmosphere_spec(spec: &AtmosphereWeatherSpec) -> AtmosphereValidationResult {
    let mut errors = Vec::new();
    let mut warnings = Vec::new();

    if spec.name.trim().is_empty() {
        errors.push("atmosphere spec name must not be empty".into());
    }
    if !(0.0..=24.0).contains(&spec.time_of_day_hours) {
        errors.push(format!(
            "time_of_day_hours {} out of valid [0.0, 24.0] range",
            spec.time_of_day_hours
        ));
    }
    if !(2400.0..=8000.0).contains(&spec.solar_kelvin) {
        errors.push(format!(
            "solar_kelvin {} out of physical [2400K, 8000K] range",
            spec.solar_kelvin
        ));
    }
    if spec.global_fog_density < 0.0 || spec.global_fog_density > 0.03 {
        errors.push(format!(
            "global_fog_density {:.4} out of readable [0.0, 0.03] range",
            spec.global_fog_density
        ));
    }
    if spec.local_fog_extinction < 0.0 || spec.local_fog_extinction > 2.0 {
        errors.push(format!(
            "local_fog_extinction {:.2} out of [0.0, 2.0] range",
            spec.local_fog_extinction
        ));
    }
    if spec.bloom_intensity < 0.0 || spec.bloom_intensity > 0.5 {
        errors.push(format!(
            "bloom_intensity {:.2} exceeds physical highlight restraint cap (0.50)",
            spec.bloom_intensity
        ));
    }
    if spec.exposure_min_brightness <= 0.0
        || spec.exposure_min_brightness >= spec.exposure_max_brightness
    {
        errors.push("invalid EV100 exposure clamping: min must be > 0 and < max".into());
    }
    if spec.requires_third_party_sky_pack {
        errors.push(
            "zero-cost violation: Ultra Dynamic Sky / third-party sky packs must remain optional; native UE 5.8 SkyAtmosphere/VolumetricCloud/LocalFogVolume is required".into(),
        );
    }
    if spec.volumetric_clouds_enabled && spec.global_fog_density > 0.015 {
        warnings.push(
            "dense fog paired with volumetric clouds can double-darken distant horizon silhouettes on 4 GB VRAM GPUs".into(),
        );
    }

    AtmosphereValidationResult {
        name: spec.name.clone(),
        valid: errors.is_empty(),
        errors,
        warnings,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_uniform_glossy_or_over_emissive_realistic_materials() {
        let bad = MaterialSpec {
            name: "MI_BadBlockout".into(),
            style: ArtStyle::Industrial,
            material_class: MaterialClass::Concrete,
            metallic: 0.0,
            roughness_min: 0.5,
            roughness_max: 0.5,
            emissive_strength: 8.0,
            has_normal_map: false,
            has_orm_map: false,
            imperfection_layers: vec![],
            depth_technique: "none".into(),
        };
        let res = validate_material_spec(&bad);
        assert!(!res.valid);
        assert!(res.errors.len() >= 3);
    }

    #[test]
    fn rejects_required_paid_sky_pack_or_over_dense_fog() {
        let bad = AtmosphereWeatherSpec {
            name: "PaidUdsStorm".into(),
            style: ArtStyle::Industrial,
            weather_state: "RainStorm".into(),
            time_of_day_hours: 15.5,
            solar_kelvin: 5600.0,
            global_fog_density: 0.12,
            local_fog_extinction: 3.5,
            volumetric_clouds_enabled: true,
            bloom_intensity: 1.4,
            exposure_min_brightness: 0.08,
            exposure_max_brightness: 1.6,
            requires_third_party_sky_pack: true,
        };
        let res = validate_atmosphere_spec(&bad);
        assert!(!res.valid);
        assert!(res.errors.len() >= 4);

        let good = AtmosphereWeatherSpec {
            name: "IndustrialOvercastAfternoon".into(),
            style: ArtStyle::Industrial,
            weather_state: "OvercastHaze".into(),
            time_of_day_hours: 15.5,
            solar_kelvin: 5600.0,
            global_fog_density: 0.005,
            local_fog_extinction: 0.22,
            volumetric_clouds_enabled: true,
            bloom_intensity: 0.22,
            exposure_min_brightness: 0.08,
            exposure_max_brightness: 1.4,
            requires_third_party_sky_pack: false,
        };
        assert!(validate_atmosphere_spec(&good).valid);
    }

    #[test]
    fn protects_unmanaged_user_actors_during_scene_reconciliation() {
        let manifest = AssetOwnershipManifest {
            project_name: "IndustrialRealism".into(),
            managed_tag: "SDK_MANAGED".into(),
            actors: vec![OwnedActorRecord {
                label: "SDK_Beam_01".into(),
                asset_path: None,
                owner: "sdk".into(),
            }],
        };
        assert!(
            check_destructive_clear_guard(
                &manifest,
                &["SDK_Beam_01".into(), "UserCustomHero".into()],
                false
            )
            .is_err()
        );
        assert!(check_destructive_clear_guard(&manifest, &["SDK_Beam_01".into()], false).is_ok());
    }

    #[test]
    fn certification_never_claims_human_acceptance_without_operator_input() {
        let tmp = tempfile::tempdir().unwrap();
        for n in ["exterior.png", "hall.png", "corridor.png"] {
            std::fs::write(tmp.path().join(n), vec![0u8; 2048]).unwrap();
        }
        let report = certify_visual_quality(&VisualCertificationInput {
            project_name: "IndustrialRealism".into(),
            spec: EnvironmentalSpec {
                project_name: "IndustrialRealism".into(),
                style: ArtStyle::Industrial,
                artistic_direction: "Grounded weathered industrial".into(),
                architectural_language: "Steel portal frame".into(),
                environmental_context: "Heavy machinery outpost".into(),
                real_world_scale_cm_per_unit: 1.0,
                geometry_complexity: "High modular".into(),
                material_palette: vec!["BrushedSteel".into(), "WeatheredConcrete".into()],
                lighting_direction: "Motivated industrial fixtures + overcast daylight".into(),
                storytelling_elements: vec!["Oil stains".into(), "Cable trays".into()],
                performance_budget_fps: 40.0,
                visual_acceptance_criteria: vec!["8/10 human score".into()],
            },
            materials: vec![MaterialSpec {
                name: "MI_BrushedSteel".into(),
                style: ArtStyle::Industrial,
                material_class: MaterialClass::BrushedMetal,
                metallic: 0.9,
                roughness_min: 0.22,
                roughness_max: 0.44,
                emissive_strength: 0.0,
                has_normal_map: true,
                has_orm_map: true,
                imperfection_layers: vec!["scratches".into(), "edge_wear".into()],
                depth_technique: "normal+orm".into(),
            }],
            evidence_dir: tmp.path().display().to_string(),
            measured_native_fps: 48.0,
            agent_rubric: VisualRubricScore {
                geometry_and_structural_detail: 17,
                material_and_surface_realism: 17,
                lighting_and_shadows: 13,
                architectural_accuracy: 9,
                atmospheric_rendering: 8,
                environmental_storytelling: 4,
                visual_composition: 9,
                image_reconstruction_quality: 4,
                performance_and_stability: 5,
            },
            critique_issues: vec![],
            human_rating_out_of_10: None,
            human_accepted: false,
        })
        .unwrap();
        assert!(report.automated_validation_passed);
        assert!(!report.human_accepted);
        assert_eq!(
            report.status,
            "AUTOMATED_VERIFIED_AWAITING_HUMAN_ACCEPTANCE"
        );
    }
}
