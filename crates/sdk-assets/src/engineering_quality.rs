//! Offline evidence checks for geometry, material and maintenance captures.
use std::collections::{BTreeMap, BTreeSet};

use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Material {
    pub roughness: f64,
    pub metallic: f64,
    pub color_space: String,
    pub data_space: String,
    pub required_maps_present: bool,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Mesh {
    pub vertices_mm: Vec<[i32; 3]>,
    pub triangles: Vec<[usize; 3]>,
    pub expected_dimensions_mm: [i32; 3],
    pub tolerance_mm: i32,
    pub camera_distance_cm: u32,
    pub hero: bool,
    pub has_uvs: bool,
    pub has_collision: bool,
    pub has_lods: bool,
    pub materials: Vec<Material>,
}

#[derive(Debug, Serialize)]
pub struct MeshReport {
    pub dimensions_mm: [i32; 3],
    pub target_detail: &'static str,
    pub findings: Vec<&'static str>,
    pub human_review_required: bool,
}

pub fn inspect(mesh: Mesh) -> SdkResult<MeshReport> {
    if !(3..=100_000).contains(&mesh.vertices_mm.len())
        || !(1..=200_000).contains(&mesh.triangles.len())
        || mesh.materials.len() > 256
        || mesh
            .vertices_mm
            .iter()
            .flatten()
            .any(|v| v.unsigned_abs() > 1_000_000_000)
        || !(0..=1_000_000).contains(&mesh.tolerance_mm)
        || mesh.expected_dimensions_mm.iter().any(|&n| n < 0)
    {
        return Err(invalid(
            "mesh count, dimensions or tolerances exceed audit bounds",
        ));
    }
    let (mut min, mut max) = (mesh.vertices_mm[0], mesh.vertices_mm[0]);
    for p in &mesh.vertices_mm {
        for i in 0..3 {
            min[i] = min[i].min(p[i]);
            max[i] = max[i].max(p[i]);
        }
    }
    let dimensions_mm = std::array::from_fn(|i| max[i] - min[i]);
    let mut findings = Vec::new();
    if (0..3).any(|i| {
        dimensions_mm[i].abs_diff(mesh.expected_dimensions_mm[i]) > mesh.tolerance_mm as u32
    }) {
        findings.push("dimension_out_of_tolerance");
    }
    let mut degenerate = false;
    for &[a, b, c] in &mesh.triangles {
        if [a, b, c].into_iter().any(|i| i >= mesh.vertices_mm.len()) {
            return Err(invalid(
                "triangle index is outside the supplied vertex array",
            ));
        }
        let edge = |end: usize| {
            std::array::from_fn::<_, 3, _>(|i| {
                i128::from(mesh.vertices_mm[end][i]) - i128::from(mesh.vertices_mm[a][i])
            })
        };
        let (u, v) = (edge(b), edge(c));
        degenerate |= (0..3).all(|i| u[i] * v[(i + 1) % 3] == u[(i + 1) % 3] * v[i]);
    }
    if degenerate {
        findings.push("degenerate_geometry");
    }
    if !mesh.has_uvs {
        findings.push("uvs_missing");
    }
    if !mesh.has_collision {
        findings.push("collision_evidence_missing");
    }
    if !mesh.has_lods {
        findings.push("lod_evidence_missing");
    }
    if mesh.materials.is_empty() {
        findings.push("materials_missing");
    }
    if mesh
        .materials
        .iter()
        .any(|m| !(0.0..=1.0).contains(&m.roughness) || !(0.0..=1.0).contains(&m.metallic))
    {
        findings.push("invalid_pbr_range");
    }
    if mesh
        .materials
        .iter()
        .any(|m| m.color_space != "srgb" || m.data_space != "linear")
    {
        findings.push("material_color_space_mismatch");
    }
    if mesh.materials.iter().any(|m| !m.required_maps_present) {
        findings.push("material_maps_missing");
    }
    let target_detail = match (mesh.hero, mesh.camera_distance_cm) {
        (true, 0..=100) => "L4",
        (true, 101..=1000) => "L3",
        (_, 0..=3000) => "L2",
        _ => "L1",
    };
    if mesh.hero && mesh.triangles.len() <= 12 {
        findings.push("hero_requires_detail_evidence");
    }
    Ok(MeshReport {
        dimensions_mm,
        target_detail,
        findings,
        human_review_required: true,
    })
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct AssetRecord {
    pub id: String,
    pub content_sha256: String,
    pub references: Vec<String>,
    pub redirect_to: Option<String>,
}

#[derive(Debug, Serialize)]
pub struct MaintenanceReport {
    pub missing_references: Vec<(String, String)>,
    pub invalid_names: Vec<String>,
    pub duplicate_content: Vec<Vec<String>>,
    pub redirectors: Vec<String>,
    pub mutation_authorized: bool,
}

/// Produce findings for review. An identical hash only identifies a duplicate candidate.
pub fn review(records: Vec<AssetRecord>) -> SdkResult<MaintenanceReport> {
    if records.len() > 8192 {
        return Err(invalid("asset inventory exceeds review budget"));
    }
    let mut ids = BTreeSet::new();
    let mut by_hash = BTreeMap::<_, Vec<_>>::new();
    for asset in &records {
        if asset.id.is_empty()
            || asset.id.len() > 120
            || !ids.insert(&asset.id)
            || asset.content_sha256.len() != 64
            || !asset
                .content_sha256
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            || asset.references.len() > 64
            || asset
                .references
                .iter()
                .chain(asset.redirect_to.iter())
                .any(|s| s.is_empty() || s.len() > 120)
        {
            return Err(invalid(
                "invalid asset identifier, digest or reference budget",
            ));
        }
        by_hash
            .entry(asset.content_sha256.as_str())
            .or_default()
            .push(asset.id.clone());
    }
    let mut report = MaintenanceReport {
        missing_references: Vec::new(),
        invalid_names: Vec::new(),
        duplicate_content: by_hash
            .into_values()
            .filter(|g| g.len() > 1)
            .map(|mut g| {
                g.sort();
                g
            })
            .collect(),
        redirectors: Vec::new(),
        mutation_authorized: false,
    };
    for asset in &records {
        if !asset.id.starts_with("/Game/")
            || asset
                .id
                .split('/')
                .skip(1)
                .any(|s| s.is_empty() || !s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_'))
        {
            report.invalid_names.push(asset.id.clone());
        }
        if asset.redirect_to.is_some() {
            report.redirectors.push(asset.id.clone());
        }
        for target in asset.references.iter().chain(asset.redirect_to.iter()) {
            if !ids.contains(target) {
                if report.missing_references.len() == 8192 {
                    return Err(invalid("maintenance findings exceed reporting budget"));
                }
                report
                    .missing_references
                    .push((asset.id.clone(), target.clone()));
            }
        }
    }
    report.invalid_names.sort();
    report.redirectors.sort();
    report.missing_references.sort();
    report.missing_references.dedup();
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn hero_evidence_and_missing_references_are_reported() {
        let report = inspect(Mesh {
            vertices_mm: vec![[0; 3], [1, 0, 0], [2, 0, 0]],
            triangles: vec![[0, 1, 2]],
            expected_dimensions_mm: [100, 0, 0],
            tolerance_mm: 1,
            camera_distance_cm: 50,
            hero: true,
            has_uvs: false,
            has_collision: false,
            has_lods: false,
            materials: vec![],
        })
        .unwrap();
        assert_eq!(report.target_detail, "L4");
        assert!(report.findings.contains(&"degenerate_geometry"));
        assert!(report.findings.contains(&"hero_requires_detail_evidence"));
        let audit = review(vec![AssetRecord {
            id: "/Game/A".into(),
            content_sha256: "a".repeat(64),
            references: vec!["/Game/Missing".into()],
            redirect_to: None,
        }])
        .unwrap();
        assert_eq!(audit.missing_references.len(), 1);
        assert!(!audit.mutation_authorized);
    }
}
