//! Deterministic mesh diagnostics, welding, cluster LOD and vertex-cache reordering.
//!
//! All distances are metres. Algorithms are original Rust implementations inspired
//! by published permissive-licensed references (meshoptimizer, Manifold, CGAL
//! concepts); no third-party source is vendored.

use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};
use std::cmp::Reverse;
use std::collections::{BTreeMap, BinaryHeap, HashSet, VecDeque};

pub const MAX_MESH_VERTICES: usize = 120_000;
pub const MAX_MESH_TRIANGLES: usize = 240_000;
const AREA_EPS: f64 = 1e-14;

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

#[derive(Debug, Clone, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct MeshInput {
    pub vertices: Vec<[f64; 3]>,
    pub triangles: Vec<[u32; 3]>,
}

impl MeshInput {
    pub fn validate_structure(&self) -> SdkResult<()> {
        if self.vertices.len() > MAX_MESH_VERTICES || self.triangles.len() > MAX_MESH_TRIANGLES {
            return Err(invalid("mesh exceeds vertex or triangle limit"));
        }
        if self
            .vertices
            .iter()
            .any(|p| p.iter().any(|value| !value.is_finite()))
        {
            return Err(invalid("mesh contains a non-finite vertex"));
        }
        let vertex_count = self.vertices.len() as u32;
        if self
            .triangles
            .iter()
            .flatten()
            .any(|index| *index >= vertex_count)
        {
            return Err(invalid("mesh triangle index is out of range"));
        }
        Ok(())
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct MeshReport {
    pub vertex_count: usize,
    pub triangle_count: usize,
    pub non_degenerate_triangles: usize,
    pub degenerate_triangles: usize,
    pub duplicate_triangles: usize,
    pub boundary_edges: usize,
    pub non_manifold_edges: usize,
    pub inconsistent_winding_edges: usize,
    pub used_vertices: usize,
    pub isolated_vertices: usize,
    pub connected_components: usize,
    pub euler_characteristic: i64,
    pub surface_area: f64,
    pub signed_volume: f64,
    pub bounding_box_min: [f64; 3],
    pub bounding_box_max: [f64; 3],
    pub centroid: [f64; 3],
    pub closed: bool,
    pub manifold: bool,
    pub watertight: bool,
    pub outward_orientation: Option<bool>,
    pub total_genus: Option<i64>,
}

fn sub(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn triangle_area(a: [f64; 3], b: [f64; 3], c: [f64; 3]) -> f64 {
    0.5 * {
        let cross = cross(sub(b, a), sub(c, a));
        dot(cross, cross).sqrt()
    }
}

fn is_degenerate(triangle: [u32; 3], vertices: &[[f64; 3]]) -> bool {
    let [a, b, c] = triangle;
    a == b
        || b == c
        || a == c
        || triangle_area(
            vertices[a as usize],
            vertices[b as usize],
            vertices[c as usize],
        ) <= AREA_EPS
}

struct Dispatch {
    parent: Vec<u32>,
}

impl Dispatch {
    fn new(size: usize) -> Self {
        Self {
            parent: (0..size as u32).collect(),
        }
    }

    fn find(&mut self, mut node: u32) -> u32 {
        while self.parent[node as usize] != node {
            self.parent[node as usize] = self.parent[self.parent[node as usize] as usize];
            node = self.parent[node as usize];
        }
        node
    }

    fn union(&mut self, a: u32, b: u32) {
        let ra = self.find(a);
        let rb = self.find(b);
        if ra != rb {
            let (low, high) = if ra < rb { (ra, rb) } else { (rb, ra) };
            self.parent[high as usize] = low;
        }
    }
}

/// Inspect indexed triangle topology. Degenerate triangles are counted and excluded
/// from edge, component, area and volume calculations.
pub fn inspect(mesh: &MeshInput) -> SdkResult<MeshReport> {
    mesh.validate_structure()?;
    let vertex_count = mesh.vertices.len();
    let triangle_count = mesh.triangles.len();
    let mut degenerate = 0usize;
    let mut non_degenerate = 0usize;
    let mut duplicate = 0usize;
    let mut seen_faces: HashSet<[u32; 3]> = HashSet::new();
    let mut edges: BTreeMap<(u32, u32), [u32; 2]> = BTreeMap::new();
    let mut used = vec![false; vertex_count];
    let mut dispatch = Dispatch::new(vertex_count);
    let mut area_sum = 0.0f64;
    let mut volume_sum = 0.0f64;
    let mut centroid_weighted = [0.0f64; 3];
    let mut area_weight = 0.0f64;
    let mut min = [f64::INFINITY; 3];
    let mut max = [f64::NEG_INFINITY; 3];
    for p in &mesh.vertices {
        for axis in 0..3 {
            min[axis] = min[axis].min(p[axis]);
            max[axis] = max[axis].max(p[axis]);
        }
    }
    if vertex_count == 0 {
        min = [0.0; 3];
        max = [0.0; 3];
    }
    for &triangle in &mesh.triangles {
        if is_degenerate(triangle, &mesh.vertices) {
            degenerate += 1;
            continue;
        }
        non_degenerate += 1;
        let mut sorted = triangle;
        sorted.sort_unstable();
        if !seen_faces.insert(sorted) {
            duplicate += 1;
        }
        let [a, b, c] = triangle;
        used[a as usize] = true;
        used[b as usize] = true;
        used[c as usize] = true;
        dispatch.union(a, b);
        dispatch.union(b, c);
        for (u, v) in [(a, b), (b, c), (c, a)] {
            let key = if u < v { (u, v) } else { (v, u) };
            let entry = edges.entry(key).or_insert([0, 0]);
            if u < v {
                entry[0] += 1;
            } else {
                entry[1] += 1;
            }
        }
        let pa = mesh.vertices[a as usize];
        let pb = mesh.vertices[b as usize];
        let pc = mesh.vertices[c as usize];
        let area = triangle_area(pa, pb, pc);
        area_sum += area;
        area_weight += area;
        for axis in 0..3 {
            centroid_weighted[axis] += (pa[axis] + pb[axis] + pc[axis]) / 3.0 * area;
        }
        volume_sum += dot(pa, cross(pb, pc)) / 6.0;
    }
    let mut boundary_edges = 0usize;
    let mut non_manifold_edges = 0usize;
    let mut inconsistent_winding_edges = 0usize;
    for [forward, backward] in edges.values() {
        let total = forward + backward;
        if total == 1 {
            boundary_edges += 1;
        } else if total > 2 {
            non_manifold_edges += 1;
        } else if *forward == 2 || *backward == 2 {
            inconsistent_winding_edges += 1;
        }
    }
    let used_vertices = used.iter().filter(|flag| **flag).count();
    let isolated_vertices = vertex_count - used_vertices;
    let mut roots = HashSet::new();
    for (index, flag) in used.iter().enumerate() {
        if *flag {
            roots.insert(dispatch.find(index as u32));
        }
    }
    let connected_components = roots.len();
    let euler = used_vertices as i64 - edges.len() as i64 + non_degenerate as i64;
    let centroid = if area_weight > 0.0 {
        [
            centroid_weighted[0] / area_weight,
            centroid_weighted[1] / area_weight,
            centroid_weighted[2] / area_weight,
        ]
    } else if vertex_count > 0 {
        let mut sum = [0.0f64; 3];
        for p in &mesh.vertices {
            for axis in 0..3 {
                sum[axis] += p[axis];
            }
        }
        [
            sum[0] / vertex_count as f64,
            sum[1] / vertex_count as f64,
            sum[2] / vertex_count as f64,
        ]
    } else {
        [0.0; 3]
    };
    let manifold = boundary_edges == 0 && non_manifold_edges == 0;
    let closed =
        manifold && degenerate == 0 && inconsistent_winding_edges == 0 && non_degenerate > 0;
    let watertight = closed && connected_components >= 1;
    let outward_orientation = closed.then_some(volume_sum > 0.0);
    let total_genus = if closed {
        let doubled = 2 * connected_components as i64 - euler;
        if doubled >= 0 && doubled % 2 == 0 {
            Some(doubled / 2)
        } else {
            None
        }
    } else {
        None
    };
    Ok(MeshReport {
        vertex_count,
        triangle_count,
        non_degenerate_triangles: non_degenerate,
        degenerate_triangles: degenerate,
        duplicate_triangles: duplicate,
        boundary_edges,
        non_manifold_edges,
        inconsistent_winding_edges,
        used_vertices,
        isolated_vertices,
        connected_components,
        euler_characteristic: euler,
        surface_area: area_sum,
        signed_volume: volume_sum,
        bounding_box_min: min,
        bounding_box_max: max,
        centroid,
        closed,
        manifold,
        watertight,
        outward_orientation,
        total_genus,
    })
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct WeldReport {
    pub epsilon: f64,
    pub input_vertices: usize,
    pub output_vertices: usize,
    pub merged_vertices: usize,
    pub removed_unreferenced_vertices: usize,
    pub input_triangles: usize,
    pub output_triangles: usize,
    pub dropped_triangles: usize,
}

/// Merge vertices inside the same epsilon grid cell (or exactly equal positions
/// when epsilon is zero), using each cell's arithmetic mean, then drop collapsed
/// and zero-area triangles and compact unreferenced vertices.
pub fn weld(mesh: &MeshInput, epsilon: f64) -> SdkResult<(MeshInput, WeldReport)> {
    mesh.validate_structure()?;
    if !epsilon.is_finite() || epsilon < 0.0 {
        return Err(invalid("weld epsilon must be finite and non-negative"));
    }
    if mesh.vertices.is_empty() {
        return Ok((
            MeshInput {
                vertices: Vec::new(),
                triangles: Vec::new(),
            },
            WeldReport {
                epsilon,
                input_vertices: 0,
                output_vertices: 0,
                merged_vertices: 0,
                removed_unreferenced_vertices: 0,
                input_triangles: mesh.triangles.len(),
                output_triangles: 0,
                dropped_triangles: mesh.triangles.len(),
            },
        ));
    }
    let mut clusters: BTreeMap<WeldKey, ([f64; 3], usize, u32)> = BTreeMap::new();
    let mut original_to_cluster = vec![0u32; mesh.vertices.len()];
    for (index, p) in mesh.vertices.iter().enumerate() {
        let key = if epsilon == 0.0 {
            WeldKey::Exact([
                if p[0] == 0.0 { 0 } else { p[0].to_bits() },
                if p[1] == 0.0 { 0 } else { p[1].to_bits() },
                if p[2] == 0.0 { 0 } else { p[2].to_bits() },
            ])
        } else {
            WeldKey::Cell([
                (p[0] / epsilon).floor() as i64,
                (p[1] / epsilon).floor() as i64,
                (p[2] / epsilon).floor() as i64,
            ])
        };
        let next_id = clusters.len() as u32;
        let entry = clusters.entry(key).or_insert(([0.0; 3], 0usize, next_id));
        for axis in 0..3 {
            entry.0[axis] += p[axis];
        }
        entry.1 += 1;
        original_to_cluster[index] = entry.2;
    }
    let clusters_before_compact = clusters.len();
    let mut positions = vec![[0.0f64; 3]; clusters_before_compact];
    for (sum, count, id) in clusters.values() {
        positions[*id as usize] = [
            sum[0] / *count as f64,
            sum[1] / *count as f64,
            sum[2] / *count as f64,
        ];
    }
    let mut remapped = Vec::with_capacity(mesh.triangles.len());
    for triangle in &mesh.triangles {
        let mapped = [
            original_to_cluster[triangle[0] as usize],
            original_to_cluster[triangle[1] as usize],
            original_to_cluster[triangle[2] as usize],
        ];
        if !is_degenerate(mapped, &positions) {
            remapped.push(mapped);
        }
    }
    let (vertices, triangles) = compact(&positions, &remapped);
    let dropped = mesh.triangles.len() - triangles.len();
    let removed_unreferenced = positions.len() - vertices.len();
    let report = WeldReport {
        epsilon,
        input_vertices: mesh.vertices.len(),
        output_vertices: vertices.len(),
        merged_vertices: mesh.vertices.len() - clusters_before_compact,
        removed_unreferenced_vertices: removed_unreferenced,
        input_triangles: mesh.triangles.len(),
        output_triangles: triangles.len(),
        dropped_triangles: dropped,
    };
    Ok((
        MeshInput {
            vertices,
            triangles,
        },
        report,
    ))
}

#[derive(PartialEq, Eq, PartialOrd, Ord)]
enum WeldKey {
    Exact([u64; 3]),
    Cell([i64; 3]),
}

fn compact(positions: &[[f64; 3]], triangles: &[[u32; 3]]) -> (Vec<[f64; 3]>, Vec<[u32; 3]>) {
    let mut remap: BTreeMap<u32, u32> = BTreeMap::new();
    let mut vertices = Vec::new();
    let mut compacted = Vec::with_capacity(triangles.len());
    for triangle in triangles {
        let mut mapped = [0u32; 3];
        for (slot, index) in triangle.iter().enumerate() {
            mapped[slot] = *remap.entry(*index).or_insert_with(|| {
                let id = vertices.len() as u32;
                vertices.push(positions[*index as usize]);
                id
            });
        }
        compacted.push(mapped);
    }
    (vertices, compacted)
}

fn ensure_clean(mesh: &MeshInput) -> SdkResult<()> {
    mesh.validate_structure()?;
    if mesh.triangles.is_empty() {
        return Err(invalid("mesh has no triangles"));
    }
    if mesh
        .triangles
        .iter()
        .any(|triangle| is_degenerate(*triangle, &mesh.vertices))
    {
        return Err(invalid(
            "mesh contains degenerate triangles; weld or repair before optimizing",
        ));
    }
    Ok(())
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct CacheReport {
    pub cache_size: usize,
    pub triangle_count: usize,
    pub misses_before: usize,
    pub misses_after: usize,
    pub acmr_before: f64,
    pub acmr_after: f64,
}

fn cache_misses(mesh: &MeshInput, cache_size: usize) -> usize {
    let mut cache: VecDeque<u32> = VecDeque::with_capacity(cache_size + 1);
    let mut misses = 0usize;
    for triangle in &mesh.triangles {
        for &vertex in triangle {
            if let Some(position) = cache.iter().position(|cached| *cached == vertex) {
                cache.remove(position);
                cache.push_back(vertex);
            } else {
                misses += 1;
                cache.push_back(vertex);
                if cache.len() > cache_size {
                    cache.pop_front();
                }
            }
        }
    }
    misses
}

/// Reorder triangles with a greedy LRU vertex-cache heuristic (meshoptimizer
/// concept) without changing vertex positions or triangle winding.
pub fn vertex_cache_reorder(
    mesh: &MeshInput,
    cache_size: usize,
) -> SdkResult<(MeshInput, CacheReport)> {
    ensure_clean(mesh)?;
    if !(4..=128).contains(&cache_size) {
        return Err(invalid("cache size must be between 4 and 128"));
    }
    let triangle_count = mesh.triangles.len();
    let misses_before = cache_misses(mesh, cache_size);
    let vertex_count = mesh.vertices.len();
    let mut incident: Vec<Vec<usize>> = vec![Vec::new(); vertex_count];
    for (triangle_index, triangle) in mesh.triangles.iter().enumerate() {
        for &vertex in triangle {
            incident[vertex as usize].push(triangle_index);
        }
    }
    let score = |triangle: &[u32; 3], cached: &[bool]| -> u8 {
        triangle
            .iter()
            .filter(|vertex| cached[**vertex as usize])
            .count() as u8
    };
    let mut emitted = vec![false; triangle_count];
    let mut cached = vec![false; vertex_count];
    let mut lru: VecDeque<u32> = VecDeque::with_capacity(cache_size + 1);
    let mut heap: BinaryHeap<(u8, Reverse<usize>)> = BinaryHeap::with_capacity(triangle_count * 2);
    for (triangle_index, triangle) in mesh.triangles.iter().enumerate() {
        heap.push((score(triangle, &cached), Reverse(triangle_index)));
    }
    let mut order = Vec::with_capacity(triangle_count);
    while let Some((stored, Reverse(triangle_index))) = heap.pop() {
        if emitted[triangle_index] {
            continue;
        }
        let current = score(&mesh.triangles[triangle_index], &cached);
        if stored != current {
            heap.push((current, Reverse(triangle_index)));
            continue;
        }
        emitted[triangle_index] = true;
        order.push(triangle_index);
        for &vertex in &mesh.triangles[triangle_index] {
            if cached[vertex as usize] {
                if let Some(position) = lru.iter().position(|cached| *cached == vertex) {
                    lru.remove(position);
                }
                lru.push_back(vertex);
            } else {
                cached[vertex as usize] = true;
                lru.push_back(vertex);
                if lru.len() > cache_size {
                    let evicted = lru.pop_front().unwrap_or(vertex);
                    cached[evicted as usize] = false;
                }
            }
        }
        for &vertex in &mesh.triangles[triangle_index] {
            for &neighbor in &incident[vertex as usize] {
                if !emitted[neighbor] {
                    heap.push((score(&mesh.triangles[neighbor], &cached), Reverse(neighbor)));
                }
            }
        }
    }
    if order.len() != triangle_count {
        return Err(invalid("vertex cache reorder did not emit every triangle"));
    }
    let reordered = MeshInput {
        vertices: mesh.vertices.clone(),
        triangles: order
            .into_iter()
            .map(|index| mesh.triangles[index])
            .collect(),
    };
    let misses_after = cache_misses(&reordered, cache_size);
    let report = CacheReport {
        cache_size,
        triangle_count,
        misses_before,
        misses_after,
        acmr_before: misses_before as f64 / triangle_count as f64,
        acmr_after: misses_after as f64 / triangle_count as f64,
    };
    Ok((reordered, report))
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct SimplifyReport {
    pub target_ratio: f64,
    pub achieved_ratio: f64,
    pub grid_resolution: usize,
    pub input_vertices: usize,
    pub output_vertices: usize,
    pub input_triangles: usize,
    pub output_triangles: usize,
    pub target_triangles: usize,
}

type ClusterAccum = ([f64; 3], usize, u32);

fn cluster_once(mesh: &MeshInput, resolution: usize, min: [f64; 3], max: [f64; 3]) -> MeshInput {
    let mut clusters: BTreeMap<(i64, i64, i64), ClusterAccum> = BTreeMap::new();
    let mut mapping = vec![0u32; mesh.vertices.len()];
    for (index, p) in mesh.vertices.iter().enumerate() {
        let mut cell = [0i64; 3];
        for axis in 0..3 {
            let span = max[axis] - min[axis];
            cell[axis] = if span <= 0.0 {
                0
            } else {
                let scaled = ((p[axis] - min[axis]) / span) * resolution as f64;
                (scaled.floor() as i64).clamp(0, resolution as i64 - 1)
            };
        }
        let key = (cell[0], cell[1], cell[2]);
        let next_id = clusters.len() as u32;
        let entry = clusters.entry(key).or_insert(([0.0; 3], 0usize, next_id));
        for axis in 0..3 {
            entry.0[axis] += p[axis];
        }
        entry.1 += 1;
        mapping[index] = entry.2;
    }
    let mut positions = vec![[0.0f64; 3]; clusters.len()];
    for (sum, count, id) in clusters.values() {
        positions[*id as usize] = [
            sum[0] / *count as f64,
            sum[1] / *count as f64,
            sum[2] / *count as f64,
        ];
    }
    let mut triangles = Vec::with_capacity(mesh.triangles.len());
    for triangle in &mesh.triangles {
        let mapped = [
            mapping[triangle[0] as usize],
            mapping[triangle[1] as usize],
            mapping[triangle[2] as usize],
        ];
        if !is_degenerate(mapped, &positions) {
            triangles.push(mapped);
        }
    }
    let (vertices, triangles) = compact(&positions, &triangles);
    MeshInput {
        vertices,
        triangles,
    }
}

/// Fast deterministic vertex-clustering LOD pre-pass. Searches grid resolutions
/// and returns the densest result at or below the target, or the sparsest result
/// above it when clustering cannot land in the band (for example a plain cube).
pub fn cluster_simplify(
    mesh: &MeshInput,
    target_ratio: f64,
) -> SdkResult<(MeshInput, SimplifyReport)> {
    ensure_clean(mesh)?;
    if !target_ratio.is_finite() || target_ratio <= 0.0 || target_ratio >= 1.0 {
        return Err(invalid("target ratio must be strictly between 0 and 1"));
    }
    let input_triangles = mesh.triangles.len();
    let target_triangles = (((input_triangles as f64) * target_ratio).ceil() as usize)
        .max(4)
        .min(input_triangles.saturating_sub(1))
        .max(1);
    let mut min = [f64::INFINITY; 3];
    let mut max = [f64::NEG_INFINITY; 3];
    for p in &mesh.vertices {
        for axis in 0..3 {
            min[axis] = min[axis].min(p[axis]);
            max[axis] = max[axis].max(p[axis]);
        }
    }
    let max_resolution = ((mesh.vertices.len() as f64).cbrt().ceil() as usize)
        .saturating_mul(2)
        .clamp(2, 64);
    let mut best_below: Option<(usize, MeshInput, usize)> = None;
    let mut best_above: Option<(usize, MeshInput, usize)> = None;
    for resolution in 1..=max_resolution {
        let candidate = cluster_once(mesh, resolution, min, max);
        let count = candidate.triangles.len();
        if count == 0 {
            continue;
        }
        if count <= target_triangles {
            if best_below.as_ref().is_none_or(|(_, _, best)| count > *best) {
                best_below = Some((resolution, candidate, count));
            }
        } else if best_above.as_ref().is_none_or(|(_, _, best)| count < *best) {
            best_above = Some((resolution, candidate, count));
        }
    }
    let (grid_resolution, simplified, output_triangles) = match (best_below, best_above) {
        (Some(below), _) => below,
        (None, Some(above)) => above,
        (None, None) => return Err(invalid("simplification collapsed every triangle")),
    };
    let report = SimplifyReport {
        target_ratio,
        achieved_ratio: output_triangles as f64 / input_triangles as f64,
        grid_resolution,
        input_vertices: mesh.vertices.len(),
        output_vertices: simplified.vertices.len(),
        input_triangles,
        output_triangles,
        target_triangles,
    };
    Ok((simplified, report))
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MeshOptimizeRequest {
    pub mesh: MeshInput,
    #[serde(default)]
    pub weld_epsilon: Option<f64>,
    #[serde(default)]
    pub simplify_ratio: Option<f64>,
    #[serde(default)]
    pub cache_size: Option<usize>,
}

#[derive(Debug, Clone, Serialize)]
pub struct MeshOptimizeReport {
    pub input_triangle_count: usize,
    pub output_triangle_count: usize,
    pub input_vertex_count: usize,
    pub output_vertex_count: usize,
    pub weld: Option<WeldReport>,
    pub simplification: Option<SimplifyReport>,
    pub cache: Option<CacheReport>,
    pub output_inspection: MeshReport,
    pub mesh: MeshInput,
}

/// Apply optional weld, cluster simplification and vertex-cache reorder steps in
/// that order, then report the resulting topology.
pub fn optimize(request: &MeshOptimizeRequest) -> SdkResult<MeshOptimizeReport> {
    request.mesh.validate_structure()?;
    let input_triangle_count = request.mesh.triangles.len();
    let input_vertex_count = request.mesh.vertices.len();
    let mut current = request.mesh.clone();
    let weld_report = match request.weld_epsilon {
        Some(epsilon) => {
            let (welded, report) = weld(&current, epsilon)?;
            current = welded;
            Some(report)
        }
        None => None,
    };
    let simplify_report = match request.simplify_ratio {
        Some(ratio) => {
            let (simplified, report) = cluster_simplify(&current, ratio)?;
            current = simplified;
            Some(report)
        }
        None => None,
    };
    let cache_report = match request.cache_size {
        Some(cache_size) => {
            let (reordered, report) = vertex_cache_reorder(&current, cache_size)?;
            current = reordered;
            Some(report)
        }
        None => None,
    };
    let output_inspection = inspect(&current)?;
    Ok(MeshOptimizeReport {
        input_triangle_count,
        output_triangle_count: current.triangles.len(),
        input_vertex_count,
        output_vertex_count: current.vertices.len(),
        weld: weld_report,
        simplification: simplify_report,
        cache: cache_report,
        output_inspection,
        mesh: current,
    })
}
