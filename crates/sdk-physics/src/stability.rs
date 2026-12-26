//! Constraint and solver stability assessment.
//!
//! Checks spring/rope/joint constraints for explicit-integration stability
//! (`dt * omega < 2`), XPBD compliance/substep sizing, damping ratio, mass
//! ratio convergence risk and recommends substep counts. These are the
//! numerical guards that keep Chaos/Physics Control/rope setups from jittering,
//! exploding or converging slowly — assessed offline before tuning in-engine.

use crate::{invalid, require_finite, require_range};
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

pub const MAX_STABILITY_CONSTRAINTS: usize = 4096;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StabilityConstraint {
    /// `"spring"`, `"rope"`, `"joint"` or `"contact"`.
    pub kind: String,
    /// Stiffness in N/m (spring/rope) or N/rad equivalent (joint); > 0.
    pub stiffness: f64,
    /// Damping coefficient in N*s/m (>= 0).
    #[serde(default)]
    pub damping: f64,
    /// Mass of body A in kg (> 0).
    pub mass_a_kg: f64,
    /// Mass of body B in kg (> 0).
    pub mass_b_kg: f64,
    /// Rest length in metres (>= 0; ropes/joints).
    #[serde(default)]
    pub rest_length_m: f64,
    /// XPBD compliance (s^2/kg); 0 means "use stiffness" for the check.
    #[serde(default)]
    pub compliance: f64,
    /// Maximum allowed mass ratio between connected bodies.
    #[serde(default = "default_mass_ratio")]
    pub max_mass_ratio: f64,
}

fn default_mass_ratio() -> f64 {
    10.0
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct StabilityRequest {
    pub constraints: Vec<StabilityConstraint>,
    /// Frame timestep in seconds (> 0, <= 0.1).
    pub timestep_s: f64,
    /// Solver substeps per frame (>= 1).
    #[serde(default = "default_substeps")]
    pub substeps: u32,
    #[serde(default = "crate::default_gravity")]
    pub gravity_mps2: f64,
}

fn default_substeps() -> u32 {
    1
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StabilityIssue {
    pub index: usize,
    pub kind: String,
    /// `"error"` or `"warning"`.
    pub severity: String,
    pub message: String,
    pub recommendation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StabilityReport {
    pub constraint_count: usize,
    pub timestep_s: f64,
    pub substeps: u32,
    pub effective_substep_s: f64,
    pub stable: bool,
    pub error_count: usize,
    pub warning_count: usize,
    pub issues: Vec<StabilityIssue>,
    /// Per-constraint natural frequency in Hz (0 when not applicable).
    pub natural_frequency_hz: Vec<f64>,
    /// Recommended substeps so the stiffest constraint stays stable.
    pub recommended_substeps: u32,
    pub fingerprint_sha256: String,
}

pub fn check_stability(request: &StabilityRequest) -> SdkResult<StabilityReport> {
    if request.constraints.len() > MAX_STABILITY_CONSTRAINTS {
        return Err(invalid(&format!(
            "constraint count must be <= {MAX_STABILITY_CONSTRAINTS}"
        )));
    }
    require_range("timestep_s", request.timestep_s, 1.0e-5, 0.1)?;
    if request.substeps == 0 || request.substeps > 64 {
        return Err(invalid("substeps must be within [1, 64]"));
    }
    require_range("gravity_mps2", request.gravity_mps2, 0.01, 100.0)?;

    let dt_sub = request.timestep_s / request.substeps as f64;
    let mut issues: Vec<StabilityIssue> = Vec::new();
    let mut freqs: Vec<f64> = Vec::with_capacity(request.constraints.len());
    let mut worst_omega: f64 = 0.0;

    for (i, c) in request.constraints.iter().enumerate() {
        let kind = c.kind.trim().to_ascii_lowercase();
        if !matches!(kind.as_str(), "spring" | "rope" | "joint" | "contact") {
            return Err(invalid(&format!(
                "constraints[{i}].kind must be spring/rope/joint/contact, got '{}'",
                c.kind
            )));
        }
        require_finite(&format!("constraints[{i}].stiffness"), c.stiffness)?;
        require_range(
            &format!("constraints[{i}].stiffness"),
            c.stiffness,
            1.0e-9,
            1.0e12,
        )?;
        require_range(&format!("constraints[{i}].damping"), c.damping, 0.0, 1.0e9)?;
        require_range(
            &format!("constraints[{i}].mass_a_kg"),
            c.mass_a_kg,
            1.0e-6,
            1.0e7,
        )?;
        require_range(
            &format!("constraints[{i}].mass_b_kg"),
            c.mass_b_kg,
            1.0e-6,
            1.0e7,
        )?;
        require_range(
            &format!("constraints[{i}].rest_length_m"),
            c.rest_length_m,
            0.0,
            1.0e6,
        )?;
        require_range(
            &format!("constraints[{i}].compliance"),
            c.compliance,
            0.0,
            1.0,
        )?;
        require_range(
            &format!("constraints[{i}].max_mass_ratio"),
            c.max_mass_ratio,
            1.0,
            1.0e4,
        )?;

        let mu = (c.mass_a_kg * c.mass_b_kg) / (c.mass_a_kg + c.mass_b_kg);
        let omega = (c.stiffness / mu).sqrt();
        let freq_hz = omega / (2.0 * std::f64::consts::PI);
        freqs.push((freq_hz * 1.0e3).round() / 1.0e3);
        worst_omega = worst_omega.max(omega);

        // explicit stability: dt_sub * omega < 2
        let margin = dt_sub * omega;
        if margin >= 2.0 {
            issues.push(StabilityIssue {
                index: i,
                kind: kind.clone(),
                severity: "error".into(),
                message: format!(
                    "unstable: dt_sub*omega = {margin:.2} >= 2 (omega = {omega:.1} rad/s at dt_sub = {dt_sub:.2e} s)"
                ),
                recommendation: "increase substeps, lower stiffness, or switch to an implicit/XPBD formulation".into(),
            });
        } else if margin > 1.2 {
            issues.push(StabilityIssue {
                index: i,
                kind: kind.clone(),
                severity: "warning".into(),
                message: format!("marginal stability: dt_sub*omega = {margin:.2} (limit 2.0)"),
                recommendation: "add one substep of headroom for solver jitter".into(),
            });
        }

        // damping ratio zeta = c / (2 * sqrt(k * mu))
        if c.damping > 0.0 {
            let zeta = c.damping / (2.0 * (c.stiffness * mu).sqrt());
            if zeta > 1.0 {
                issues.push(StabilityIssue {
                    index: i,
                    kind: kind.clone(),
                    severity: "warning".into(),
                    message: format!("overdamped: damping ratio {zeta:.2} > 1"),
                    recommendation: "reduce damping for springier response or accept slow settling"
                        .into(),
                });
            } else if zeta < 0.02 && kind == "spring" {
                issues.push(StabilityIssue {
                    index: i,
                    kind: kind.clone(),
                    severity: "warning".into(),
                    message: format!(
                        "underdamped: damping ratio {zeta:.3} risks visible oscillation"
                    ),
                    recommendation: "raise damping toward zeta ~ 0.3 for gameplay springs".into(),
                });
            }
        }

        // XPBD compliance vs substep: alpha_tilde = dt_sub^2 / compliance
        if c.compliance > 0.0 {
            let alpha = dt_sub * dt_sub / c.compliance;
            if alpha > 1.0 {
                issues.push(StabilityIssue {
                    index: i,
                    kind: kind.clone(),
                    severity: "warning".into(),
                    message: format!(
                        "XPBD compliance too soft for substep: alpha_tilde = {alpha:.2} > 1 (stiff constraint at this dt)"
                    ),
                    recommendation: "increase substeps or raise compliance toward dt_sub^2".into(),
                });
            }
        }

        // mass ratio convergence risk
        let ratio = c.mass_a_kg.max(c.mass_b_kg) / c.mass_a_kg.min(c.mass_b_kg);
        if ratio > c.max_mass_ratio {
            issues.push(StabilityIssue {
                index: i,
                kind: kind.clone(),
                severity: "warning".into(),
                message: format!(
                    "mass ratio {ratio:.1}:1 exceeds {}; iterative solvers converge poorly",
                    c.max_mass_ratio
                ),
                recommendation: "rebalance masses, use compounds, or raise solver iterations"
                    .into(),
            });
        }

        if kind == "rope" && c.rest_length_m <= 0.0 {
            issues.push(StabilityIssue {
                index: i,
                kind: kind.clone(),
                severity: "error".into(),
                message: "rope constraint requires rest_length_m > 0".into(),
                recommendation: "set a positive rest length".into(),
            });
        }
    }

    let error_count = issues.iter().filter(|x| x.severity == "error").count();
    let warning_count = issues.len() - error_count;
    let stable = error_count == 0;

    // recommended substeps: keep dt_sub * omega <= 0.8 for the stiffest constraint
    let mut recommended = request.substeps;
    if worst_omega > 0.0 {
        let dt_max = 0.8 / worst_omega;
        let needed = (request.timestep_s / dt_max).ceil() as u32;
        recommended = needed.clamp(1, 64);
    }

    let mut fingerprint_input = format!(
        "constraints={};dt={};sub={};stable={stable};errors={error_count};warnings={warning_count};recommended={recommended};",
        request.constraints.len(),
        request.timestep_s,
        request.substeps,
    );
    for (i, f) in freqs.iter().enumerate() {
        fingerprint_input.push_str(&format!("f{i}={f:.6};"));
    }
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(StabilityReport {
        constraint_count: request.constraints.len(),
        timestep_s: request.timestep_s,
        substeps: request.substeps,
        effective_substep_s: (dt_sub * 1.0e9).round() / 1.0e9,
        stable,
        error_count,
        warning_count,
        issues,
        natural_frequency_hz: freqs,
        recommended_substeps: recommended,
        fingerprint_sha256: fingerprint,
    })
}
