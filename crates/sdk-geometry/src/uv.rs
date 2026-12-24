//! Deterministic shelf packing for rectangular UV islands, with optional 90-degree
//! rotation and power-of-two atlas sizing.

use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

const MAX_ISLANDS: usize = 4096;

fn invalid(message: &str) -> SdkError {
    SdkError::Workflow(message.into())
}

fn d_one() -> f64 {
    1.0
}
fn d_true() -> bool {
    true
}
fn d_min_size() -> f64 {
    1.0
}

#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct UvIsland {
    pub width: f64,
    pub height: f64,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct UvPackRequest {
    pub islands: Vec<UvIsland>,
    #[serde(default = "d_one")]
    pub padding: f64,
    #[serde(default = "d_true")]
    pub allow_rotation: bool,
    #[serde(default = "d_true")]
    pub power_of_two: bool,
    #[serde(default = "d_min_size")]
    pub min_atlas_size: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct UvPlacement {
    pub index: usize,
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub rotated: bool,
}

#[derive(Debug, Clone, Serialize)]
pub struct UvPackReport {
    pub atlas_width: f64,
    pub atlas_height: f64,
    pub padding: f64,
    pub island_count: usize,
    pub occupied_area_ratio: f64,
    pub placements: Vec<UvPlacement>,
}

fn next_power_of_two(value: f64) -> f64 {
    if value <= 1.0 {
        return 1.0;
    }
    let exponent = value.log2().ceil();
    2.0f64.powf(exponent)
}

fn shelf_pack(
    order: &[(usize, f64, f64, bool)],
    bin_width: f64,
    padding: f64,
) -> (Vec<UvPlacement>, f64) {
    let mut placements = Vec::with_capacity(order.len());
    let mut cursor_x = padding;
    let mut shelf_y = padding;
    let mut shelf_height = 0.0f64;
    let mut used_height = padding + padding;
    for &(index, width, height, rotated) in order {
        if cursor_x + width + padding > bin_width + 1e-12 && cursor_x > padding {
            shelf_y += shelf_height + padding;
            cursor_x = padding;
            shelf_height = 0.0;
        }
        placements.push(UvPlacement {
            index,
            x: cursor_x,
            y: shelf_y,
            width,
            height,
            rotated,
        });
        cursor_x += width + padding;
        shelf_height = shelf_height.max(height);
        used_height = used_height.max(shelf_y + shelf_height + padding);
    }
    (placements, used_height)
}

/// Shelf-pack islands in a deterministic order. Candidate bin widths are tested
/// from the next power of two above the widest island up to a wide single-shelf
/// layout; the layout minimising atlas area wins (ties prefer the narrower bin).
pub fn pack_uv(request: &UvPackRequest) -> SdkResult<UvPackReport> {
    if request.islands.is_empty() || request.islands.len() > MAX_ISLANDS {
        return Err(invalid("island count must be in 1..=4096"));
    }
    if !request.padding.is_finite() || request.padding < 0.0 || request.padding > 0.25 {
        return Err(invalid("padding must be in 0..=0.25"));
    }
    if !request.min_atlas_size.is_finite()
        || request.min_atlas_size <= 0.0
        || request.min_atlas_size > 65_536.0
    {
        return Err(invalid("min_atlas_size must be in (0, 65536]"));
    }
    if request.islands.iter().any(|island| {
        !island.width.is_finite()
            || !island.height.is_finite()
            || island.width <= 0.0
            || island.height <= 0.0
            || island.width > 65_536.0
            || island.height > 65_536.0
    }) {
        return Err(invalid("island dimensions must be finite and positive"));
    }
    let mut order: Vec<(usize, f64, f64, bool)> = request
        .islands
        .iter()
        .enumerate()
        .map(|(index, island)| {
            let mut width = island.width;
            let mut height = island.height;
            let mut rotated = false;
            if request.allow_rotation && height > width {
                std::mem::swap(&mut width, &mut height);
                rotated = true;
            }
            (index, width, height, rotated)
        })
        .collect();
    order.sort_by(|a, b| {
        b.2.total_cmp(&a.2)
            .then_with(|| b.1.total_cmp(&a.1))
            .then_with(|| a.0.cmp(&b.0))
    });
    let widest = order
        .iter()
        .map(|item| item.1)
        .fold(request.min_atlas_size, f64::max);
    let single_shelf_width: f64 = order
        .iter()
        .map(|item| item.1 + request.padding)
        .sum::<f64>()
        + request.padding;
    let mut candidates: Vec<f64> = Vec::new();
    let start = if request.power_of_two {
        next_power_of_two(widest)
    } else {
        widest
    };
    let mut width = start;
    while width < single_shelf_width + request.padding {
        candidates.push(width);
        width = if request.power_of_two {
            width * 2.0
        } else {
            width + (single_shelf_width - widest).max(1.0) / 8.0
        };
    }
    candidates.push(single_shelf_width + request.padding);
    candidates.sort_by(|a, b| a.total_cmp(b));
    candidates.dedup_by(|a, b| (*a - *b).abs() < 1e-9);
    let total_island_area: f64 = request.islands.iter().map(|i| i.width * i.height).sum();
    let mut best: Option<(f64, f64, f64, Vec<UvPlacement>)> = None;
    for candidate_width in candidates {
        let bin_width = if request.power_of_two {
            next_power_of_two(candidate_width)
        } else {
            candidate_width
        };
        let (placements, used_height) = shelf_pack(&order, bin_width, request.padding);
        if placements.len() != order.len() {
            continue;
        }
        let atlas_height = if request.power_of_two {
            next_power_of_two(used_height.max(request.min_atlas_size))
        } else {
            used_height.max(request.min_atlas_size)
        };
        let candidate = (bin_width, atlas_height);
        let better = match best.as_ref() {
            None => true,
            Some((best_width, best_height, _, _)) => {
                layout_better(candidate, (*best_width, *best_height))
            }
        };
        if better {
            best = Some((
                bin_width,
                atlas_height,
                bin_width * atlas_height,
                placements,
            ));
        }
    }
    let (atlas_width, atlas_height, _, mut placements) =
        best.ok_or_else(|| invalid("no packing candidate fitted the islands"))?;
    placements.sort_by_key(|placement| placement.index);
    Ok(UvPackReport {
        atlas_width,
        atlas_height,
        padding: request.padding,
        island_count: entries_count(&order),
        occupied_area_ratio: total_island_area / (atlas_width * atlas_height),
        placements,
    })
}

/// Compare layouts by smallest atlas area, then smallest longest side (so a
/// square atlas is preferred over a thin strip of equal area), then shortest
/// height, then narrowest width.
fn layout_better(candidate: (f64, f64), best: (f64, f64)) -> bool {
    let (cw, ch) = candidate;
    let (bw, bh) = best;
    let candidate_area = cw * ch;
    let best_area = bw * bh;
    let tolerance = 1e-9 * best_area.max(1.0);
    if (candidate_area - best_area).abs() > tolerance {
        return candidate_area < best_area;
    }
    let candidate_longest = cw.max(ch);
    let best_longest = bw.max(bh);
    if candidate_longest < best_longest - 1e-9 {
        return true;
    }
    if candidate_longest > best_longest + 1e-9 {
        return false;
    }
    if (ch - bh).abs() > 1e-9 {
        return ch < bh;
    }
    cw < bw - 1e-9
}

fn entries_count(order: &[(usize, f64, f64, bool)]) -> usize {
    order.len()
}
