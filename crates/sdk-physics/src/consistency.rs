//! Document-level physical consistency verification for physics authoring
//! passes: mass/density plausibility, friction/restitution ranges, duplicate
//! names and total mass budgets.
//!
//! This is the pre-flight check run before handing a physics document to the
//! native engine: it catches the mistakes that cause jitter, tunnelling,
//! floating-point blow-ups and budget overruns, without needing the editor.

use crate::{invalid, require_range};
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

pub const MAX_CONSISTENCY_BODIES: usize = 2048;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ConsistencyBody {
    pub name: String,
    /// Mass in kilograms (> 0 for simulated bodies; 0 is allowed only for
    /// kinematic/static bodies flagged via `kinematic`).
    pub mass_kg: f64,
    /// Bounding dimensions in metres `[x, y, z]`, each > 0.
    pub dimensions_m: [f64; 3],
    /// Optional expected density in kg/m^3 for a mass-vs-bounding-volume
    /// cross-check.
    #[serde(default)]
    pub density_kg_m3: Option<f64>,
    /// Coefficient of restitution (0..1).
    pub restitution: f64,
    /// Static friction coefficient (0..2).
    pub friction_static: f64,
    /// Dynamic friction coefficient (0..2, <= static).
    pub friction_dynamic: f64,
    /// True for kinematic/static bodies (mass may be 0).
    #[serde(default)]
    pub kinematic: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ConsistencyRequest {
    pub bodies: Vec<ConsistencyBody>,
    /// Optional total simulated mass budget in kg.
    #[serde(default)]
    pub total_mass_budget_kg: Option<f64>,
    #[serde(default = "crate::default_gravity")]
    pub gravity_mps2: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ConsistencyIssue {
    pub body: String,
    pub field: String,
    /// `"error"` or `"warning"`.
    pub severity: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ConsistencyReport {
    pub body_count: usize,
    pub total_mass_kg: f64,
    pub heaviest_body: Option<String>,
    pub mass_density_mismatches: usize,
    pub error_count: usize,
    pub warning_count: usize,
    pub issues: Vec<ConsistencyIssue>,
    /// `"consistent"`, `"warnings"` or `"errors"`.
    pub verdict: String,
    pub fingerprint_sha256: String,
}

pub fn verify_consistency(request: &ConsistencyRequest) -> SdkResult<ConsistencyReport> {
    if request.bodies.is_empty() || request.bodies.len() > MAX_CONSISTENCY_BODIES {
        return Err(invalid(&format!(
            "body count must be within [1, {MAX_CONSISTENCY_BODIES}]"
        )));
    }
    if let Some(budget) = request.total_mass_budget_kg {
        require_range("total_mass_budget_kg", budget, 0.0, 1.0e9)?;
    }
    require_range("gravity_mps2", request.gravity_mps2, 0.01, 100.0)?;

    let mut issues: Vec<ConsistencyIssue> = Vec::new();
    let mut total_mass = 0.0f64;
    let mut heaviest: Option<(String, f64)> = None;
    let mut mismatches = 0usize;
    let mut seen_names: Vec<String> = Vec::new();

    for (i, b) in request.bodies.iter().enumerate() {
        let name = if b.name.trim().is_empty() {
            format!("#{i}")
        } else {
            b.name.trim().to_string()
        };
        let mut push = |field: &str, severity: &str, message: String| {
            issues.push(ConsistencyIssue {
                body: name.clone(),
                field: field.into(),
                severity: severity.into(),
                message,
            });
        };

        if seen_names.iter().any(|n| n == &name) {
            push("name", "warning", format!("duplicate body name '{name}'"));
        } else {
            seen_names.push(name.clone());
        }

        if b.mass_kg < 0.0 || !b.mass_kg.is_finite() {
            push("mass_kg", "error", "mass must be >= 0 and finite".into());
        } else if b.mass_kg == 0.0 && !b.kinematic {
            push(
                "mass_kg",
                "error",
                "simulated body mass must be > 0 (mark kinematic bodies explicitly)".into(),
            );
        }
        for (axis, &value) in b.dimensions_m.iter().enumerate() {
            if !require_range(&format!("dimensions_m[{axis}]"), value, 1.0e-4, 1.0e5).is_ok() {
                push(
                    "dimensions_m",
                    "error",
                    format!("dimension[{axis}] must be within [1e-4, 1e5] m"),
                );
            }
        }
        if let Some(density) = b.density_kg_m3 {
            require_range("density_kg_m3", density, 1.0, 2.5e4)?;
            if b.mass_kg > 0.0 {
                let volume = b.dimensions_m[0] * b.dimensions_m[1] * b.dimensions_m[2];
                let expected = density * volume;
                if expected > 0.0 {
                    let deviation = (b.mass_kg - expected).abs() / expected;
                    if deviation > 0.75 {
                        mismatches += 1;
                        push(
                            "mass_kg",
                            "warning",
                            format!(
                                "mass {:.2} kg deviates {:.0}% from density*bounding-box volume ({expected:.2} kg); bounding boxes overestimate for non-convex shapes",
                                b.mass_kg,
                                deviation * 100.0
                            ),
                        );
                    }
                }
            }
        }
        if !require_range("restitution", b.restitution, 0.0, 1.0).is_ok() {
            push(
                "restitution",
                "error",
                "restitution must be within [0, 1]".into(),
            );
        }
        if !require_range("friction_static", b.friction_static, 0.0, 2.0).is_ok() {
            push(
                "friction_static",
                "error",
                "static friction must be within [0, 2]".into(),
            );
        }
        if !require_range("friction_dynamic", b.friction_dynamic, 0.0, 2.0).is_ok() {
            push(
                "friction_dynamic",
                "error",
                "dynamic friction must be within [0, 2]".into(),
            );
        }
        if b.friction_dynamic > b.friction_static + 1.0e-9 {
            push(
                "friction_dynamic",
                "warning",
                "dynamic friction exceeds static friction".into(),
            );
        }
        if b.restitution > 0.9 && b.mass_kg > 1.0e5 {
            push(
                "restitution",
                "warning",
                "very bouncy very heavy body: expect solver energy issues".into(),
            );
        }

        if !b.kinematic {
            total_mass += b.mass_kg;
            match &heaviest {
                Some((_, m)) if *m >= b.mass_kg => {}
                _ => heaviest = Some((name.clone(), b.mass_kg)),
            }
        }
    }

    if let Some(budget) = request.total_mass_budget_kg
        && total_mass > budget
    {
        issues.push(ConsistencyIssue {
            body: "(total)".into(),
            field: "total_mass_kg".into(),
            severity: "warning".into(),
            message: format!(
                "total simulated mass {total_mass:.1} kg exceeds budget {budget:.1} kg"
            ),
        });
    }

    let error_count = issues.iter().filter(|x| x.severity == "error").count();
    let warning_count = issues.len() - error_count;
    let verdict = if error_count > 0 {
        "errors"
    } else if warning_count > 0 {
        "warnings"
    } else {
        "consistent"
    };

    let mut fingerprint_input = format!(
        "bodies={};mass={total_mass:.6};mismatches={mismatches};errors={error_count};warnings={warning_count};verdict={verdict};",
        request.bodies.len(),
    );
    for x in &issues {
        fingerprint_input.push_str(&format!("{}:{}:{};", x.body, x.field, x.severity));
    }
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(ConsistencyReport {
        body_count: request.bodies.len(),
        total_mass_kg: (total_mass * 1.0e3).round() / 1.0e3,
        heaviest_body: heaviest.map(|(n, _)| n),
        mass_density_mismatches: mismatches,
        error_count,
        warning_count,
        issues,
        verdict: verdict.into(),
        fingerprint_sha256: fingerprint,
    })
}
