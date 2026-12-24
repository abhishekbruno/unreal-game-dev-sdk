//! Deterministic parametric building massing and facade generator.
//!
//! Output is a multi-component, watertight-per-component triangle mesh made of
//! closed boxes (and closed roof solids) suitable for Geometry Script buffer
//! import, StaticMesh asset creation, or OBJ/FBX handoff. All units are metres.

use crate::mesh::{MeshInput, MeshReport, inspect};
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

const MAX_BOXES: usize = 20_000;

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

fn d_storeys() -> u32 {
    2
}
fn d_plinth() -> f64 {
    0.45
}
fn d_wall() -> f64 {
    0.3
}
fn d_margin() -> f64 {
    0.16
}
fn d_win_h() -> f64 {
    0.52
}
fn d_sill() -> f64 {
    0.22
}
fn d_true() -> bool {
    true
}
fn d_parapet() -> f64 {
    0.9
}
fn d_rise() -> f64 {
    2.0
}
fn d_mullions() -> u32 {
    1
}

#[derive(Debug, Clone, Copy, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum DetailLevel {
    Massing,
    #[default]
    Facade,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum RoofSpec {
    Flat {
        #[serde(default = "d_parapet")]
        parapet_height: f64,
    },
    Gable {
        #[serde(default = "d_rise")]
        rise: f64,
    },
    Hip {
        #[serde(default = "d_rise")]
        rise: f64,
    },
}

impl Default for RoofSpec {
    fn default() -> Self {
        Self::Flat {
            parapet_height: d_parapet(),
        }
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct BuildingSpec {
    pub width: f64,
    pub depth: f64,
    #[serde(default = "d_storeys")]
    pub storeys: u32,
    pub storey_height: f64,
    #[serde(default)]
    pub bays_x: u32,
    #[serde(default)]
    pub bays_y: u32,
    #[serde(default = "d_plinth")]
    pub plinth_height: f64,
    #[serde(default = "d_wall")]
    pub wall_thickness: f64,
    #[serde(default = "d_margin")]
    pub bay_margin_ratio: f64,
    #[serde(default = "d_win_h")]
    pub window_height_ratio: f64,
    #[serde(default = "d_sill")]
    pub sill_ratio: f64,
    #[serde(default)]
    pub detail: DetailLevel,
    #[serde(default)]
    pub roof: RoofSpec,
    #[serde(default = "d_true")]
    pub cornice: bool,
    #[serde(default = "d_true")]
    pub glazing: bool,
    #[serde(default = "d_mullions")]
    pub mullions: u32,
}

#[derive(Debug, Clone, Serialize)]
pub struct BuildingReport {
    pub footprint_area_m2: f64,
    pub gross_floor_area_m2: f64,
    pub total_height_m: f64,
    pub storeys: u32,
    pub bays_x: u32,
    pub bays_y: u32,
    pub window_openings: u32,
    pub component_shells: usize,
    pub triangle_count: usize,
    pub vertex_count: usize,
    pub detail: DetailLevel,
    pub inspection: MeshReport,
    pub mesh: MeshInput,
}

struct MeshBuilder {
    vertices: Vec<[f64; 3]>,
    triangles: Vec<[u32; 3]>,
    shells: usize,
}

impl MeshBuilder {
    fn new() -> Self {
        Self {
            vertices: Vec::new(),
            triangles: Vec::new(),
            shells: 0,
        }
    }

    fn box_from_bounds(&mut self, min: [f64; 3], max: [f64; 3]) -> SdkResult<()> {
        if self.shells >= MAX_BOXES {
            return Err(invalid("building exceeds component budget"));
        }
        let base = self.vertices.len() as u32;
        let [x0, y0, z0] = min;
        let [x1, y1, z1] = max;
        self.vertices.extend_from_slice(&[
            [x0, y0, z0],
            [x1, y0, z0],
            [x1, y1, z0],
            [x0, y1, z0],
            [x0, y0, z1],
            [x1, y0, z1],
            [x1, y1, z1],
            [x0, y1, z1],
        ]);
        for [a, b, c] in [
            [0u32, 3, 2],
            [0, 2, 1],
            [4, 5, 6],
            [4, 6, 7],
            [0, 1, 5],
            [0, 5, 4],
            [3, 7, 6],
            [3, 6, 2],
            [0, 4, 7],
            [0, 7, 3],
            [1, 2, 6],
            [1, 6, 5],
        ] {
            self.triangles.push([base + a, base + b, base + c]);
        }
        self.shells += 1;
        Ok(())
    }

    fn push_vertices(&mut self, points: &[[f64; 3]]) -> u32 {
        let base = self.vertices.len() as u32;
        self.vertices.extend_from_slice(points);
        base
    }
}

fn add_facade_bays(
    builder: &mut MeshBuilder,
    spec: &BuildingSpec,
    window_openings: &mut u32,
) -> SdkResult<()> {
    let width = spec.width;
    let depth = spec.depth;
    let t = spec.wall_thickness;
    let half_w = width / 2.0;
    let half_d = depth / 2.0;
    let bays_x = spec.bays_x;
    let bays_y = spec.bays_y;
    for storey in 0..spec.storeys {
        let base = spec.plinth_height + storey as f64 * spec.storey_height;
        let top = base + spec.storey_height;
        let sill_height = spec.storey_height * spec.sill_ratio;
        let window_height = spec.storey_height * spec.window_height_ratio;
        let sill_bottom = base;
        let sill_top = base + sill_height;
        let window_bottom = sill_top;
        let window_top = window_bottom + window_height;
        let lintel_bottom = window_top;
        let lintel_top = top;

        // Facades normal to +/-X are divided along Y.
        for (x_outer, inward) in [(half_w, -1.0f64), (-half_w, 1.0f64)] {
            let x_inner = x_outer + inward * t;
            let (x_lo, x_hi) = if x_outer < x_inner {
                (x_outer, x_inner)
            } else {
                (x_inner, x_outer)
            };
            let bay = depth / bays_y as f64;
            for index in 0..bays_y {
                let y0 = -half_d + bay * index as f64;
                let y1 = y0 + bay;
                let margin = bay * spec.bay_margin_ratio;
                let opening_y0 = y0 + margin;
                let opening_y1 = y1 - margin;
                builder.box_from_bounds([x_lo, y0, base], [x_hi, opening_y0, top])?;
                builder.box_from_bounds([x_lo, opening_y1, base], [x_hi, y1, top])?;
                builder.box_from_bounds(
                    [x_lo, opening_y0, sill_bottom],
                    [x_hi, opening_y1, sill_top],
                )?;
                builder.box_from_bounds(
                    [x_lo, opening_y0, lintel_bottom],
                    [x_hi, opening_y1, lintel_top],
                )?;
                window_openings_add(window_openings)?;
                if spec.glazing {
                    let pane_lo = (x_lo + x_hi) / 2.0 - 0.015;
                    let pane_hi = (x_lo + x_hi) / 2.0 + 0.015;
                    builder.box_from_bounds(
                        [pane_lo, opening_y0, window_bottom],
                        [pane_hi, opening_y1, window_top],
                    )?;
                    let pane_width = opening_y1 - opening_y0;
                    for mullion in 1..=spec.mullions {
                        let y =
                            opening_y0 + pane_width * mullion as f64 / (spec.mullions + 1) as f64;
                        builder.box_from_bounds(
                            [pane_lo - 0.03, y - 0.03, window_bottom],
                            [pane_hi + 0.03, y + 0.03, window_top],
                        )?;
                    }
                }
            }
        }
        // Facades normal to +/-Y are divided along X.
        for (y_outer, inward) in [(half_d, -1.0f64), (-half_d, 1.0f64)] {
            let y_inner = y_outer + inward * t;
            let (y_lo, y_hi) = if y_outer < y_inner {
                (y_outer, y_inner)
            } else {
                (y_inner, y_outer)
            };
            let bay = width / bays_x as f64;
            for index in 0..bays_x {
                let x0 = -half_w + bay * index as f64;
                let x1 = x0 + bay;
                let margin = bay * spec.bay_margin_ratio;
                let opening_x0 = x0 + margin;
                let opening_x1 = x1 - margin;
                builder.box_from_bounds([x0, y_lo, base], [opening_x0, y_hi, top])?;
                builder.box_from_bounds([opening_x1, y_lo, base], [x1, y_hi, top])?;
                builder.box_from_bounds(
                    [opening_x0, y_lo, sill_bottom],
                    [opening_x1, y_hi, sill_top],
                )?;
                builder.box_from_bounds(
                    [opening_x0, y_lo, lintel_bottom],
                    [opening_x1, y_hi, lintel_top],
                )?;
                window_openings_add(window_openings)?;
                if spec.glazing {
                    let pane_lo = (y_lo + y_hi) / 2.0 - 0.015;
                    let pane_hi = (y_lo + y_hi) / 2.0 + 0.015;
                    builder.box_from_bounds(
                        [opening_x0, pane_lo, window_bottom],
                        [opening_x1, pane_hi, window_top],
                    )?;
                    let pane_width = opening_x1 - opening_x0;
                    for mullion in 1..=spec.mullions {
                        let x =
                            opening_x0 + pane_width * mullion as f64 / (spec.mullions + 1) as f64;
                        builder.box_from_bounds(
                            [x - 0.03, pane_lo - 0.03, window_bottom],
                            [x + 0.03, pane_hi + 0.03, window_top],
                        )?;
                    }
                }
            }
        }
        if spec.cornice && storey + 1 < spec.storeys {
            let overhang = 0.08;
            let band = 0.12;
            let z0 = top - band / 2.0;
            let z1 = top + band / 2.0;
            let ow = half_w + overhang;
            let od = half_d + overhang;
            builder.box_from_bounds([-ow, -od, z0], [ow, -half_d, z1])?;
            builder.box_from_bounds([-ow, half_d, z0], [ow, od, z1])?;
            builder.box_from_bounds([-ow, -half_d, z0], [-half_w, half_d, z1])?;
            builder.box_from_bounds([half_w, -half_d, z0], [ow, half_d, z1])?;
        }
    }
    Ok(())
}

fn window_openings_add(counter: &mut u32) -> SdkResult<()> {
    *counter = counter
        .checked_add(1)
        .ok_or_else(|| invalid("window opening counter overflow"))?;
    Ok(())
}

fn add_roof(builder: &mut MeshBuilder, spec: &BuildingSpec, top: f64) -> SdkResult<()> {
    let half_w = spec.width / 2.0;
    let half_d = spec.depth / 2.0;
    match spec.roof {
        RoofSpec::Flat { parapet_height } => {
            let slab = 0.15;
            builder.box_from_bounds([-half_w, -half_d, top], [half_w, half_d, top + slab])?;
            let p = 0.2;
            let z1 = top + slab + parapet_height;
            let z0 = top + slab;
            builder.box_from_bounds([-half_w, -half_d, z0], [half_w, -half_d + p, z1])?;
            builder.box_from_bounds([-half_w, half_d - p, z0], [half_w, half_d, z1])?;
            builder.box_from_bounds([-half_w, -half_d + p, z0], [-half_w + p, half_d - p, z1])?;
            builder.box_from_bounds([half_w - p, -half_d + p, z0], [half_w, half_d - p, z1])?;
        }
        RoofSpec::Gable { rise } => {
            let a = [-half_w, -half_d, top];
            let b = [half_w, -half_d, top];
            let c = [half_w, half_d, top];
            let d = [-half_w, half_d, top];
            let r0 = [-half_w, 0.0, top + rise];
            let r1 = [half_w, 0.0, top + rise];
            let base = builder.push_vertices(&[a, b, c, d, r0, r1]);
            let (v_a, v_b, v_c, v_d, v_r0, v_r1) =
                (base, base + 1, base + 2, base + 3, base + 4, base + 5);
            for [x, y, z] in [
                [v_a, v_b, v_r1],
                [v_a, v_r1, v_r0],
                [v_c, v_d, v_r0],
                [v_c, v_r0, v_r1],
                [v_a, v_r0, v_d],
                [v_b, v_c, v_r1],
                [v_a, v_d, v_c],
                [v_a, v_c, v_b],
            ] {
                builder.triangles.push([x, y, z]);
            }
            builder.shells += 1;
        }
        RoofSpec::Hip { rise } => {
            let a = [-half_w, -half_d, top];
            let b = [half_w, -half_d, top];
            let c = [half_w, half_d, top];
            let d = [-half_w, half_d, top];
            let z = top + rise;
            if spec.width >= spec.depth {
                let ridge_half = (spec.width - spec.depth) / 2.0;
                if ridge_half <= 1e-12 {
                    let apex = [0.0, 0.0, z];
                    let base = builder.push_vertices(&[a, b, c, d, apex]);
                    let (va, vb, vc, vd, vs) = (base, base + 1, base + 2, base + 3, base + 4);
                    for [x, y, w] in [
                        [va, vb, vs],
                        [vb, vc, vs],
                        [vc, vd, vs],
                        [vd, va, vs],
                        [va, vd, vc],
                        [va, vc, vb],
                    ] {
                        builder.triangles.push([x, y, w]);
                    }
                } else {
                    let r0 = [-ridge_half, 0.0, z];
                    let r1 = [ridge_half, 0.0, z];
                    let base = builder.push_vertices(&[a, b, c, d, r0, r1]);
                    let (va, vb, vc, vd, vr0, vr1) =
                        (base, base + 1, base + 2, base + 3, base + 4, base + 5);
                    for [x, y, w] in [
                        [va, vb, vr1],
                        [va, vr1, vr0],
                        [vc, vd, vr0],
                        [vc, vr0, vr1],
                        [va, vr0, vd],
                        [vb, vc, vr1],
                        [va, vd, vc],
                        [va, vc, vb],
                    ] {
                        builder.triangles.push([x, y, w]);
                    }
                }
            } else {
                let ridge_half = (spec.depth - spec.width) / 2.0;
                let s0 = [0.0, -ridge_half, z];
                let s1 = [0.0, ridge_half, z];
                let base = builder.push_vertices(&[a, b, c, d, s0, s1]);
                let (va, vb, vc, vd, vs0, vs1) =
                    (base, base + 1, base + 2, base + 3, base + 4, base + 5);
                for [x, y, w] in [
                    [vb, vc, vs1],
                    [vb, vs1, vs0],
                    [vd, va, vs0],
                    [vd, vs0, vs1],
                    [va, vb, vs0],
                    [vc, vd, vs1],
                    [va, vd, vc],
                    [va, vc, vb],
                ] {
                    builder.triangles.push([x, y, w]);
                }
            }
            builder.shells += 1;
        }
    }
    Ok(())
}

/// Generate a parametric building. `bays_x`/`bays_y` of zero auto-select roughly
/// three-metre bays (clamped to 1..=24).
pub fn generate_building(spec: &BuildingSpec) -> SdkResult<BuildingReport> {
    let finite = [
        spec.width,
        spec.depth,
        spec.storey_height,
        spec.plinth_height,
        spec.wall_thickness,
        spec.bay_margin_ratio,
        spec.window_height_ratio,
        spec.sill_ratio,
    ]
    .iter()
    .all(|value| value.is_finite());
    if !finite
        || !(1.0..=200.0).contains(&spec.width)
        || !(1.0..=200.0).contains(&spec.depth)
        || !(2.0..=8.0).contains(&spec.storey_height)
        || !(1..=40).contains(&spec.storeys)
        || !(0.0..=3.0).contains(&spec.plinth_height)
        || !(0.05..=0.6).contains(&spec.wall_thickness)
        || spec.wall_thickness * 2.0 >= spec.width.min(spec.depth)
        || !(0.05..=0.35).contains(&spec.bay_margin_ratio)
        || !(0.2..=0.7).contains(&spec.window_height_ratio)
        || !(0.15..=0.4).contains(&spec.sill_ratio)
        || spec.window_height_ratio + spec.sill_ratio > 0.9
        || spec.mullions > 4
    {
        return Err(invalid("building specification is outside valid ranges"));
    }
    let bays_x = if spec.bays_x == 0 {
        ((spec.width / 3.0).round() as u32).clamp(1, 24)
    } else {
        spec.bays_x
    };
    let bays_y = if spec.bays_y == 0 {
        ((spec.depth / 3.0).round() as u32).clamp(1, 24)
    } else {
        spec.bays_y
    };
    if !(1..=24).contains(&bays_x) || !(1..=24).contains(&bays_y) {
        return Err(invalid("bays must be in 1..=24"));
    }
    let perimeter_bays = bays_x * 2 + bays_y * 2;
    let storey_bay_work = spec.storeys as u64 * perimeter_bays as u64;
    if storey_bay_work > 2_400 {
        return Err(invalid("storeys multiplied by facade bays exceeds budget"));
    }
    match spec.roof {
        RoofSpec::Flat { parapet_height } => {
            if !parapet_height.is_finite() || !(0.1..=3.0).contains(&parapet_height) {
                return Err(invalid("parapet_height must be in 0.1..=3.0"));
            }
        }
        RoofSpec::Gable { rise } | RoofSpec::Hip { rise } => {
            if !rise.is_finite() || !(0.2..=25.0).contains(&rise) {
                return Err(invalid("roof rise must be in 0.2..=25.0"));
            }
        }
    }
    let mut builder = MeshBuilder::new();
    let mut window_openings = 0u32;
    let half_w = spec.width / 2.0;
    let half_d = spec.depth / 2.0;
    let wall_top = spec.plinth_height + spec.storeys as f64 * spec.storey_height;
    if spec.plinth_height > 0.0 {
        let overhang = 0.25;
        builder.box_from_bounds(
            [-half_w - overhang, -half_d - overhang, 0.0],
            [half_w + overhang, half_d + overhang, spec.plinth_height],
        )?;
    }
    match spec.detail {
        DetailLevel::Facade => {
            add_facade_bays(&mut builder, spec, &mut window_openings)?;
        }
        DetailLevel::Massing => {
            builder.box_from_bounds(
                [-half_w, -half_d, spec.plinth_height],
                [half_w, half_d, wall_top],
            )?;
        }
    }
    add_roof(&mut builder, spec, wall_top)?;
    let mesh = MeshInput {
        vertices: builder.vertices,
        triangles: builder.triangles,
    };
    let inspection = inspect(&mesh)?;
    let roof_height = match spec.roof {
        RoofSpec::Flat { parapet_height } => 0.15 + parapet_height,
        RoofSpec::Gable { rise } | RoofSpec::Hip { rise } => rise,
    };
    let footprint_area = spec.width * spec.depth;
    Ok(BuildingReport {
        footprint_area_m2: footprint_area,
        gross_floor_area_m2: footprint_area * spec.storeys as f64,
        total_height_m: wall_top + roof_height,
        storeys: spec.storeys,
        bays_x,
        bays_y,
        window_openings,
        component_shells: builder.shells,
        triangle_count: mesh.triangles.len(),
        vertex_count: mesh.vertices.len(),
        detail: spec.detail,
        inspection,
        mesh,
    })
}
