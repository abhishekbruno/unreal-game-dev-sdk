//! Deterministic bounded heightfield simulations: hydraulic droplet erosion,
//! thermal talus relaxation, depression filling and D8 flow accumulation.
//!
//! Heights are metres, cell spacing is metres, grid origin is the first cell.
//! The algorithms are original Rust implementations of published terrain
//! erosion/hydrology techniques; no third-party code is copied.

use sdk_core::{SdkError, SdkResult};
use sdk_security::sha256_hex;
use serde::{Deserialize, Serialize};
use std::cmp::Ordering;
use std::collections::BinaryHeap;

pub const MAX_TERRAIN_CELLS: usize = 66_049; // 257 x 257
const MAX_SIDE: usize = 257;

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

fn d_droplets() -> u32 {
    10_000
}
fn d_radius() -> u32 {
    3
}
fn d_inertia() -> f64 {
    0.05
}
fn d_capacity_factor() -> f64 {
    4.0
}
fn d_min_capacity() -> f64 {
    0.01
}
fn d_erode_speed() -> f64 {
    0.3
}
fn d_deposit_speed() -> f64 {
    0.3
}
fn d_evaporate_speed() -> f64 {
    0.01
}
fn d_gravity() -> f64 {
    4.0
}
fn d_lifetime() -> u32 {
    30
}
fn d_water() -> f64 {
    1.0
}
fn d_speed() -> f64 {
    1.0
}
fn d_cell_size() -> f64 {
    1.0
}
fn d_talus_angle() -> f64 {
    35.0
}
fn d_thermal_iterations() -> u32 {
    20
}
fn d_thermal_rate() -> f64 {
    0.5
}
fn d_top_k() -> usize {
    8
}
fn d_river_threshold() -> usize {
    16
}

/// SplitMix64 deterministic generator. Reproducible across platforms because it
/// uses only 64-bit wrapping integer operations.
struct SplitMix64(u64);

impl SplitMix64 {
    fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    fn next_unit(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 / (1u64 << 53) as f64
    }
}

fn validate_grid(width: usize, height: usize, heights: &[f64]) -> SdkResult<()> {
    if !(2..=MAX_SIDE).contains(&width) || !(2..=MAX_SIDE).contains(&height) {
        return Err(invalid("terrain width and height must be in 2..=257"));
    }
    if width * height > MAX_TERRAIN_CELLS || heights.len() != width * height {
        return Err(invalid(
            "terrain heights length does not match width * height",
        ));
    }
    if heights.iter().any(|value| !value.is_finite()) {
        return Err(invalid("terrain heights must be finite"));
    }
    Ok(())
}

fn fingerprint(width: usize, height: usize, heights: &[f64]) -> String {
    let mut bytes = Vec::with_capacity(heights.len() * 8 + 16);
    bytes.extend_from_slice(&(width as u64).to_le_bytes());
    bytes.extend_from_slice(&(height as u64).to_le_bytes());
    for value in heights {
        let normalized = if *value == 0.0 { 0.0 } else { *value };
        bytes.extend_from_slice(&normalized.to_bits().to_le_bytes());
    }
    sha256_hex(&bytes)
}

fn grid_change_stats(initial: &[f64], final_heights: &[f64]) -> (f64, f64, f64, f64) {
    let mut deposited = 0.0f64;
    let mut eroded = 0.0f64;
    let mut max_abs = 0.0f64;
    let mut sum_abs = 0.0f64;
    for (before, after) in initial.iter().zip(final_heights.iter()) {
        let delta = after - before;
        if delta >= 0.0 {
            deposited += delta;
        } else {
            eroded += -delta;
        }
        let abs = delta.abs();
        max_abs = max_abs.max(abs);
        sum_abs += abs;
    }
    (deposited, eroded, max_abs, sum_abs / initial.len() as f64)
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HydraulicErosionParams {
    pub width: usize,
    pub height: usize,
    pub heights: Vec<f64>,
    #[serde(default)]
    pub seed: u64,
    #[serde(default = "d_droplets")]
    pub droplets: u32,
    #[serde(default = "d_radius")]
    pub erosion_radius: u32,
    #[serde(default = "d_inertia")]
    pub inertia: f64,
    #[serde(default = "d_capacity_factor")]
    pub sediment_capacity_factor: f64,
    #[serde(default = "d_min_capacity")]
    pub min_sediment_capacity: f64,
    #[serde(default = "d_erode_speed")]
    pub erode_speed: f64,
    #[serde(default = "d_deposit_speed")]
    pub deposit_speed: f64,
    #[serde(default = "d_evaporate_speed")]
    pub evaporate_speed: f64,
    #[serde(default = "d_gravity")]
    pub gravity: f64,
    #[serde(default = "d_lifetime")]
    pub max_lifetime: u32,
    #[serde(default = "d_water")]
    pub initial_water_volume: f64,
    #[serde(default = "d_speed")]
    pub initial_speed: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct TerrainSimulationReport {
    pub kind: &'static str,
    pub width: usize,
    pub height: usize,
    pub iterations: u32,
    pub initial_min: f64,
    pub initial_max: f64,
    pub final_min: f64,
    pub final_max: f64,
    pub total_deposited: f64,
    pub total_eroded: f64,
    pub max_abs_change: f64,
    pub mean_abs_change: f64,
    pub fingerprint_sha256: String,
    pub heights: Vec<f64>,
}

fn hydraulic_brush(
    radius: u32,
    width: usize,
    height: usize,
    x: usize,
    y: usize,
) -> Vec<(usize, f64)> {
    let mut offsets = Vec::new();
    let r = radius as i64;
    let mut total = 0.0f64;
    for dy in -r..=r {
        for dx in -r..=r {
            let distance = ((dx * dx + dy * dy) as f64).sqrt();
            if dx * dx + dy * dy < radius as i64 * radius as i64 && distance < radius as f64 {
                let nx = x as i64 + dx;
                let ny = y as i64 + dy;
                if nx >= 0 && ny >= 0 && nx < width as i64 && ny < height as i64 {
                    let weight = 1.0 - distance / radius as f64;
                    offsets.push((ny as usize * width + nx as usize, weight));
                    total += weight;
                }
            }
        }
    }
    if total > 0.0 {
        for entry in &mut offsets {
            entry.1 /= total;
        }
    }
    offsets
}

fn hydraulic_run(params: &HydraulicErosionParams) -> SdkResult<TerrainSimulationReport> {
    validate_grid(params.width, params.height, &params.heights)?;
    if !(1..=100_000).contains(&params.droplets) {
        return Err(invalid("droplets must be in 1..=100000"));
    }
    if !(1..=8).contains(&params.erosion_radius) {
        return Err(invalid("erosion_radius must be in 1..=8"));
    }
    if !(4..=128).contains(&params.max_lifetime) {
        return Err(invalid("max_lifetime must be in 4..=128"));
    }
    if !params.inertia.is_finite() || !(0.0..=0.99).contains(&params.inertia) {
        return Err(invalid("inertia must be in 0..=0.99"));
    }
    if params.sediment_capacity_factor <= 0.0
        || params.min_sediment_capacity <= 0.0
        || params.gravity <= 0.0
        || params.initial_water_volume <= 0.0
        || params.initial_speed <= 0.0
        || !(0.0..=1.0).contains(&params.erode_speed)
        || !(0.0..=1.0).contains(&params.deposit_speed)
        || !(0.0..=1.0).contains(&params.evaporate_speed)
    {
        return Err(invalid("erosion parameters are outside valid ranges"));
    }
    if params
        .iterations_budget()
        .is_none_or(|work| work > 2_000_000u64)
    {
        return Err(invalid("droplet count and lifetime exceed the work budget"));
    }
    let width = params.width;
    let height = params.height;
    let mut map = params.heights.clone();
    let initial = map.clone();
    let initial_min = initial.iter().copied().fold(f64::INFINITY, f64::min);
    let initial_max = initial.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let mut rng = SplitMix64(params.seed);
    let radius = params.erosion_radius;
    for _ in 0..params.droplets {
        let mut pos_x = rng.next_unit() * (width - 1) as f64;
        let mut pos_y = rng.next_unit() * (height - 1) as f64;
        let mut direction_x = 0.0f64;
        let mut direction_y = 0.0f64;
        let mut speed = params.initial_speed;
        let mut water = params.initial_water_volume;
        let mut sediment = 0.0f64;
        let mut old_height = 0.0f64;
        for _ in 0..params.max_lifetime {
            let node_x = pos_x.floor() as usize;
            let node_y = pos_y.floor() as usize;
            if node_x >= width - 1 || node_y >= height - 1 {
                break;
            }
            let fx = pos_x - node_x as f64;
            let fy = pos_y - node_y as f64;
            let index = node_y * width + node_x;
            let h00 = map[index];
            let h10 = map[index + 1];
            let h01 = map[index + width];
            let h11 = map[index + width + 1];
            let gradient_x = (h10 - h00) * (1.0 - fy) + (h11 - h01) * fy;
            let gradient_y = (h01 - h00) * (1.0 - fx) + (h11 - h10) * fx;
            let current_height = h00 * (1.0 - fx) * (1.0 - fy)
                + h10 * fx * (1.0 - fy)
                + h01 * (1.0 - fx) * fy
                + h11 * fx * fy;
            let delta_height = current_height - old_height;
            old_height = current_height;

            let capacity = (-delta_height * speed * water * params.sediment_capacity_factor)
                .max(params.min_sediment_capacity);

            if sediment > capacity || delta_height > 0.0 {
                let amount = if delta_height > 0.0 {
                    delta_height.min(sediment)
                } else {
                    (sediment - capacity) * params.deposit_speed
                };
                let amount = amount.max(0.0);
                sediment -= amount;
                let (l00, l10, l01, l11) = (
                    amount * (1.0 - fx) * (1.0 - fy),
                    amount * fx * (1.0 - fy),
                    amount * (1.0 - fx) * fy,
                    amount * fx * fy,
                );
                map[index] += l00;
                map[index + 1] += l10;
                map[index + width] += l01;
                map[index + width + 1] += l11;
            } else {
                let amount_to_erode =
                    ((capacity - sediment) * params.erode_speed).min(-delta_height);
                if amount_to_erode > 0.0 {
                    let center_x = (pos_x.round() as usize).min(width - 1);
                    let center_y = (pos_y.round() as usize).min(height - 1);
                    let brush = hydraulic_brush(radius, width, height, center_x, center_y);
                    for (brush_index, weight) in brush {
                        let weighed = amount_to_erode * weight;
                        let delta_sediment = map[brush_index].min(weighed);
                        map[brush_index] -= delta_sediment;
                        sediment += delta_sediment;
                    }
                }
            }

            speed = (speed * speed + delta_height * params.gravity)
                .max(0.0)
                .sqrt();
            water *= 1.0 - params.evaporate_speed;
            direction_x = direction_x * params.inertia - gradient_x * (1.0 - params.inertia);
            direction_y = direction_y * params.inertia - gradient_y * (1.0 - params.inertia);
            let length = (direction_x * direction_x + direction_y * direction_y).sqrt();
            if length < 1e-12 {
                let angle = rng.next_unit() * std::f64::consts::TAU;
                direction_x = angle.cos();
                direction_y = angle.sin();
            } else {
                direction_x /= length;
                direction_y /= length;
            }
            pos_x += direction_x;
            pos_y += direction_y;
            if pos_x < 0.0
                || pos_y < 0.0
                || pos_x >= width as f64 - 1.0
                || pos_y >= height as f64 - 1.0
            {
                break;
            }
        }
    }
    for value in &mut map {
        *value = value.clamp(initial_min, initial_max);
    }
    Ok(TerrainSimulationReport {
        kind: "hydraulic",
        width,
        height,
        iterations: params.droplets,
        initial_min,
        initial_max,
        final_min: map.iter().copied().fold(f64::INFINITY, f64::min),
        final_max: map.iter().copied().fold(f64::NEG_INFINITY, f64::max),
        total_deposited: grid_change_stats(&initial, &map).0,
        total_eroded: grid_change_stats(&initial, &map).1,
        max_abs_change: grid_change_stats(&initial, &map).2,
        mean_abs_change: grid_change_stats(&initial, &map).3,
        fingerprint_sha256: fingerprint(width, height, &map),
        heights: map,
    })
}

impl HydraulicErosionParams {
    fn iterations_budget(&self) -> Option<u64> {
        Some(self.droplets as u64 * self.max_lifetime as u64)
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ThermalErosionParams {
    pub width: usize,
    pub height: usize,
    pub heights: Vec<f64>,
    #[serde(default = "d_cell_size")]
    pub cell_size: f64,
    #[serde(default = "d_talus_angle")]
    pub talus_angle_deg: f64,
    #[serde(default = "d_thermal_iterations")]
    pub iterations: u32,
    #[serde(default = "d_thermal_rate")]
    pub rate: f64,
}

fn thermal_run(params: &ThermalErosionParams) -> SdkResult<TerrainSimulationReport> {
    validate_grid(params.width, params.height, &params.heights)?;
    if !params.cell_size.is_finite() || params.cell_size <= 0.0 {
        return Err(invalid("cell_size must be positive and finite"));
    }
    if !(1.0..=89.0).contains(&params.talus_angle_deg) {
        return Err(invalid("talus_angle_deg must be in 1..=89"));
    }
    if !(1..=200).contains(&params.iterations) {
        return Err(invalid("thermal iterations must be in 1..=200"));
    }
    if !(0.0..=1.0).contains(&params.rate) || !params.rate.is_finite() {
        return Err(invalid("thermal rate must be in 0..=1"));
    }
    let cells = params.width * params.height;
    if cells as u64 * params.iterations as u64 * 8 > 20_000_000 {
        return Err(invalid("thermal work exceeds the cell-iteration budget"));
    }
    let width = params.width;
    let height = params.height;
    let mut map = params.heights.clone();
    let initial = map.clone();
    let talus = params.talus_angle_deg.to_radians().tan();
    let neighbors = [
        (-1i64, -1i64, std::f64::consts::SQRT_2),
        (0, -1, 1.0),
        (1, -1, std::f64::consts::SQRT_2),
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (-1, 1, std::f64::consts::SQRT_2),
        (0, 1, 1.0),
        (1, 1, std::f64::consts::SQRT_2),
    ];
    for _ in 0..params.iterations {
        for y in 0..height {
            for x in 0..width {
                let index = y * width + x;
                for (dx, dy, factor) in neighbors {
                    let nx = x as i64 + dx;
                    let ny = y as i64 + dy;
                    if nx < 0 || ny < 0 || nx >= width as i64 || ny >= height as i64 {
                        continue;
                    }
                    let neighbor = ny as usize * width + nx as usize;
                    let difference = map[index] - map[neighbor];
                    let threshold = talus * params.cell_size * factor;
                    if difference > threshold {
                        let moved = (0.5 * params.rate * (difference - threshold))
                            .min(difference * 0.5)
                            .max(0.0);
                        map[index] -= moved;
                        map[neighbor] += moved;
                    }
                }
            }
        }
    }
    let stats = grid_change_stats(&initial, &map);
    Ok(TerrainSimulationReport {
        kind: "thermal",
        width,
        height,
        iterations: params.iterations,
        initial_min: initial.iter().copied().fold(f64::INFINITY, f64::min),
        initial_max: initial.iter().copied().fold(f64::NEG_INFINITY, f64::max),
        final_min: map.iter().copied().fold(f64::INFINITY, f64::min),
        final_max: map.iter().copied().fold(f64::NEG_INFINITY, f64::max),
        total_deposited: stats.0,
        total_eroded: stats.1,
        max_abs_change: stats.2,
        mean_abs_change: stats.3,
        fingerprint_sha256: fingerprint(width, height, &map),
        heights: map,
    })
}

#[derive(Debug, Clone, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum TerrainErosionRequest {
    Hydraulic(HydraulicErosionParams),
    Thermal(ThermalErosionParams),
}

pub fn simulate_erosion(request: &TerrainErosionRequest) -> SdkResult<TerrainSimulationReport> {
    match request {
        TerrainErosionRequest::Hydraulic(params) => hydraulic_run(params),
        TerrainErosionRequest::Thermal(params) => thermal_run(params),
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HydrologyParams {
    pub width: usize,
    pub height: usize,
    pub heights: Vec<f64>,
    #[serde(default)]
    pub include_accumulation: bool,
    #[serde(default = "d_top_k")]
    pub top_k: usize,
    #[serde(default = "d_river_threshold")]
    pub river_threshold: usize,
}

#[derive(Debug, Clone, Serialize)]
pub struct AccumulationCell {
    pub index: usize,
    pub x: usize,
    pub y: usize,
    pub elevation: f64,
    pub accumulation: usize,
}

#[derive(Debug, Clone, Serialize)]
pub struct HydrologyReport {
    pub width: usize,
    pub height: usize,
    pub depression_filled_cells: usize,
    pub max_fill_depth: f64,
    pub mean_fill_depth: f64,
    pub drainage_cells: usize,
    pub boundary_outlets: usize,
    pub max_accumulation: usize,
    pub river_cells: usize,
    pub top_accumulation: Vec<AccumulationCell>,
    pub filled_sha256: String,
    pub filled_heights: Vec<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub accumulation: Option<Vec<usize>>,
}

#[derive(Clone, Copy, Debug)]
struct HeapCell {
    height: f64,
    index: usize,
}

impl PartialEq for HeapCell {
    fn eq(&self, other: &Self) -> bool {
        self.height == other.height && self.index == other.index
    }
}

impl Eq for HeapCell {}

impl PartialOrd for HeapCell {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for HeapCell {
    fn cmp(&self, other: &Self) -> Ordering {
        // Min-heap on (height, index) for deterministic priority-flood ordering.
        other
            .height
            .total_cmp(&self.height)
            .then_with(|| other.index.cmp(&self.index))
    }
}

/// Priority-flood depression filling (Barnes et al. 2014 concept) followed by
/// steepest-descent D8 routing with the flood tree as tie-breaker on flats.
pub fn analyze_hydrology(params: &HydrologyParams) -> SdkResult<HydrologyReport> {
    validate_grid(params.width, params.height, &params.heights)?;
    if params.top_k > 64 {
        return Err(invalid("top_k must be at most 64"));
    }
    if params.river_threshold == 0 {
        return Err(invalid("river_threshold must be at least 1"));
    }
    let width = params.width;
    let height = params.height;
    let cells = width * height;
    let mut filled = params.heights.clone();
    let mut visited = vec![false; cells];
    let mut parent: Vec<Option<usize>> = vec![None; cells];
    let mut pop_order: Vec<usize> = Vec::with_capacity(cells);
    let mut heap: BinaryHeap<HeapCell> = BinaryHeap::with_capacity(cells * 2);
    let mut seeds = Vec::new();
    for y in 0..height {
        for x in 0..width {
            if x == 0 || y == 0 || x == width - 1 || y == height - 1 {
                let index = y * width + x;
                visited[index] = true;
                heap.push(HeapCell {
                    height: filled[index],
                    index,
                });
                seeds.push(index);
            }
        }
    }
    let mut max_fill_depth = 0.0f64;
    let mut filled_cells = 0usize;
    let mut fill_depth_sum = 0.0f64;
    while let Some(cell) = heap.pop() {
        pop_order.push(cell.index);
        let cx = cell.index % width;
        let cy = cell.index / width;
        for dy in -1i64..=1 {
            for dx in -1i64..=1 {
                if dx == 0 && dy == 0 {
                    continue;
                }
                let nx = cx as i64 + dx;
                let ny = cy as i64 + dy;
                if nx < 0 || ny < 0 || nx >= width as i64 || ny >= height as i64 {
                    continue;
                }
                let neighbor = ny as usize * width + nx as usize;
                if visited[neighbor] {
                    continue;
                }
                visited[neighbor] = true;
                parent[neighbor] = Some(cell.index);
                let raised = params.heights[neighbor].max(cell.height);
                if raised > params.heights[neighbor] + 1e-12 {
                    let depth = raised - params.heights[neighbor];
                    filled_cells += 1;
                    fill_depth_sum += depth;
                    max_fill_depth = max_fill_depth.max(depth);
                }
                filled[neighbor] = raised;
                heap.push(HeapCell {
                    height: raised,
                    index: neighbor,
                });
            }
        }
    }
    let mut receiver: Vec<Option<usize>> = vec![None; cells];
    let mut on_boundary = vec![false; cells];
    for index in &seeds {
        on_boundary[*index] = true;
    }
    let neighbors = [
        (-1i64, -1i64, std::f64::consts::SQRT_2),
        (0, -1, 1.0),
        (1, -1, std::f64::consts::SQRT_2),
        (-1, 0, 1.0),
        (1, 0, 1.0),
        (-1, 1, std::f64::consts::SQRT_2),
        (0, 1, 1.0),
        (1, 1, std::f64::consts::SQRT_2),
    ];
    for y in 0..height {
        for x in 0..width {
            let index = y * width + x;
            if on_boundary[index] {
                continue;
            }
            let mut best: Option<(usize, f64)> = None;
            for (dx, dy, distance) in neighbors {
                let nx = x as i64 + dx;
                let ny = y as i64 + dy;
                if nx < 0 || ny < 0 || nx >= width as i64 || ny >= height as i64 {
                    continue;
                }
                let neighbor = ny as usize * width + nx as usize;
                let drop = filled[index] - filled[neighbor];
                if drop > 1e-12 {
                    let slope = drop / distance;
                    if best.is_none_or(|(_, best_slope)| slope > best_slope + 1e-15) {
                        best = Some((neighbor, slope));
                    }
                }
            }
            receiver[index] = best.map(|(neighbor, _)| neighbor).or(parent[index]);
        }
    }
    let mut accumulation = vec![1usize; cells];
    // Reverse priority-flood order is a topological order from high/flat cells to
    // outlets for both the steepest-descent receiver and the flood-tree fallback.
    for &index in pop_order.iter().rev() {
        if let Some(downstream) = receiver[index] {
            accumulation[downstream] += accumulation[index];
        }
    }
    let max_accumulation = accumulation.iter().copied().max().unwrap_or(0);
    let river_cells = accumulation
        .iter()
        .filter(|value| **value >= params.river_threshold)
        .count();
    let mut ranked: Vec<usize> = (0..cells).collect();
    ranked.sort_by(|a, b| {
        accumulation[*b]
            .cmp(&accumulation[*a])
            .then_with(|| filled[*b].total_cmp(&filled[*a]))
            .then_with(|| a.cmp(b))
    });
    let top_accumulation = ranked
        .into_iter()
        .take(params.top_k)
        .map(|index| AccumulationCell {
            index,
            x: index % width,
            y: index / width,
            elevation: filled[index],
            accumulation: accumulation[index],
        })
        .collect();
    let drainage_cells = receiver.iter().filter(|value| value.is_none()).count();
    Ok(HydrologyReport {
        width,
        height,
        depression_filled_cells: filled_cells,
        max_fill_depth,
        mean_fill_depth: if filled_cells > 0 {
            fill_depth_sum / filled_cells as f64
        } else {
            0.0
        },
        drainage_cells,
        boundary_outlets: seeds.len(),
        max_accumulation,
        river_cells,
        top_accumulation,
        filled_sha256: fingerprint(width, height, &filled),
        filled_heights: filled,
        accumulation: params.include_accumulation.then_some(accumulation),
    })
}

/// Convenience helper for templates and tests: maps heights linearly into a
/// bounded 16-bit grayscale range (0..=65535).
pub fn encode_height16(heights: &[f64]) -> SdkResult<Vec<u16>> {
    if heights.is_empty() || heights.len() > MAX_TERRAIN_CELLS {
        return Err(invalid("heightfield is empty or exceeds cell limit"));
    }
    if heights.iter().any(|value| !value.is_finite()) {
        return Err(invalid("heightfield values must be finite"));
    }
    let min = heights.iter().copied().fold(f64::INFINITY, f64::min);
    let max = heights.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let span = max - min;
    Ok(heights
        .iter()
        .map(|value| {
            if span <= 0.0 {
                0
            } else {
                (((value - min) / span) * 65535.0).round() as u16
            }
        })
        .collect())
}
