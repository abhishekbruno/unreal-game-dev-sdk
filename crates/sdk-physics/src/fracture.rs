//! Fracture propagation, bond failure and progressive collapse prediction for
//! destruction design.
//!
//! A structure is modelled as fragments (rigid pieces with mass, bounding
//! radius and local strength) bonded by connections (welds, mortar, rebar
//! contact, snap joints). Impacts inject a dimensionless strain field that
//! decays exponentially with distance from the impact point; bonds break when
//! the strongest strain at either endpoint reaches the bond strength.
//!
//! When progressive collapse is enabled, fragments that lose every connection
//! to a supported/anchored fragment fall: their weight is transferred to the
//! bonds still holding them, and overloaded bonds break in waves. This mirrors
//! the support-tracing collapse logic used by real-time destruction systems
//! and is meant for *planning* debris counts, cascade depth and fragment
//! budgets before authoring a native Geometry Collection.
//!
//! Strain and strength share one dimensionless design unit so authors can tune
//! relative toughness; convert to physical units only with native calibration.

use crate::{invalid, require_finite, require_range};
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

pub const MAX_FRACTURE_FRAGMENTS: usize = 4096;
pub const MAX_FRACTURE_BONDS: usize = 16_384;
pub const MAX_FRACTURE_IMPACTS: usize = 64;
pub const MAX_CASCADE_STEPS: u32 = 512;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FractureFragment {
    /// Centre position in metres, `[x, y, z]`, Z up.
    pub position: [f64; 3],
    /// Mass in kilograms (>= 0).
    pub mass_kg: f64,
    /// Bounding radius in metres (> 0).
    pub radius_m: f64,
    /// Local fragment strength (dimensionless design units, > 0).
    pub strength: f64,
    /// True when the fragment is anchored, grounded or otherwise supported.
    pub supported: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FractureBond {
    pub a: usize,
    pub b: usize,
    /// Bond strength (same dimensionless units as fragment strength, > 0).
    pub strength: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FractureImpact {
    /// Impact centre in metres.
    pub position: [f64; 3],
    /// Influence radius in metres (> 0); strain falls off as `exp(-d / radius)`.
    pub radius_m: f64,
    /// Impact energy in joules (> 0); scales the strain field.
    pub energy_j: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct FractureRequest {
    pub fragments: Vec<FractureFragment>,
    #[serde(default)]
    pub bonds: Vec<FractureBond>,
    #[serde(default)]
    pub impacts: Vec<FractureImpact>,
    #[serde(default = "crate::default_gravity")]
    pub gravity_mps2: f64,
    /// Extra per-metre strain decay beyond the impact radius falloff.
    #[serde(default = "default_falloff")]
    pub strain_falloff_per_m: f64,
    /// Run the progressive collapse pass after impact fracturing.
    #[serde(default = "default_true")]
    pub cascade: bool,
    /// Upper bound on collapse waves (prevents runaway loops).
    #[serde(default = "default_max_cascade_steps")]
    pub max_cascade_steps: u32,
}

fn default_falloff() -> f64 {
    0.0
}
fn default_true() -> bool {
    true
}
fn default_max_cascade_steps() -> u32 {
    64
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DebrisSizeStats {
    pub min_radius_m: f64,
    pub mean_radius_m: f64,
    pub max_radius_m: f64,
    pub mean_mass_kg: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FractureReport {
    pub fragment_count: usize,
    pub bond_count: usize,
    pub impact_count: usize,
    pub bonds_broken: usize,
    pub broken_bond_indices: Vec<usize>,
    /// Fragments no longer connected to any supported fragment.
    pub fragments_dislodged: usize,
    pub dislodged_mass_kg: f64,
    /// True when a cascade wave broke at least one bond or dislodged mass.
    pub collapse_predicted: bool,
    pub cascade_steps_used: u32,
    /// Peak strain per impact at its nearest fragment.
    pub peak_strain_per_impact: Vec<f64>,
    pub debris_stats: DebrisSizeStats,
    /// Fragment radii bucketed into 8 size classes (smallest to largest).
    pub debris_size_histogram: Vec<usize>,
    pub fingerprint_sha256: String,
}

fn dist(a: [f64; 3], b: [f64; 3]) -> f64 {
    let dx = a[0] - b[0];
    let dy = a[1] - b[1];
    let dz = a[2] - b[2];
    (dx * dx + dy * dy + dz * dz).sqrt()
}

pub fn propagate_fracture(request: &FractureRequest) -> SdkResult<FractureReport> {
    let n = request.fragments.len();
    if n == 0 || n > MAX_FRACTURE_FRAGMENTS {
        return Err(invalid(&format!(
            "fragment count must be within [1, {MAX_FRACTURE_FRAGMENTS}], got {n}"
        )));
    }
    if request.bonds.len() > MAX_FRACTURE_BONDS {
        return Err(invalid(&format!(
            "bond count must be <= {MAX_FRACTURE_BONDS}, got {}",
            request.bonds.len()
        )));
    }
    if request.impacts.len() > MAX_FRACTURE_IMPACTS {
        return Err(invalid(&format!(
            "impact count must be <= {MAX_FRACTURE_IMPACTS}, got {}",
            request.impacts.len()
        )));
    }
    if request.max_cascade_steps == 0 || request.max_cascade_steps > MAX_CASCADE_STEPS {
        return Err(invalid(&format!(
            "max_cascade_steps must be within [1, {MAX_CASCADE_STEPS}]"
        )));
    }
    require_range("gravity_mps2", request.gravity_mps2, 0.01, 100.0)?;
    require_range(
        "strain_falloff_per_m",
        request.strain_falloff_per_m,
        0.0,
        10.0,
    )?;
    for (i, f) in request.fragments.iter().enumerate() {
        for (axis, &value) in f.position.iter().enumerate() {
            require_finite(&format!("fragments[{i}].position[{axis}]"), value)?;
        }
        require_range(&format!("fragments[{i}].mass_kg"), f.mass_kg, 0.0, 1.0e6)?;
        require_range(
            &format!("fragments[{i}].radius_m"),
            f.radius_m,
            1.0e-4,
            1.0e4,
        )?;
        require_range(
            &format!("fragments[{i}].strength"),
            f.strength,
            1.0e-9,
            1.0e9,
        )?;
    }
    for (i, b) in request.bonds.iter().enumerate() {
        if b.a >= n || b.b >= n {
            return Err(invalid(&format!(
                "bonds[{i}] references a missing fragment"
            )));
        }
        if b.a == b.b {
            return Err(invalid(&format!("bonds[{i}] is a self-loop")));
        }
        require_range(&format!("bonds[{i}].strength"), b.strength, 1.0e-9, 1.0e9)?;
    }
    for (i, imp) in request.impacts.iter().enumerate() {
        for (axis, &value) in imp.position.iter().enumerate() {
            require_finite(&format!("impacts[{i}].position[{axis}]"), value)?;
        }
        require_range(
            &format!("impacts[{i}].radius_m"),
            imp.radius_m,
            1.0e-3,
            1.0e5,
        )?;
        require_range(
            &format!("impacts[{i}].energy_j"),
            imp.energy_j,
            1.0e-6,
            1.0e12,
        )?;
    }

    // --- strain field from impacts ---
    let mut strain = vec![0.0f64; n];
    let mut peak_per_impact = vec![0.0f64; request.impacts.len()];
    for (k, imp) in request.impacts.iter().enumerate() {
        let mut peak = 0.0f64;
        for (i, f) in request.fragments.iter().enumerate() {
            let d = dist(imp.position, f.position);
            // energy density scale: joules spread over the influence sphere
            let scale = imp.energy_j / (4.0 * std::f64::consts::PI * imp.radius_m * imp.radius_m);
            let s = scale * (-(d / imp.radius_m)).exp() * (-request.strain_falloff_per_m * d).exp();
            strain[i] += s;
            peak = peak.max(s);
        }
        peak_per_impact[k] = peak;
    }

    // --- adjacency over bonds ---
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); n];
    for (bid, b) in request.bonds.iter().enumerate() {
        adj[b.a].push(bid);
        adj[b.b].push(bid);
    }

    let mut broken = vec![false; request.bonds.len()];
    // impact fracturing: bond breaks when the stronger endpoint strain reaches
    // the weaker of (bond strength, mean endpoint strength)
    for (bid, b) in request.bonds.iter().enumerate() {
        let endpoint = strain[b.a].max(strain[b.b]);
        let local = (request.fragments[b.a].strength + request.fragments[b.b].strength) * 0.5;
        let threshold = b.strength.min(local * 2.0);
        if endpoint >= threshold && endpoint > 0.0 {
            broken[bid] = true;
        }
    }

    // --- progressive collapse: dislodged fragments overload remaining bonds ---
    let mut cascade_steps = 0u32;
    let mut dislodged = vec![false; n];
    let mut collapse_predicted = false;
    if request.cascade {
        loop {
            // connectivity to supports through unbroken bonds
            let mut connected = vec![false; n];
            let mut queue: Vec<usize> = Vec::new();
            for (i, f) in request.fragments.iter().enumerate() {
                if f.supported {
                    connected[i] = true;
                    queue.push(i);
                }
            }
            let mut head = 0usize;
            while head < queue.len() {
                let u = queue[head];
                head += 1;
                for &bid in &adj[u] {
                    if broken[bid] {
                        continue;
                    }
                    let b = &request.bonds[bid];
                    let v = if b.a == u { b.b } else { b.a };
                    if !connected[v] {
                        connected[v] = true;
                        queue.push(v);
                    }
                }
            }
            // newly dislodged fragments add their weight to bonds that still
            // connect a dislodged fragment to a connected one
            let mut newly = Vec::new();
            for i in 0..n {
                if !connected[i] && !dislodged[i] {
                    dislodged[i] = true;
                    newly.push(i);
                }
            }
            if newly.is_empty() {
                break;
            }
            let mut broke_any = false;
            for &i in &newly {
                let weight = request.fragments[i].mass_kg * request.gravity_mps2;
                for &bid in &adj[i] {
                    if broken[bid] {
                        continue;
                    }
                    let b = &request.bonds[bid];
                    let other = if b.a == i { b.b } else { b.a };
                    if connected[other] {
                        // dimensionless load: weight normalised by fragment size
                        let load = weight / (request.fragments[i].radius_m.max(0.05) * 1.0e3);
                        if load >= b.strength {
                            broken[bid] = true;
                            broke_any = true;
                        }
                    }
                }
            }
            cascade_steps += 1;
            if broke_any {
                collapse_predicted = true;
            }
            if cascade_steps >= request.max_cascade_steps {
                break;
            }
            if !broke_any && newly.is_empty() {
                break;
            }
        }
    }

    let broken_indices: Vec<usize> = (0..request.bonds.len()).filter(|i| broken[*i]).collect();
    let fragments_dislodged = dislodged.iter().filter(|d| **d).count();
    let dislodged_mass: f64 = (0..n)
        .filter(|i| dislodged[*i])
        .map(|i| request.fragments[i].mass_kg)
        .sum();
    if fragments_dislodged > 0 {
        collapse_predicted = true;
    }

    // --- debris stats over fragments that are no longer supported-connected ---
    let debris: Vec<&FractureFragment> = (0..n)
        .filter(|i| dislodged[*i])
        .map(|i| &request.fragments[i])
        .collect();
    let debris_stats = if debris.is_empty() {
        DebrisSizeStats {
            min_radius_m: 0.0,
            mean_radius_m: 0.0,
            max_radius_m: 0.0,
            mean_mass_kg: 0.0,
        }
    } else {
        DebrisSizeStats {
            min_radius_m: debris
                .iter()
                .map(|f| f.radius_m)
                .fold(f64::INFINITY, f64::min),
            mean_radius_m: debris.iter().map(|f| f.radius_m).sum::<f64>() / debris.len() as f64,
            max_radius_m: debris.iter().map(|f| f.radius_m).fold(0.0f64, f64::max),
            mean_mass_kg: debris.iter().map(|f| f.mass_kg).sum::<f64>() / debris.len() as f64,
        }
    };
    let mut histogram = vec![0usize; 8];
    if !debris.is_empty() {
        let lo = debris_stats.min_radius_m;
        let hi = debris_stats.max_radius_m;
        let span = (hi - lo).max(1.0e-9);
        for f in &debris {
            let bucket = (((f.radius_m - lo) / span) * 8.0).floor() as usize;
            histogram[bucket.min(7)] += 1;
        }
    }

    let mut fingerprint_input = format!(
        "n={n};b={};broken={broken_indices:?};dislodged={fragments_dislodged};mass={dislodged_mass:.6};steps={cascade_steps};",
        request.bonds.len(),
    );
    for (k, p) in peak_per_impact.iter().enumerate() {
        fingerprint_input.push_str(&format!("peak{k}={p:.9};"));
    }
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(FractureReport {
        fragment_count: n,
        bond_count: request.bonds.len(),
        impact_count: request.impacts.len(),
        bonds_broken: broken_indices.len(),
        broken_bond_indices: broken_indices,
        fragments_dislodged,
        dislodged_mass_kg: round6(dislodged_mass),
        collapse_predicted,
        cascade_steps_used: cascade_steps,
        peak_strain_per_impact: peak_per_impact.iter().map(|v| round6(*v)).collect(),
        debris_stats: DebrisSizeStats {
            min_radius_m: round6(debris_stats.min_radius_m),
            mean_radius_m: round6(debris_stats.mean_radius_m),
            max_radius_m: round6(debris_stats.max_radius_m),
            mean_mass_kg: round6(debris_stats.mean_mass_kg),
        },
        debris_size_histogram: histogram,
        fingerprint_sha256: fingerprint,
    })
}

fn round6(v: f64) -> f64 {
    (v * 1.0e6).round() / 1.0e6
}
