//! Signed-distance-field primitives, CSG and Surface Nets isosurface extraction.
//!
//! Field convention: negative values are inside the solid, the surface is
//! `field = iso` (default 0). Units are metres.

use crate::mesh::{MeshInput, MeshReport, inspect};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

const MAX_SDF_NODES: usize = 128;
const MAX_SDF_DEPTH: usize = 12;

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(tag = "op", rename_all = "snake_case")]
pub enum SdfNode {
    Sphere {
        center: [f64; 3],
        radius: f64,
    },
    Box {
        center: [f64; 3],
        half_extents: [f64; 3],
    },
    Cylinder {
        center: [f64; 3],
        radius: f64,
        half_height: f64,
    },
    Torus {
        center: [f64; 3],
        major_radius: f64,
        minor_radius: f64,
    },
    Translate {
        offset: [f64; 3],
        child: Box<SdfNode>,
    },
    Union {
        children: Vec<SdfNode>,
    },
    Intersect {
        children: Vec<SdfNode>,
    },
    Subtract {
        base: Box<SdfNode>,
        cutter: Box<SdfNode>,
    },
}

fn finite3(value: &[f64; 3]) -> bool {
    value.iter().all(|item| item.is_finite())
}

fn validate_node(node: &SdfNode, depth: usize, counter: &mut usize) -> SdkResult<()> {
    *counter += 1;
    if *counter > MAX_SDF_NODES || depth > MAX_SDF_DEPTH {
        return Err(invalid("SDF graph exceeds node or depth limit"));
    }
    match node {
        SdfNode::Sphere { center, radius } => {
            if !finite3(center) || !radius.is_finite() || *radius <= 0.0 {
                return Err(invalid("sphere needs a finite center and positive radius"));
            }
        }
        SdfNode::Box {
            center,
            half_extents,
        } => {
            if !finite3(center)
                || !finite3(half_extents)
                || half_extents.iter().any(|item| *item <= 0.0)
            {
                return Err(invalid("box needs finite positive half extents"));
            }
        }
        SdfNode::Cylinder {
            center,
            radius,
            half_height,
        } => {
            if !finite3(center)
                || !radius.is_finite()
                || *radius <= 0.0
                || !half_height.is_finite()
                || *half_height <= 0.0
            {
                return Err(invalid("cylinder needs positive radius and half height"));
            }
        }
        SdfNode::Torus {
            center,
            major_radius,
            minor_radius,
        } => {
            if !finite3(center)
                || !major_radius.is_finite()
                || !minor_radius.is_finite()
                || *major_radius <= 0.0
                || *minor_radius <= 0.0
            {
                return Err(invalid("torus needs positive major and minor radius"));
            }
        }
        SdfNode::Translate { offset, child } => {
            if !finite3(offset) {
                return Err(invalid("translate offset must be finite"));
            }
            validate_node(child, depth + 1, counter)?;
        }
        SdfNode::Union { children } | SdfNode::Intersect { children } => {
            if children.is_empty() || children.len() > 64 {
                return Err(invalid("CSG node needs between 1 and 64 children"));
            }
            for child in children {
                validate_node(child, depth + 1, counter)?;
            }
        }
        SdfNode::Subtract { base, cutter } => {
            validate_node(base, depth + 1, counter)?;
            validate_node(cutter, depth + 1, counter)?;
        }
    }
    Ok(())
}

fn length3(value: [f64; 3]) -> f64 {
    (value[0] * value[0] + value[1] * value[1] + value[2] * value[2]).sqrt()
}

fn eval_node(node: &SdfNode, point: [f64; 3]) -> f64 {
    match node {
        SdfNode::Sphere { center, radius } => {
            length3([
                point[0] - center[0],
                point[1] - center[1],
                point[2] - center[2],
            ]) - radius
        }
        SdfNode::Box {
            center,
            half_extents,
        } => {
            let qx = (point[0] - center[0]).abs() - half_extents[0];
            let qy = (point[1] - center[1]).abs() - half_extents[1];
            let qz = (point[2] - center[2]).abs() - half_extents[2];
            let outside = length3([qx.max(0.0), qy.max(0.0), qz.max(0.0)]);
            outside + qx.max(qy.max(qz)).min(0.0)
        }
        SdfNode::Cylinder {
            center,
            radius,
            half_height,
        } => {
            let radial =
                ((point[0] - center[0]).powi(2) + (point[1] - center[1]).powi(2)).sqrt() - radius;
            let axial = (point[2] - center[2]).abs() - half_height;
            radial.max(axial).min(0.0) + (radial.max(0.0).powi(2) + axial.max(0.0).powi(2)).sqrt()
        }
        SdfNode::Torus {
            center,
            major_radius,
            minor_radius,
        } => {
            let dx = point[0] - center[0];
            let dy = point[1] - center[1];
            let dz = point[2] - center[2];
            let q = ((dx * dx + dy * dy).sqrt() - major_radius, dz);
            (q.0 * q.0 + q.1 * q.1).sqrt() - minor_radius
        }
        SdfNode::Translate { offset, child } => eval_node(
            child,
            [
                point[0] - offset[0],
                point[1] - offset[1],
                point[2] - offset[2],
            ],
        ),
        SdfNode::Union { children } => children
            .iter()
            .map(|child| eval_node(child, point))
            .fold(f64::INFINITY, f64::min),
        SdfNode::Intersect { children } => children
            .iter()
            .map(|child| eval_node(child, point))
            .fold(f64::NEG_INFINITY, f64::max),
        SdfNode::Subtract { base, cutter } => eval_node(base, point).max(-eval_node(cutter, point)),
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SdfMeshRequest {
    pub min: [f64; 3],
    pub max: [f64; 3],
    pub resolution: [usize; 3],
    #[serde(default)]
    pub iso: f64,
    pub root: SdfNode,
}

#[derive(Debug, Clone, Serialize)]
pub struct SdfMeshReport {
    pub vertex_count: usize,
    pub triangle_count: usize,
    pub node_count: usize,
    pub resolution: [usize; 3],
    pub iso: f64,
    pub sampled_cells: usize,
    pub surface_cells: usize,
    pub inspection: MeshReport,
    pub mesh: MeshInput,
}

fn inside(value: f64, iso: f64) -> bool {
    value < iso
}

/// Extract a dual grid surface (Surface Nets style) from an evaluated SDF.
pub fn mesh_sdf(request: &SdfMeshRequest) -> SdkResult<SdfMeshReport> {
    if request
        .min
        .iter()
        .chain(request.max.iter())
        .chain(std::iter::once(&request.iso))
        .any(|value| !value.is_finite())
    {
        return Err(invalid("SDF bounds and iso must be finite"));
    }
    for axis in 0..3 {
        if request.max[axis] <= request.min[axis] {
            return Err(invalid("SDF maximum must exceed minimum on every axis"));
        }
        if !(4..=96).contains(&request.resolution[axis]) {
            return Err(invalid("SDF resolution must be in 4..=96 per axis"));
        }
    }
    let mut node_count = 0usize;
    validate_node(&request.root, 0, &mut node_count)?;
    let [rx, ry, rz] = request.resolution;
    let dims = [rx + 1, ry + 1, rz + 1];
    let strides = [dims[1] * dims[2], dims[2], 1];
    let sample_index = |i: usize, j: usize, k: usize| i * strides[0] + j * strides[1] + k;
    let step = [
        (request.max[0] - request.min[0]) / rx as f64,
        (request.max[1] - request.min[1]) / ry as f64,
        (request.max[2] - request.min[2]) / rz as f64,
    ];
    let mut field = vec![0.0f64; dims[0] * dims[1] * dims[2]];
    for i in 0..dims[0] {
        let x = request.min[0] + step[0] * i as f64;
        for j in 0..dims[1] {
            let y = request.min[1] + step[1] * j as f64;
            for k in 0..dims[2] {
                let z = request.min[2] + step[2] * k as f64;
                field[sample_index(i, j, k)] = eval_node(&request.root, [x, y, z]);
            }
        }
    }
    let cell_dims = [rx, ry, rz];
    let cell_index = |i: usize, j: usize, k: usize| (i * ry + j) * rz + k;
    let mut cell_vertex = vec![u32::MAX; rx * ry * rz];
    let mut vertices: Vec<[f64; 3]> = Vec::new();
    let corner_offsets: [[usize; 3]; 8] = [
        [0, 0, 0],
        [1, 0, 0],
        [0, 1, 0],
        [1, 1, 0],
        [0, 0, 1],
        [1, 0, 1],
        [0, 1, 1],
        [1, 1, 1],
    ];
    let cube_edges: [[usize; 2]; 12] = [
        [0, 1],
        [2, 3],
        [4, 5],
        [6, 7],
        [0, 2],
        [1, 3],
        [4, 6],
        [5, 7],
        [0, 4],
        [1, 5],
        [2, 6],
        [3, 7],
    ];
    let mut surface_cells = 0usize;
    for i in 0..rx {
        for j in 0..ry {
            for k in 0..rz {
                let mut values = [0.0f64; 8];
                let mut points = [[0.0f64; 3]; 8];
                let mut mask = 0u8;
                for (corner, offset) in corner_offsets.iter().enumerate() {
                    let si = i + offset[0];
                    let sj = j + offset[1];
                    let sk = k + offset[2];
                    let value = field[sample_index(si, sj, sk)];
                    values[corner] = value;
                    points[corner] = [
                        request.min[0] + step[0] * si as f64,
                        request.min[1] + step[1] * sj as f64,
                        request.min[2] + step[2] * sk as f64,
                    ];
                    if inside(value, request.iso) {
                        mask |= 1 << corner;
                    }
                }
                if mask == 0 || mask == 0xff {
                    continue;
                }
                surface_cells += 1;
                let mut sum = [0.0f64; 3];
                let mut crossings = 0usize;
                for [a, b] in cube_edges {
                    let inside_a = (mask >> a) & 1 == 1;
                    let inside_b = (mask >> b) & 1 == 1;
                    if inside_a == inside_b {
                        continue;
                    }
                    let va = values[a];
                    let vb = values[b];
                    let denominator = vb - va;
                    let t = if denominator.abs() < 1e-15 {
                        0.5
                    } else {
                        ((request.iso - va) / denominator).clamp(0.0, 1.0)
                    };
                    for axis in 0..3 {
                        sum[axis] += points[a][axis] + (points[b][axis] - points[a][axis]) * t;
                    }
                    crossings += 1;
                }
                if crossings == 0 {
                    continue;
                }
                let vertex = [
                    sum[0] / crossings as f64,
                    sum[1] / crossings as f64,
                    sum[2] / crossings as f64,
                ];
                cell_vertex[cell_index(i, j, k)] = vertices.len() as u32;
                vertices.push(vertex);
            }
        }
    }

    let mut triangles: Vec<[u32; 3]> = Vec::new();
    let axis_names = [[0usize, 1, 2], [1, 2, 0], [2, 0, 1]];
    for &[a, b, c] in &axis_names {
        for i in 0..cell_dims[a] {
            for j in 1..cell_dims[b] {
                for k in 1..cell_dims[c] {
                    let mut sample = [0usize; 3];
                    sample[a] = i;
                    sample[b] = j;
                    sample[c] = k;
                    let value0 = field[sample_index(sample[0], sample[1], sample[2])];
                    sample[a] += 1;
                    let value1 = field[sample_index(sample[0], sample[1], sample[2])];
                    let inside0 = inside(value0, request.iso);
                    let inside1 = inside(value1, request.iso);
                    if inside0 == inside1 {
                        continue;
                    }
                    let mut cells = [[0usize; 3]; 4];
                    let offsets = [(0usize, 0usize), (1, 0), (1, 1), (0, 1)];
                    let mut valid = true;
                    for (slot, (db, dc)) in offsets.iter().enumerate() {
                        let mut cell = [0usize; 3];
                        cell[a] = i;
                        cell[b] = j - 1 + db;
                        cell[c] = k - 1 + dc;
                        cells[slot] = cell;
                    }
                    let mut quad = [0u32; 4];
                    for (slot, cell) in cells.iter().enumerate() {
                        let id = cell_vertex[cell_index(cell[0], cell[1], cell[2])];
                        if id == u32::MAX {
                            valid = false;
                            break;
                        }
                        quad[slot] = id;
                    }
                    if !valid {
                        continue;
                    }
                    if inside0 {
                        triangles.push([quad[0], quad[1], quad[2]]);
                        triangles.push([quad[0], quad[2], quad[3]]);
                    } else {
                        triangles.push([quad[0], quad[2], quad[1]]);
                        triangles.push([quad[0], quad[3], quad[2]]);
                    }
                }
            }
        }
    }
    let mesh = MeshInput {
        vertices,
        triangles,
    };
    let inspection = inspect(&mesh)?;
    Ok(SdfMeshReport {
        vertex_count: mesh.vertices.len(),
        triangle_count: mesh.triangles.len(),
        node_count,
        resolution: request.resolution,
        iso: request.iso,
        sampled_cells: rx * ry * rz,
        surface_cells,
        inspection,
        mesh,
    })
}
