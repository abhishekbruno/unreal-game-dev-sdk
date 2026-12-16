use chrono::{DateTime, Utc};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::path::Path;

use crate::{
    AtmosphereWeatherSpec, MaterialSpec, inspect_visual_evidence, validate_atmosphere_spec,
    validate_material_spec,
};

/// Individual asset deliverability metrics verified in Blender/Unreal.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct DeliverableAssetCheck {
    pub asset_name: String,
    pub lod_count: u32,
    pub collision_hull_count: u32,
    pub uv_channels: u32,
    pub non_manifold_edges: u32,
    pub degenerate_triangles: u32,
    pub max_ground_gap_cm: f32,
    pub weighted_normals_applied: bool,
    pub fbx_or_glb_verified: bool,
}

/// Physical lighting, exposure, occlusion, and reconstruction metrics for a level.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct SceneRenderingCheck {
    pub physical_light_units_explicit: bool,
    pub light_kelvin_min: f32,
    pub light_kelvin_max: f32,
    pub unbound_ppv_present: bool,
    pub exposure_range_warning: bool,
    pub ambient_occlusion_levels: u32,
    pub double_occlusion_detected: bool,
    pub contact_shadow_length: f32,
    pub contact_shadows_enabled: bool,
    pub temporal_reconstruction_method: String,
    pub temporal_artifacts_detected: bool,
    pub target_native_fps: f32,
    pub measured_native_fps: f32,
    pub measured_vram_mb: u64,
    pub vram_budget_mb: u64,
}

/// Full input payload for the 13-dimension Expert Visual Quality Gate.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct ExpertQualityGateInput {
    pub project_name: String,
    pub iteration: u32,
    pub max_iterations: u32,
    pub baseline_project_name: String,
    pub baseline_human_rating_out_of_10: f32,
    pub target_rating_out_of_10: f32,
    pub evidence_dir: String,
    pub materials: Vec<MaterialSpec>,
    pub atmosphere: AtmosphereWeatherSpec,
    pub assets: Vec<DeliverableAssetCheck>,
    pub rendering: SceneRenderingCheck,
    #[serde(default)]
    pub human_rating_out_of_10: Option<f32>,
    #[serde(default)]
    pub human_accepted: bool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum GateVerdict {
    Pass,
    Warn,
    Fail,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct DimensionEvaluation {
    pub dimension: String,
    pub verdict: GateVerdict,
    pub score: u8,
    pub max_score: u8,
    pub finding: String,
    pub corrective_action: Option<String>,
}

/// Bounded iterative corrective plan produced by the Expert Visual Quality Gate.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct ExpertQualityGateReport {
    pub generated_at: DateTime<Utc>,
    pub project_name: String,
    pub iteration: u32,
    pub max_iterations: u32,
    pub refinement_budget_remaining: u32,
    pub baseline_project_name: String,
    pub baseline_rating_out_of_10: f32,
    pub target_rating_out_of_10: f32,
    pub overall_verdict: GateVerdict,
    pub score_total: u16,
    pub max_score_total: u16,
    pub rating_out_of_10: f32,
    pub beats_baseline: bool,
    pub meets_target_score: bool,
    pub human_rating_out_of_10: Option<f32>,
    pub human_accepted: bool,
    pub certification_status: String,
    pub dimensions: Vec<DimensionEvaluation>,
    pub corrective_actions: Vec<String>,
}

/// Evaluates all 13 Expert Visual Quality Gate criteria with bounded refinement guidance.
pub fn evaluate_expert_quality_gate(
    input: &ExpertQualityGateInput,
) -> SdkResult<ExpertQualityGateReport> {
    if input.max_iterations == 0 || input.iteration == 0 || input.iteration > input.max_iterations {
        return Err(SdkError::Workflow(format!(
            "invalid bounded iteration state {}/{} (must be within 1..={})",
            input.iteration, input.max_iterations, input.max_iterations
        )));
    }
    let evidence = inspect_visual_evidence(Path::new(&input.evidence_dir))?;
    let atmo_res = validate_atmosphere_spec(&input.atmosphere);

    let mut dims = Vec::with_capacity(13);

    // 1. Geometry defects (weight 10)
    let bad_geo: Vec<String> = input
        .assets
        .iter()
        .filter(|a| a.non_manifold_edges > 0 || a.degenerate_triangles > 0)
        .map(|a| {
            format!(
                "{} (non_manifold={}, degen={})",
                a.asset_name, a.non_manifold_edges, a.degenerate_triangles
            )
        })
        .collect();
    dims.push(if input.assets.is_empty() {
        DimensionEvaluation {
            dimension: "geometry_defects".into(),
            verdict: GateVerdict::Warn,
            score: 6,
            max_score: 10,
            finding: "no deliverable asset metrics supplied".into(),
            corrective_action: Some("Run bx_audit / mesh hygiene report before final gate".into()),
        }
    } else if bad_geo.is_empty() {
        DimensionEvaluation {
            dimension: "geometry_defects".into(),
            verdict: GateVerdict::Pass,
            score: 9,
            max_score: 10,
            finding: format!(
                "{} audited meshes have 0 non-manifold/degenerate faces",
                input.assets.len()
            ),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "geometry_defects".into(),
            verdict: GateVerdict::Fail,
            score: 3,
            max_score: 10,
            finding: format!("geometry defects found: {}", bad_geo.join(", ")),
            corrective_action: Some(
                "Clean non-manifold edges & degenerate tris via bx_audit / bmesh dissolve".into(),
            ),
        }
    });

    // 2. Surface smoothness (weight 8)
    let unsmoothed: Vec<&str> = input
        .assets
        .iter()
        .filter(|a| !a.weighted_normals_applied)
        .map(|a| a.asset_name.as_str())
        .collect();
    dims.push(if unsmoothed.is_empty() && !input.assets.is_empty() {
        DimensionEvaluation {
            dimension: "surface_smoothness".into(),
            verdict: GateVerdict::Pass,
            score: 7,
            max_score: 8,
            finding: "WeightedNormal / clean beveled shading verified across props".into(),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "surface_smoothness".into(),
            verdict: GateVerdict::Warn,
            score: 4,
            max_score: 8,
            finding: format!("missing weighted normals on: {:?}", unsmoothed),
            corrective_action: Some(
                "Apply WeightedNormal (keep_sharp=True) on hard-surface bevels".into(),
            ),
        }
    });

    // 3. Structural accuracy (weight 8)
    let floating: Vec<String> = input
        .assets
        .iter()
        .filter(|a| a.max_ground_gap_cm.abs() > 1.0)
        .map(|a| format!("{} (gap={}cm)", a.asset_name, a.max_ground_gap_cm))
        .collect();
    dims.push(if floating.is_empty() && !input.assets.is_empty() {
        DimensionEvaluation {
            dimension: "structural_accuracy".into(),
            verdict: GateVerdict::Pass,
            score: 7,
            max_score: 8,
            finding: "All audited structural props rest grounded within <=1.0cm".into(),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "structural_accuracy".into(),
            verdict: GateVerdict::Fail,
            score: 3,
            max_score: 8,
            finding: format!("floating or sunken meshes detected: {:?}", floating),
            corrective_action: Some("Snap Z pivot / plinth base to floor slab Z=0.0".into()),
        }
    });

    // 4. Material response (weight 10)
    let mat_errs: Vec<String> = input
        .materials
        .iter()
        .filter_map(|m| {
            let r = validate_material_spec(m);
            if r.valid {
                None
            } else {
                Some(format!("{}: {}", m.name, r.errors.join("; ")))
            }
        })
        .collect();
    dims.push(if mat_errs.is_empty() && !input.materials.is_empty() {
        DimensionEvaluation {
            dimension: "material_response".into(),
            verdict: GateVerdict::Pass,
            score: 9,
            max_score: 10,
            finding: format!(
                "All {} PBR materials pass metallic/roughness/normal/ORM checks",
                input.materials.len()
            ),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "material_response".into(),
            verdict: GateVerdict::Fail,
            score: 4,
            max_score: 10,
            finding: format!("PBR material validation failures: {}", mat_errs.join(" | ")),
            corrective_action: Some(
                "Fix uniform roughness, missing normals, or out-of-range metallic values".into(),
            ),
        }
    });

    // 5. Physical light intensity (weight 8)
    let kelvin_ok =
        input.rendering.light_kelvin_min >= 1800.0 && input.rendering.light_kelvin_max <= 9000.0;
    dims.push(
        if input.rendering.physical_light_units_explicit && kelvin_ok {
            DimensionEvaluation {
                dimension: "physical_light_intensity".into(),
                verdict: GateVerdict::Pass,
                score: 7,
                max_score: 8,
                finding: format!(
                    "Explicit physical light units ({:.0}K..{:.0}K)",
                    input.rendering.light_kelvin_min, input.rendering.light_kelvin_max
                ),
                corrective_action: None,
            }
        } else {
            DimensionEvaluation {
                dimension: "physical_light_intensity".into(),
                verdict: GateVerdict::Warn,
                score: 4,
                max_score: 8,
                finding: "Light units missing or non-physical Kelvin temperatures".into(),
                corrective_action: Some(
                    "Configure Lux/Candela/Lumens and 2400K-7500K practical/solar temps".into(),
                ),
            }
        },
    );

    // 6. Camera exposure (weight 8)
    dims.push(if input.rendering.unbound_ppv_present && !input.rendering.exposure_range_warning {
        DimensionEvaluation {
            dimension: "camera_exposure".into(),
            verdict: GateVerdict::Pass,
            score: 7,
            max_score: 8,
            finding: "Unbound PostProcessVolume present with zero exposure-range warnings".into(),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "camera_exposure".into(),
            verdict: GateVerdict::Fail,
            score: 2,
            max_score: 8,
            finding: "Missing unbound PostProcessVolume or EV100 exposure warning present".into(),
            corrective_action: Some("Enable bUnbound PostProcessVolume with calibrated Min/Max EV100 before relighting".into()),
        }
    });

    // 7. Volumetric fog (weight 7)
    dims.push(if atmo_res.valid {
        DimensionEvaluation {
            dimension: "volumetric_fog".into(),
            verdict: GateVerdict::Pass,
            score: 6,
            max_score: 7,
            finding: format!(
                "Native UE atmosphere '{}' passes zero-cost & fog density checks",
                atmo_res.name
            ),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "volumetric_fog".into(),
            verdict: GateVerdict::Fail,
            score: 2,
            max_score: 7,
            finding: atmo_res.errors.join("; "),
            corrective_action: Some(
                "Reduce fog density <= 0.03 and enforce native SkyAtmosphere/LocalFogVolume".into(),
            ),
        }
    });

    // 8. Ambient occlusion (weight 7)
    dims.push(
        if input.rendering.ambient_occlusion_levels >= 1
            && !input.rendering.double_occlusion_detected
        {
            DimensionEvaluation {
                dimension: "ambient_occlusion".into(),
                verdict: GateVerdict::Pass,
                score: 6,
                max_score: 7,
                finding: format!(
                    "AO level {} active without double-darkening overlap",
                    input.rendering.ambient_occlusion_levels
                ),
                corrective_action: None,
            }
        } else {
            DimensionEvaluation {
                dimension: "ambient_occlusion".into(),
                verdict: GateVerdict::Warn,
                score: 3,
                max_score: 7,
                finding: "Missing AO levels or overlapping SSAO+material AO crushing dark corners"
                    .into(),
                corrective_action: Some(
                    "Set r.AmbientOcclusionLevels=1..2 and avoid stacked full-black baked AO"
                        .into(),
                ),
            }
        },
    );

    // 9. Contact shadows (weight 6)
    dims.push(
        if input.rendering.contact_shadows_enabled && input.rendering.contact_shadow_length >= 0.05
        {
            DimensionEvaluation {
                dimension: "contact_shadows".into(),
                verdict: GateVerdict::Pass,
                score: 5,
                max_score: 6,
                finding: format!(
                    "Contact shadows active (length={:.2})",
                    input.rendering.contact_shadow_length
                ),
                corrective_action: None,
            }
        } else {
            DimensionEvaluation {
                dimension: "contact_shadows".into(),
                verdict: GateVerdict::Warn,
                score: 2,
                max_score: 6,
                finding: "Contact shadows disabled or length < 0.05 on primary fixtures".into(),
                corrective_action: Some(
                    "Set ContactShadowLength >= 0.06 on key overhead/directional fixtures".into(),
                ),
            }
        },
    );

    // 10. Temporal instability (weight 6)
    let recon_ok = matches!(
        input
            .rendering
            .temporal_reconstruction_method
            .to_ascii_lowercase()
            .as_str(),
        "tsr" | "dlss" | "dlaa" | "fsr" | "xess" | "taa"
    );
    dims.push(
        if recon_ok && !input.rendering.temporal_artifacts_detected {
            DimensionEvaluation {
                dimension: "temporal_instability".into(),
                verdict: GateVerdict::Pass,
                score: 5,
                max_score: 6,
                finding: format!(
                    "Reconstruction '{}' stable with no reported ghosting/VSM shimmer",
                    input.rendering.temporal_reconstruction_method
                ),
                corrective_action: None,
            }
        } else {
            DimensionEvaluation {
                dimension: "temporal_instability".into(),
                verdict: GateVerdict::Warn,
                score: 3,
                max_score: 6,
                finding: "Temporal ghosting, shimmer, or unsupported anti-aliasing method".into(),
                corrective_action: Some(
                    "Enable TSR/DLSS/FSR/XeSS with history reset on teleport and check VSM cache"
                        .into(),
                ),
            }
        },
    );

    // 11. Environmental composition (weight 8)
    dims.push(if evidence.multi_angle_verified {
        DimensionEvaluation {
            dimension: "environmental_composition".into(),
            verdict: GateVerdict::Pass,
            score: 7,
            max_score: 8,
            finding: format!("Multi-angle evidence verified ({} distinct captures)", evidence.screenshot_count),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "environmental_composition".into(),
            verdict: GateVerdict::Fail,
            score: 2,
            max_score: 8,
            finding: format!("Insufficient multi-angle evidence ({} captures, need >= 3)", evidence.screenshot_count),
            corrective_action: Some("Capture >= 3 distinct camera angles covering wide hall, props, and lighting transitions".into()),
        }
    });

    // 12. Asset deliverability (weight 7)
    let undeliverable: Vec<&str> = input
        .assets
        .iter()
        .filter(|a| {
            a.lod_count < 2
                || a.collision_hull_count == 0
                || a.uv_channels == 0
                || !a.fbx_or_glb_verified
        })
        .map(|a| a.asset_name.as_str())
        .collect();
    dims.push(if undeliverable.is_empty() && !input.assets.is_empty() {
        DimensionEvaluation {
            dimension: "asset_deliverability".into(),
            verdict: GateVerdict::Pass,
            score: 6,
            max_score: 7,
            finding: "LODs, convex collision hulls, UVs, and FBX/GLB headers verified".into(),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "asset_deliverability".into(),
            verdict: GateVerdict::Fail,
            score: 2,
            max_score: 7,
            finding: format!("Asset deliverability gaps on: {:?}", undeliverable),
            corrective_action: Some(
                "Generate >=2 LODs, convex UCX collision hulls, UVs, and run uesdk assets validate"
                    .into(),
            ),
        }
    });

    // 13. GPU performance (weight 7)
    let fps_ok = input.rendering.measured_native_fps >= input.rendering.target_native_fps;
    let vram_ok = input.rendering.measured_vram_mb <= input.rendering.vram_budget_mb;
    dims.push(if fps_ok && vram_ok {
        DimensionEvaluation {
            dimension: "gpu_performance".into(),
            verdict: GateVerdict::Pass,
            score: 7,
            max_score: 7,
            finding: format!(
                "{:.2} native FPS (target >= {:.1}) within {} MB / {} MB VRAM",
                input.rendering.measured_native_fps,
                input.rendering.target_native_fps,
                input.rendering.measured_vram_mb,
                input.rendering.vram_budget_mb
            ),
            corrective_action: None,
        }
    } else {
        DimensionEvaluation {
            dimension: "gpu_performance".into(),
            verdict: GateVerdict::Fail,
            score: 2,
            max_score: 7,
            finding: format!(
                "Performance budget missed: {:.2} FPS (target {:.1}), VRAM {} / {} MB",
                input.rendering.measured_native_fps,
                input.rendering.target_native_fps,
                input.rendering.measured_vram_mb,
                input.rendering.vram_budget_mb
            ),
            corrective_action: Some(
                "Drop TSR/DLSS screen percentage or tune volumetric/shadow pool size".into(),
            ),
        }
    });

    let score_total: u16 = dims.iter().map(|d| u16::from(d.score)).sum();
    let max_score_total: u16 = dims.iter().map(|d| u16::from(d.max_score)).sum();
    let rating_out_of_10 =
        ((f32::from(score_total) / f32::from(max_score_total)) * 100.0).round() / 10.0;

    let has_fail = dims.iter().any(|d| d.verdict == GateVerdict::Fail);
    let has_warn = dims.iter().any(|d| d.verdict == GateVerdict::Warn);
    let overall_verdict = if has_fail {
        GateVerdict::Fail
    } else if has_warn {
        GateVerdict::Warn
    } else {
        GateVerdict::Pass
    };

    let corrective_actions: Vec<String> = dims
        .iter()
        .filter_map(|d| {
            d.corrective_action
                .as_ref()
                .map(|a| format!("[{}] {}", d.dimension, a))
        })
        .collect();

    let beats_baseline = rating_out_of_10 > input.baseline_human_rating_out_of_10;
    let meets_target_score = rating_out_of_10 >= input.target_rating_out_of_10;
    let certification_status = if !has_fail
        && meets_target_score
        && input.human_accepted
        && input
            .human_rating_out_of_10
            .is_some_and(|r| r >= input.target_rating_out_of_10)
    {
        "EXPERT_GATE_HUMAN_AND_AUTOMATED_CERTIFIED"
    } else if !has_fail && meets_target_score {
        "EXPERT_GATE_AUTOMATED_PASS_AWAITING_HUMAN_ACCEPTANCE"
    } else {
        "EXPERT_GATE_REFINEMENT_REQUIRED"
    };

    Ok(ExpertQualityGateReport {
        generated_at: Utc::now(),
        project_name: input.project_name.clone(),
        iteration: input.iteration,
        max_iterations: input.max_iterations,
        refinement_budget_remaining: input.max_iterations.saturating_sub(input.iteration),
        baseline_project_name: input.baseline_project_name.clone(),
        baseline_rating_out_of_10: input.baseline_human_rating_out_of_10,
        target_rating_out_of_10: input.target_rating_out_of_10,
        overall_verdict,
        score_total,
        max_score_total,
        rating_out_of_10,
        beats_baseline,
        meets_target_score,
        human_rating_out_of_10: input.human_rating_out_of_10,
        human_accepted: input.human_accepted,
        certification_status: certification_status.into(),
        dimensions: dims,
        corrective_actions,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{ArtStyle, MaterialClass};
    use tempfile::tempdir;

    #[test]
    fn expert_gate_evaluates_all_13_dimensions_and_enforces_human_boundary() {
        let dir = tempdir().unwrap();
        for name in ["shot_a.png", "shot_b.png", "shot_c.png"] {
            std::fs::write(dir.path().join(name), vec![1u8; 4096]).unwrap();
        }
        let input = ExpertQualityGateInput {
            project_name: "IndustrialRealism".into(),
            iteration: 2,
            max_iterations: 4,
            baseline_project_name: "IndustrialOutpost".into(),
            baseline_human_rating_out_of_10: 6.0,
            target_rating_out_of_10: 8.0,
            evidence_dir: dir.path().display().to_string(),
            materials: vec![MaterialSpec {
                name: "MI_M_Blender_PaintedSteel".into(),
                style: ArtStyle::Industrial,
                material_class: MaterialClass::PaintedMetal,
                metallic: 0.20,
                roughness_min: 0.36,
                roughness_max: 0.64,
                emissive_strength: 0.0,
                has_normal_map: true,
                has_orm_map: true,
                imperfection_layers: vec!["rolled_sheet_grain".into()],
                depth_technique: "normal_plus_orm".into(),
            }],
            atmosphere: AtmosphereWeatherSpec {
                name: "OvercastSubstation".into(),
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
            },
            assets: vec![DeliverableAssetCheck {
                asset_name: "SM_HighPressureManifold".into(),
                lod_count: 3,
                collision_hull_count: 4,
                uv_channels: 1,
                non_manifold_edges: 0,
                degenerate_triangles: 0,
                max_ground_gap_cm: 0.0,
                weighted_normals_applied: true,
                fbx_or_glb_verified: true,
            }],
            rendering: SceneRenderingCheck {
                physical_light_units_explicit: true,
                light_kelvin_min: 3200.0,
                light_kelvin_max: 5600.0,
                unbound_ppv_present: true,
                exposure_range_warning: false,
                ambient_occlusion_levels: 2,
                double_occlusion_detected: false,
                contact_shadow_length: 0.08,
                contact_shadows_enabled: true,
                temporal_reconstruction_method: "tsr".into(),
                temporal_artifacts_detected: false,
                target_native_fps: 40.0,
                measured_native_fps: 58.86,
                measured_vram_mb: 2969,
                vram_budget_mb: 4096,
            },
            human_rating_out_of_10: None,
            human_accepted: false,
        };
        let rep = evaluate_expert_quality_gate(&input).unwrap();
        assert_eq!(rep.dimensions.len(), 13);
        assert_eq!(rep.overall_verdict, GateVerdict::Pass);
        assert!(rep.beats_baseline);
        assert!(rep.meets_target_score);
        assert!(!rep.human_accepted);
        assert_eq!(
            rep.certification_status,
            "EXPERT_GATE_AUTOMATED_PASS_AWAITING_HUMAN_ACCEPTANCE"
        );
    }
}
