//! Physics workload and memory budget estimation for hardware tiers.
//!
//! Coefficients are conservative *estimates* calibrated for the reference
//! development hardware (6-core/12-thread laptop CPU class, 4 GB VRAM laptop
//! GPU, 16 GB RAM). They are planning figures for choosing quality tiers,
//! iteration counts and fragment budgets before building in-engine — they are
//! never measured engine telemetry. Use native profiling (Chaos Insights,
//! Unreal Insights, `stat physics`) for measured numbers.

use crate::invalid;
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum HardwareTier {
    Low,
    Medium,
    High,
    Cinematic,
    Offline,
}

impl HardwareTier {
    pub fn as_str(&self) -> &'static str {
        match self {
            HardwareTier::Low => "low",
            HardwareTier::Medium => "medium",
            HardwareTier::High => "high",
            HardwareTier::Cinematic => "cinematic",
            HardwareTier::Offline => "offline",
        }
    }

    /// Cost multiplier relative to the reference machine at `medium`.
    fn cost_multiplier(&self) -> f64 {
        match self {
            HardwareTier::Low => 1.7,
            HardwareTier::Medium => 1.0,
            HardwareTier::High => 0.8,
            HardwareTier::Cinematic => 0.65,
            HardwareTier::Offline => 0.5,
        }
    }

    pub fn parse(value: &str) -> Option<HardwareTier> {
        match value.trim().to_ascii_lowercase().as_str() {
            "low" => Some(HardwareTier::Low),
            "medium" => Some(HardwareTier::Medium),
            "high" => Some(HardwareTier::High),
            "cinematic" => Some(HardwareTier::Cinematic),
            "offline" => Some(HardwareTier::Offline),
            _ => None,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct PhysicsWorkload {
    /// Simulated rigid bodies (Chaos), including active debris.
    #[serde(default)]
    pub rigid_bodies: u32,
    /// Physics constraints/joints active per frame.
    #[serde(default)]
    pub constraints: u32,
    /// Chaos Cloth simulated particles.
    #[serde(default)]
    pub cloth_particles: u32,
    /// Chaos Flesh simulated particles.
    #[serde(default)]
    pub flesh_particles: u32,
    /// Active destruction fragments (Geometry Collection pieces in play).
    #[serde(default)]
    pub destruction_fragments: u32,
    /// Niagara Fluids / fluid particles simulated per frame.
    #[serde(default)]
    pub fluid_particles: u32,
    /// Chaos position solver iterations per substep.
    #[serde(default = "default_position_iterations")]
    pub position_iterations: u32,
    /// Chaos velocity solver iterations per substep.
    #[serde(default = "default_velocity_iterations")]
    pub velocity_iterations: u32,
    /// Solver substeps per frame.
    #[serde(default = "default_substeps")]
    pub substeps: u32,
    /// Target frames per second for the physics budget.
    #[serde(default = "default_target_fps")]
    pub target_fps: u32,
    /// Hardware tier: `low`, `medium`, `high`, `cinematic`, `offline`.
    #[serde(default = "default_tier")]
    pub hardware_tier: String,
}

impl Default for PhysicsWorkload {
    fn default() -> Self {
        PhysicsWorkload {
            rigid_bodies: 0,
            constraints: 0,
            cloth_particles: 0,
            flesh_particles: 0,
            destruction_fragments: 0,
            fluid_particles: 0,
            position_iterations: 8,
            velocity_iterations: 4,
            substeps: 1,
            target_fps: 30,
            hardware_tier: "medium".into(),
        }
    }
}

fn default_position_iterations() -> u32 {
    8
}
fn default_velocity_iterations() -> u32 {
    4
}
fn default_substeps() -> u32 {
    1
}
fn default_target_fps() -> u32 {
    30
}
fn default_tier() -> String {
    "medium".into()
}

#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct EstimatedMs {
    pub broadphase: f64,
    pub narrowphase: f64,
    pub solve: f64,
    pub cloth: f64,
    pub flesh: f64,
    pub destruction: f64,
    pub fluid: f64,
    pub total: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BudgetReport {
    pub tier: String,
    /// Frame budget in milliseconds (`1000 / target_fps`).
    pub budget_ms: f64,
    pub estimated_ms: EstimatedMs,
    pub fits_budget: bool,
    /// Headroom (budget - total) in ms; negative when over budget.
    pub headroom_ms: f64,
    pub memory_estimate_mb: f64,
    pub recommendations: Vec<String>,
    /// Always `"estimated"`: these coefficients are planning figures, not
    /// measured telemetry.
    pub confidence: String,
    pub fingerprint_sha256: String,
}

// Per-unit costs in milliseconds on the reference machine at `medium` tier,
// per solver iteration unless noted. Estimates, not measurements.
const BROADPHASE_MS_PER_BODY: f64 = 0.00004;
const NARROWPHASE_MS_PER_BODY: f64 = 0.00012;
const SOLVE_MS_PER_BODY_PER_ITER: f64 = 0.00011;
const SOLVE_MS_PER_CONSTRAINT_PER_ITER: f64 = 0.00035;
const CLOTH_MS_PER_PARTICLE_PER_ITER: f64 = 0.00012;
const FLESH_MS_PER_PARTICLE_PER_ITER: f64 = 0.00018;
// Destruction: amortised clustering, breaking events and transform updates.
const DESTRUCTION_MS_PER_FRAGMENT: f64 = 0.008;
// Fluid: GPU-accelerated Niagara Fluids on a 4 GB laptop GPU.
const FLUID_MS_PER_PARTICLE: f64 = 0.00009;

// Memory per unit in megabytes (approximate Chaos/Niagara footprints).
const MEM_MB_PER_BODY: f64 = 0.0015;
const MEM_MB_PER_CONSTRAINT: f64 = 0.0008;
const MEM_MB_PER_CLOTH_PARTICLE: f64 = 0.0002;
const MEM_MB_PER_FLESH_PARTICLE: f64 = 0.0004;
const MEM_MB_PER_FRAGMENT: f64 = 0.004;
const MEM_MB_PER_FLUID_PARTICLE: f64 = 0.00012;

pub fn estimate_physics_budget(workload: &PhysicsWorkload) -> SdkResult<BudgetReport> {
    if workload.rigid_bodies > 100_000
        || workload.constraints > 50_000
        || workload.cloth_particles > 500_000
        || workload.flesh_particles > 500_000
        || workload.destruction_fragments > 100_000
        || workload.fluid_particles > 2_000_000
    {
        return Err(invalid(
            "workload exceeds supported estimation limits (bodies 100k, constraints 50k, particles 500k, fragments 100k, fluid 2M)",
        ));
    }
    if workload.position_iterations == 0 || workload.position_iterations > 64 {
        return Err(invalid("position_iterations must be within [1, 64]"));
    }
    if workload.velocity_iterations == 0 || workload.velocity_iterations > 64 {
        return Err(invalid("velocity_iterations must be within [1, 64]"));
    }
    if workload.substeps == 0 || workload.substeps > 16 {
        return Err(invalid("substeps must be within [1, 16]"));
    }
    if workload.target_fps == 0 || workload.target_fps > 240 {
        return Err(invalid("target_fps must be within [1, 240]"));
    }
    let tier = HardwareTier::parse(&workload.hardware_tier)
        .ok_or_else(|| invalid("hardware_tier must be one of low/medium/high/cinematic/offline"))?;
    let k = tier.cost_multiplier();
    let steps = workload.substeps as f64;
    let pos_iters = workload.position_iterations as f64;
    let vel_iters = workload.velocity_iterations as f64;

    let bodies = workload.rigid_bodies as f64;
    let constraints = workload.constraints as f64;
    let broadphase = bodies * BROADPHASE_MS_PER_BODY * steps * k;
    let narrowphase = bodies * NARROWPHASE_MS_PER_BODY * steps * k;
    let solve = (bodies * SOLVE_MS_PER_BODY_PER_ITER * (pos_iters + vel_iters)
        + constraints * SOLVE_MS_PER_CONSTRAINT_PER_ITER * (pos_iters + vel_iters))
        * steps
        * k;
    let cloth =
        workload.cloth_particles as f64 * CLOTH_MS_PER_PARTICLE_PER_ITER * pos_iters * steps * k;
    let flesh =
        workload.flesh_particles as f64 * FLESH_MS_PER_PARTICLE_PER_ITER * pos_iters * steps * k;
    let destruction = workload.destruction_fragments as f64 * DESTRUCTION_MS_PER_FRAGMENT * k;
    let fluid = workload.fluid_particles as f64 * FLUID_MS_PER_PARTICLE * k;
    let total = broadphase + narrowphase + solve + cloth + flesh + destruction + fluid;

    let memory = bodies * MEM_MB_PER_BODY
        + constraints * MEM_MB_PER_CONSTRAINT
        + workload.cloth_particles as f64 * MEM_MB_PER_CLOTH_PARTICLE
        + workload.flesh_particles as f64 * MEM_MB_PER_FLESH_PARTICLE
        + workload.destruction_fragments as f64 * MEM_MB_PER_FRAGMENT
        + workload.fluid_particles as f64 * MEM_MB_PER_FLUID_PARTICLE;

    let budget_ms = 1000.0 / workload.target_fps as f64;
    let fits = total <= budget_ms;
    let headroom = budget_ms - total;

    let mut recommendations = Vec::new();
    if !fits {
        let over = total / budget_ms;
        recommendations.push(format!(
            "workload is {over:.1}x the {tier:?} budget; reduce content or raise tier"
        ));
        if workload.position_iterations > 4 {
            recommendations.push(format!(
                "reduce position_iterations from {} to 4 (Chaos convergence is sublinear)",
                workload.position_iterations
            ));
        }
        if workload.substeps > 1 {
            recommendations
                .push("reduce substeps to 1 and compensate with CCD on fast bodies".into());
        }
        if workload.destruction_fragments > 2_000 {
            recommendations.push(
                "apply destruction LOD: sleep/cull distant fragments and bake hero debris".into(),
            );
        }
        if workload.cloth_particles + workload.flesh_particles > 20_000 {
            recommendations
                .push("reduce cloth/flesh particle counts or LOD non-hero garments".into());
        }
        if workload.fluid_particles > 100_000 {
            recommendations.push(
                "reduce Niagara Fluids particle spawn rate or cache simulated volumes".into(),
            );
        }
        if tier == HardwareTier::Low {
            recommendations.push(
                "low tier: prefer baked/cached simulation (Chaos Cache, NiagaraSimCaching) over live solve".into(),
            );
        }
    } else if headroom < budget_ms * 0.15 {
        recommendations.push(
            "headroom under 15%: expect frame spikes from break events; keep a sleep/cull budget"
                .into(),
        );
    }
    if workload.rigid_bodies > 2_000 && tier == HardwareTier::Low {
        recommendations.push("low tier: enable physics sleeping aggressively and limit active bodies via World Partition".into());
    }

    let fingerprint_input = format!(
        "bodies={};constraints={};cloth={};flesh={};frag={};fluid={};pi={};vi={};sub={};fps={};tier={};total={total:.6};",
        workload.rigid_bodies,
        workload.constraints,
        workload.cloth_particles,
        workload.flesh_particles,
        workload.destruction_fragments,
        workload.fluid_particles,
        workload.position_iterations,
        workload.velocity_iterations,
        workload.substeps,
        workload.target_fps,
        tier.as_str(),
    );
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(BudgetReport {
        tier: tier.as_str().into(),
        budget_ms: (budget_ms * 1.0e4).round() / 1.0e4,
        estimated_ms: EstimatedMs {
            broadphase: (broadphase * 1.0e4).round() / 1.0e4,
            narrowphase: (narrowphase * 1.0e4).round() / 1.0e4,
            solve: (solve * 1.0e4).round() / 1.0e4,
            cloth: (cloth * 1.0e4).round() / 1.0e4,
            flesh: (flesh * 1.0e4).round() / 1.0e4,
            destruction: (destruction * 1.0e4).round() / 1.0e4,
            fluid: (fluid * 1.0e4).round() / 1.0e4,
            total: (total * 1.0e4).round() / 1.0e4,
        },
        fits_budget: fits,
        headroom_ms: (headroom * 1.0e4).round() / 1.0e4,
        memory_estimate_mb: (memory * 1.0e2).round() / 1.0e2,
        recommendations,
        confidence: "estimated".into(),
        fingerprint_sha256: fingerprint,
    })
}
