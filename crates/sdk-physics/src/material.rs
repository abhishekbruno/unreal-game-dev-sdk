//! Material-dependent physics: an engineering reference table plus validation
//! of author-supplied material profiles.
//!
//! The built-in table covers the material classes that dominate gameplay
//! physics (wood, glass, concrete, steel, ice, rubber, soil, mud, sand, snow,
//! stone, brick). Values are order-of-magnitude engineering approximations for
//! gameplay tuning and fracture planning — they are *not* structural design
//! values and must not be used for real construction calculations.
//!
//! Validation checks ranges, cross-field consistency (dynamic vs static
//! friction, dry vs wet, brittle vs tensile/compressive ratio, wave-speed
//! plausibility from `sqrt(E / rho)`) and derives a fracture behaviour class
//! plus an estimated specific fracture energy `K_IC^2 / (2 E)` (J/m^3, plane
//! stress) for impact damage tuning.

use crate::{invalid, require_finite, require_range};
use sdk_core::SdkResult;
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MaterialProfile {
    /// Lowercase identifier, e.g. `"pine_wood"`.
    pub name: String,
    /// Density in kg/m^3.
    pub density_kg_m3: f64,
    /// Young's modulus in pascals.
    pub youngs_modulus_pa: f64,
    /// Compressive strength in pascals (>= 0; 0 for fluids/granular).
    pub compressive_strength_pa: f64,
    /// Tensile strength in pascals (>= 0; near 0 for brittle/granular).
    pub tensile_strength_pa: f64,
    /// Shear strength in pascals (>= 0).
    pub shear_strength_pa: f64,
    /// Plane-strain fracture toughness `K_IC` in MPa*sqrt(m) (>= 0).
    pub fracture_toughness_mpa_sqrtm: f64,
    /// Static friction coefficient, dry (0..2).
    pub friction_static: f64,
    /// Dynamic friction coefficient, dry (0..2, <= static).
    pub friction_dynamic: f64,
    /// Static friction coefficient, wet (0..2).
    pub friction_static_wet: f64,
    /// Coefficient of restitution (0..1).
    pub restitution: f64,
    /// Mohs hardness approximation (0..10).
    pub mohs_hardness: f64,
    /// True for brittle materials (glass, ice, stone): fail with little
    /// plastic deformation. False for ductile/tough materials.
    pub brittle: bool,
    /// True for granular/packings materials (sand, snow, soil): they displace
    /// and compact instead of fracturing as continua.
    #[serde(default)]
    pub granular: bool,
    /// True for porous materials that absorb water (wood, soil, snow, brick).
    #[serde(default)]
    pub porous: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MaterialValidateRequest {
    pub materials: Vec<MaterialProfile>,
    /// Include the built-in reference table in the report (default true).
    #[serde(default = "default_true")]
    pub include_table: bool,
}

fn default_true() -> bool {
    true
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MaterialValidationIssue {
    pub material: String,
    pub field: String,
    /// `"error"` or `"warning"`.
    pub severity: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MaterialClassSummary {
    pub name: String,
    /// Derived behaviour class: `shatter`, `crack`, `splinter`, `crush`,
    /// `deform`, `bounce`, `displace`, `compact` or `extrude`.
    pub fracture_mode: String,
    /// Estimated specific fracture energy in J/m^3 (`K_IC^2 / (2E)`, plane
    /// stress). 0 for granular materials.
    pub specific_fracture_energy_j_m3: f64,
    /// Estimated elastic wave speed `sqrt(E / rho)` in m/s.
    pub wave_speed_mps: f64,
    /// Tensile/compressive strength ratio (1.0 when compression is 0).
    pub tension_compression_ratio: f64,
    /// Wet/dry static friction ratio (1.0 when dry friction is 0).
    pub wet_dry_friction_ratio: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MaterialReport {
    pub material_count: usize,
    pub error_count: usize,
    pub warning_count: usize,
    pub issues: Vec<MaterialValidationIssue>,
    pub classes: Vec<MaterialClassSummary>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub table: Option<Vec<MaterialProfile>>,
    pub fingerprint_sha256: String,
}

/// The built-in reference table. Values are gameplay-tuning approximations.
pub fn builtin_material_table() -> Vec<MaterialProfile> {
    let mut v = Vec::new();
    macro_rules! mat {
        (
            $name:expr, $rho:expr, $e:expr, $comp:expr, $tens:expr, $shear:expr,
            $kic:expr, $fs:expr, $fd:expr, $fsw:expr, $rest:expr, $mohs:expr,
            $brittle:expr, $granular:expr, $porous:expr
        ) => {
            v.push(MaterialProfile {
                name: $name.into(),
                density_kg_m3: $rho,
                youngs_modulus_pa: $e,
                compressive_strength_pa: $comp,
                tensile_strength_pa: $tens,
                shear_strength_pa: $shear,
                fracture_toughness_mpa_sqrtm: $kic,
                friction_static: $fs,
                friction_dynamic: $fd,
                friction_static_wet: $fsw,
                restitution: $rest,
                mohs_hardness: $mohs,
                brittle: $brittle,
                granular: $granular,
                porous: $porous,
            })
        };
    }
    mat!(
        "pine_wood",
        500.0,
        1.0e10,
        4.0e7,
        8.0e7,
        1.0e7,
        0.6,
        0.4,
        0.3,
        0.3,
        0.35,
        2.0,
        false,
        false,
        true
    );
    mat!(
        "oak_wood", 700.0, 1.2e10, 5.0e7, 9.5e7, 1.2e7, 0.7, 0.45, 0.35, 0.35, 0.35, 2.4, false,
        false, true
    );
    mat!(
        "glass", 2500.0, 7.0e10, 1.0e9, 5.0e7, 4.0e7, 0.75, 0.4, 0.4, 0.3, 0.55, 5.5, true, false,
        false
    );
    mat!(
        "concrete", 2400.0, 3.0e10, 3.0e7, 3.0e6, 5.0e6, 1.0, 0.65, 0.55, 0.5, 0.3, 3.0, true,
        false, false
    );
    mat!(
        "steel", 7850.0, 2.0e11, 2.5e8, 4.0e8, 1.4e8, 60.0, 0.6, 0.5, 0.4, 0.5, 5.0, false, false,
        false
    );
    mat!(
        "ice", 917.0, 9.0e9, 1.0e7, 1.5e6, 2.0e6, 0.12, 0.1, 0.05, 0.05, 0.3, 1.5, true, false,
        false
    );
    mat!(
        "rubber", 1200.0, 1.0e7, 2.0e7, 1.5e7, 5.0e6, 5.0, 1.0, 0.8, 0.7, 0.8, 2.0, false, false,
        false
    );
    mat!(
        "dry_soil", 1600.0, 2.0e7, 2.0e5, 0.0, 1.0e5, 0.0, 0.6, 0.5, 0.45, 0.2, 1.5, false, true,
        true
    );
    mat!(
        "wet_mud", 1700.0, 5.0e6, 5.0e4, 0.0, 2.0e4, 0.0, 0.35, 0.25, 0.2, 0.05, 1.0, false, true,
        true
    );
    mat!(
        "sand", 1600.0, 1.5e7, 1.0e5, 0.0, 5.0e4, 0.0, 0.6, 0.55, 0.5, 0.2, 1.5, false, true, false
    );
    mat!(
        "snow", 350.0, 5.0e6, 5.0e4, 0.0, 2.0e4, 0.0, 0.4, 0.3, 0.3, 0.3, 1.5, false, true, true
    );
    mat!(
        "granite", 2700.0, 5.0e10, 2.0e8, 1.0e7, 3.0e7, 1.5, 0.6, 0.5, 0.45, 0.3, 6.5, true, false,
        false
    );
    mat!(
        "brick", 1900.0, 1.0e10, 2.5e7, 2.0e6, 3.0e6, 0.4, 0.7, 0.6, 0.55, 0.3, 3.0, true, false,
        true
    );
    v
}

fn issue(material: &str, field: &str, severity: &str, message: &str) -> MaterialValidationIssue {
    MaterialValidationIssue {
        material: material.into(),
        field: field.into(),
        severity: severity.into(),
        message: message.into(),
    }
}

fn derive_fracture_mode(m: &MaterialProfile) -> String {
    if m.granular {
        return if m.porous && m.friction_static_wet < 0.3 {
            "extrude".into()
        } else if m.name.contains("snow") {
            "compact".into()
        } else {
            "displace".into()
        };
    }
    if m.restitution >= 0.7 && m.youngs_modulus_pa < 1.0e8 {
        return "bounce".into();
    }
    let ratio = if m.compressive_strength_pa > 0.0 {
        m.tensile_strength_pa / m.compressive_strength_pa
    } else {
        1.0
    };
    if m.brittle {
        if ratio < 0.15 {
            "shatter".into()
        } else if ratio < 0.5 {
            "crack".into()
        } else {
            "crush".into()
        }
    } else if ratio > 0.8 && m.porous {
        "splinter".into()
    } else {
        "deform".into()
    }
}

pub fn validate_materials(request: &MaterialValidateRequest) -> SdkResult<MaterialReport> {
    if request.materials.len() > 256 {
        return Err(invalid("material count must be <= 256"));
    }
    let table = builtin_material_table();
    let mut issues: Vec<MaterialValidationIssue> = Vec::new();
    let mut classes: Vec<MaterialClassSummary> = Vec::new();

    for m in &request.materials {
        let name = m.name.trim();
        if name.is_empty() {
            issues.push(issue(
                "(empty)",
                "name",
                "error",
                "material name must not be empty",
            ));
            continue;
        }
        let check =
            |field: &str, ok: bool, message: &str, issues: &mut Vec<MaterialValidationIssue>| {
                if !ok {
                    issues.push(issue(name, field, "error", message));
                }
            };
        let rho_ok = require_finite("density", m.density_kg_m3).is_ok()
            && m.density_kg_m3 > 0.0
            && m.density_kg_m3 < 2.5e4;
        check(
            "density_kg_m3",
            rho_ok,
            "density must be within (0, 25000) kg/m^3",
            &mut issues,
        );

        let e_ok = require_finite("E", m.youngs_modulus_pa).is_ok()
            && m.youngs_modulus_pa > 0.0
            && m.youngs_modulus_pa < 1.0e12;
        check(
            "youngs_modulus_pa",
            e_ok,
            "Young's modulus must be within (0, 1e12) Pa",
            &mut issues,
        );

        for (field, value) in [
            ("compressive_strength_pa", m.compressive_strength_pa),
            ("tensile_strength_pa", m.tensile_strength_pa),
            ("shear_strength_pa", m.shear_strength_pa),
        ] {
            let ok = require_finite(field, value).is_ok() && (0.0..1.0e10).contains(&value);
            check(
                field,
                ok,
                "strength must be within [0, 1e10) Pa",
                &mut issues,
            );
            if !ok {}
        }
        let kic_ok = require_finite("K_IC", m.fracture_toughness_mpa_sqrtm).is_ok()
            && m.fracture_toughness_mpa_sqrtm >= 0.0
            && m.fracture_toughness_mpa_sqrtm < 1.0e4;
        check(
            "fracture_toughness_mpa_sqrtm",
            kic_ok,
            "K_IC must be within [0, 1e4) MPa*sqrt(m)",
            &mut issues,
        );

        let fs_ok = require_range("friction_static", m.friction_static, 0.0, 2.0).is_ok();
        check(
            "friction_static",
            fs_ok,
            "static friction must be within [0, 2]",
            &mut issues,
        );

        let fd_ok = require_range("friction_dynamic", m.friction_dynamic, 0.0, 2.0).is_ok();
        check(
            "friction_dynamic",
            fd_ok,
            "dynamic friction must be within [0, 2]",
            &mut issues,
        );

        let fsw_ok = require_range("friction_static_wet", m.friction_static_wet, 0.0, 2.0).is_ok();
        check(
            "friction_static_wet",
            fsw_ok,
            "wet static friction must be within [0, 2]",
            &mut issues,
        );

        let rest_ok = require_range("restitution", m.restitution, 0.0, 1.0).is_ok();
        check(
            "restitution",
            rest_ok,
            "restitution must be within [0, 1]",
            &mut issues,
        );

        let mohs_ok = require_range("mohs_hardness", m.mohs_hardness, 0.0, 10.0).is_ok();
        check(
            "mohs_hardness",
            mohs_ok,
            "Mohs hardness must be within [0, 10]",
            &mut issues,
        );

        // cross-field consistency (warnings only)
        if fs_ok && fd_ok && m.friction_dynamic > m.friction_static + 1.0e-9 {
            issues.push(issue(
                name,
                "friction_dynamic",
                "warning",
                "dynamic friction exceeds static friction",
            ));
        }
        if fs_ok && fsw_ok && m.friction_static_wet > m.friction_static + 1.0e-9 && !m.granular {
            issues.push(issue(
                name,
                "friction_static_wet",
                "warning",
                "wet friction exceeds dry friction (expected for most non-granular materials)",
            ));
        }
        if rho_ok && e_ok {
            let wave = (m.youngs_modulus_pa / m.density_kg_m3).sqrt();
            if !(50.0..2.0e4).contains(&wave) {
                issues.push(issue(
                    name,
                    "youngs_modulus_pa",
                    "warning",
                    &format!(
                        "implied wave speed {wave:.1} m/s is implausible for a solid (50..20000 m/s)"
                    ),
                ));
            }
        }
        if rho_ok
            && e_ok
            && m.brittle
            && !m.granular
            && m.tensile_strength_pa > m.compressive_strength_pa * 3.0
            && m.compressive_strength_pa > 0.0
        {
            issues.push(issue(
                name,
                "tensile_strength_pa",
                "warning",
                "brittle material with tensile strength far above compression is unusual",
            ));
        }

        let specific_energy = if m.granular
            || m.fracture_toughness_mpa_sqrtm <= 0.0
            || !e_ok
            || m.youngs_modulus_pa <= 0.0
        {
            0.0
        } else {
            // G_c = K_IC^2 / E (plane stress); K_IC in MPa*sqrt(m) -> Pa*sqrt(m)
            let kic_pa = m.fracture_toughness_mpa_sqrtm * 1.0e6;
            kic_pa * kic_pa / (2.0 * m.youngs_modulus_pa)
        };
        let wave_speed = if rho_ok && e_ok {
            (m.youngs_modulus_pa / m.density_kg_m3).sqrt()
        } else {
            0.0
        };
        let ratio = if m.compressive_strength_pa > 0.0 {
            m.tensile_strength_pa / m.compressive_strength_pa
        } else {
            1.0
        };
        let wet_ratio = if m.friction_static > 0.0 {
            m.friction_static_wet / m.friction_static
        } else {
            1.0
        };
        classes.push(MaterialClassSummary {
            name: name.into(),
            fracture_mode: derive_fracture_mode(m),
            specific_fracture_energy_j_m3: (specific_energy * 1.0e6).round() / 1.0e6,
            wave_speed_mps: (wave_speed * 1.0e3).round() / 1.0e3,
            tension_compression_ratio: (ratio * 1.0e4).round() / 1.0e4,
            wet_dry_friction_ratio: (wet_ratio * 1.0e4).round() / 1.0e4,
        });
    }

    let error_count = issues.iter().filter(|i| i.severity == "error").count();
    let warning_count = issues.len() - error_count;
    let mut fingerprint_input = format!(
        "materials={};errors={error_count};warnings={warning_count};",
        request.materials.len()
    );
    for c in &classes {
        fingerprint_input.push_str(&format!(
            "{}:{}:{:.6};",
            c.name, c.fracture_mode, c.specific_fracture_energy_j_m3
        ));
    }
    let fingerprint = sha256_hex(fingerprint_input.as_bytes());

    Ok(MaterialReport {
        material_count: request.materials.len(),
        error_count,
        warning_count,
        issues,
        classes,
        table: request.include_table.then_some(table),
        fingerprint_sha256: fingerprint,
    })
}
