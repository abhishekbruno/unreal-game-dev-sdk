//! Unreal Game Development SDK advanced physics, destruction and physical
//! simulation analysis kernel.
//!
//! This crate contains original, deterministic, pure-Rust analysis algorithms
//! for planning and validating physics-driven gameplay. It is deliberately an
//! analysis/verification kernel, not a replacement physics engine: Unreal
//! Engine's native Chaos solver, Geometry Collections, Chaos Cloth/Flesh,
//! Chaos Vehicles, Physics Control, Water and Niagara Fluids remain the
//! runtime simulators. This crate answers questions the engine cannot answer
//! offline and deterministically:
//!
//! - structural connectivity, load paths, unsupported clusters and single
//!   points of failure for collapse planning (`structure`);
//! - fracture propagation, bond failure and progressive collapse prediction
//!   for destruction design (`fracture`);
//! - material property validation against an engineering reference table with
//!   derived fracture behaviour classes (`material`);
//! - physics workload and memory budget estimation for hardware tiers
//!   (`budget`);
//! - constraint/solver stability assessment and substep recommendations
//!   (`stability`);
//! - document-level physical consistency verification (`consistency`).
//!
//! All numeric results are engineering estimates for gameplay tuning. They are
//! not structural design values, not measured engine telemetry, and never a
//! substitute for in-engine validation. Every report carries a SHA-256
//! fingerprint so offline runs are reproducible and comparable.

pub mod budget;
pub mod consistency;
pub mod fracture;
pub mod material;
pub mod stability;
pub mod structure;

pub use budget::{BudgetReport, HardwareTier, PhysicsWorkload, estimate_physics_budget};
pub use consistency::{
    ConsistencyBody, ConsistencyIssue, ConsistencyReport, ConsistencyRequest, verify_consistency,
};
pub use fracture::{
    DebrisSizeStats, FractureBond, FractureFragment, FractureImpact, FractureReport,
    FractureRequest, propagate_fracture,
};
pub use material::{
    MaterialClassSummary, MaterialProfile, MaterialReport, MaterialValidateRequest,
    MaterialValidationIssue, builtin_material_table, validate_materials,
};
pub use stability::{
    StabilityConstraint, StabilityIssue, StabilityReport, StabilityRequest, check_stability,
};
pub use structure::{
    MemberFlow, StructureLoad, StructureMember, StructureNode, StructureReport, StructureRequest,
    analyze_structure,
};

/// Default gravity used when a request omits it (Earth surface gravity, m/s^2).
pub const DEFAULT_GRAVITY_MPS2: f64 = 9.81;

/// Serde default helper for the gravity field.
pub fn default_gravity() -> f64 {
    DEFAULT_GRAVITY_MPS2
}

/// Reject a request field with a workflow error.
pub fn invalid(message: &str) -> sdk_core::SdkError {
    sdk_core::SdkError::Workflow(message.into())
}

/// Require a finite number.
pub fn require_finite(name: &str, value: f64) -> sdk_core::SdkResult<()> {
    if value.is_finite() {
        Ok(())
    } else {
        Err(invalid(&format!("{name} must be finite")))
    }
}

/// Require an exclusive positive range.
pub fn require_range(name: &str, value: f64, min: f64, max: f64) -> sdk_core::SdkResult<()> {
    require_finite(name, value)?;
    if value >= min && value <= max {
        Ok(())
    } else {
        Err(invalid(&format!(
            "{name} must be within [{min}, {max}], got {value}"
        )))
    }
}
