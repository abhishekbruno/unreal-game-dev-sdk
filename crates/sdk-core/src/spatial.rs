//! Offline point queries in one coordinate frame, with integer centimetre precision.
use std::collections::{BTreeMap, BinaryHeap};
use std::ops::Bound::Included;

use serde::{Deserialize, Serialize, Serializer};
use thiserror::Error;
use uuid::Uuid;

pub type Point = [i64; 3];
type Cell = [i64; 3];
pub const COORDINATE_LIMIT: i64 = 1 << 40;
pub const MAX_ENTITIES: usize = 50_000;
pub const MAX_CELLS: usize = 4_096;
pub const MAX_RESULTS: usize = 8_192;
pub const MAX_QUERIES: usize = 64;
const MAX_CANDIDATES: usize = 1_000_000;
const ENTITY_CREDIT: usize = 512;
const CELL_CREDIT: usize = 128;
const BASE_CREDIT: usize = 1024;
const RESULT_CREDIT: usize = 128;
pub const MAX_MEMORY_BUDGET: usize = 32 * 1024 * 1024;

#[derive(Debug, Error, PartialEq, Eq)]
pub enum SpatialError {
    #[error("coordinate outside the finite centimetre frame")]
    Coordinate,
    #[error("invalid spatial dimension or query bounds")]
    Dimensions,
    #[error("invalid world, frame, entity ID or generation")]
    Identity,
    #[error("point ID already exists")]
    Duplicate,
    #[error("point ID does not exist")]
    Missing,
    #[error("spatial limit exceeded: {0}")]
    Limit(&'static str),
}

pub type SpatialResult<T> = Result<T, SpatialError>;

/// Adapter conversion. Rounds to the nearest centimetre, with ties away from zero.
pub fn quantize_centimetres(value: [f64; 3]) -> SpatialResult<Point> {
    if value
        .iter()
        .any(|coordinate| !coordinate.is_finite() || coordinate.abs() > COORDINATE_LIMIT as f64)
    {
        return Err(SpatialError::Coordinate);
    }
    Ok(value.map(|coordinate| coordinate.round() as i64))
}

fn validate_point(point: Point) -> SpatialResult<()> {
    if point
        .iter()
        .any(|&p| !(-COORDINATE_LIMIT..=COORDINATE_LIMIT).contains(&p))
    {
        return Err(SpatialError::Coordinate);
    }
    Ok(())
}

#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Query {
    Radius {
        center: Point,
        radius: i64,
    },
    Region {
        min: Point,
        max: Point,
    },
    Nearest {
        center: Point,
        radius: i64,
        count: usize,
    },
}

fn serialize_distance<S: Serializer>(
    value: &Option<i128>,
    serializer: S,
) -> Result<S::Ok, S::Error> {
    match value {
        Some(distance) => serializer.serialize_str(&distance.to_string()),
        None => serializer.serialize_none(),
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize)]
pub struct Hit {
    /// Decimal string on the wire so large squared distances survive JSON number conversions.
    #[serde(serialize_with = "serialize_distance")]
    pub distance_squared: Option<i128>,
    pub id: Uuid,
}

struct Bounds {
    min: Point,
    max: Point,
    radius: Option<(Point, i128)>,
    nearest: Option<usize>,
}

impl Query {
    fn bounds(self) -> SpatialResult<Bounds> {
        match self {
            Self::Region { min, max } => {
                validate_point(min)?;
                validate_point(max)?;
                if (0..3).any(|axis| min[axis] > max[axis]) {
                    return Err(SpatialError::Dimensions);
                }
                Ok(Bounds {
                    min,
                    max,
                    radius: None,
                    nearest: None,
                })
            }
            Self::Radius { center, radius } | Self::Nearest { center, radius, .. } => {
                validate_point(center)?;
                if !(0..=2 * COORDINATE_LIMIT).contains(&radius) {
                    return Err(SpatialError::Dimensions);
                }
                let nearest = match self {
                    Self::Nearest { count, .. } if (1..=MAX_RESULTS).contains(&count) => {
                        Some(count)
                    }
                    Self::Nearest { .. } => return Err(SpatialError::Dimensions),
                    _ => None,
                };
                Ok(Bounds {
                    min: center.map(|axis| (axis - radius).max(-COORDINATE_LIMIT)),
                    max: center.map(|axis| (axis + radius).min(COORDINATE_LIMIT)),
                    radius: Some((center, i128::from(radius).pow(2))),
                    nearest,
                })
            }
        }
    }
}

/// One writer owns both ordered indexes. Publish a prepared generation to readers as a unit.
#[derive(Debug, Clone, Copy, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum QueryStrategy {
    #[default]
    Auto,
    Grid,
    FullScan,
}

#[derive(Debug, Serialize)]
pub struct Density {
    pub entities: usize,
    pub occupied_cells: usize,
    pub peak_cell_occupancy: usize,
}

#[derive(Debug, Serialize)]
pub struct QueryTelemetry {
    pub selected: QueryStrategy,
    pub cells_in_range: String,
    pub estimated_index_candidates: usize,
    pub exact_estimate: bool,
    pub estimated_grid_work: usize,
    pub estimated_scan_work: usize,
    pub candidates_checked: usize,
}

pub struct PointGrid {
    edge: i64,
    max_entities: usize,
    memory_budget: usize,
    points: BTreeMap<Uuid, usize>,
    scan_rows: Vec<(Uuid, Point)>,
    cells: BTreeMap<(Cell, Uuid), Point>,
    occupancy: BTreeMap<Cell, usize>,
}

impl PointGrid {
    /// Memory credit covers index entries and query scratch. It is a conservative SDK accounting
    /// budget, distinct from allocator metadata, transport buffers and process RSS.
    pub fn new(edge: i64, max_entities: usize, memory_budget: usize) -> SpatialResult<Self> {
        if !(1..=COORDINATE_LIMIT).contains(&edge) {
            return Err(SpatialError::Dimensions);
        }
        if max_entities > MAX_ENTITIES {
            return Err(SpatialError::Limit("entities"));
        }
        if !(BASE_CREDIT..=MAX_MEMORY_BUDGET).contains(&memory_budget) {
            return Err(SpatialError::Limit("memory budget"));
        }
        Ok(Self {
            edge,
            max_entities,
            memory_budget,
            points: BTreeMap::new(),
            scan_rows: Vec::new(),
            cells: BTreeMap::new(),
            occupancy: BTreeMap::new(),
        })
    }

    pub fn accounted_index_bytes(&self) -> usize {
        BASE_CREDIT
            + self.points.len() * ENTITY_CREDIT
            + self.occupancy.len() * CELL_CREDIT
            + self.scan_rows.capacity() * std::mem::size_of::<(Uuid, Point)>()
    }

    pub fn density(&self) -> Density {
        Density {
            entities: self.points.len(),
            occupied_cells: self.occupancy.len(),
            peak_cell_occupancy: self.occupancy.values().copied().max().unwrap_or(0),
        }
    }

    fn decrement(&mut self, cell: Cell) {
        let count = self.occupancy.get_mut(&cell).expect("occupied cell");
        *count -= 1;
        if *count == 0 {
            self.occupancy.remove(&cell);
        }
    }

    fn cell(&self, point: Point) -> Cell {
        point.map(|axis| axis.div_euclid(self.edge))
    }

    pub fn insert(&mut self, id: Uuid, point: Point) -> SpatialResult<()> {
        validate_point(point)?;
        if id.is_nil() {
            return Err(SpatialError::Identity);
        }
        if self.points.contains_key(&id) {
            return Err(SpatialError::Duplicate);
        }
        if self.points.len() >= self.max_entities {
            return Err(SpatialError::Limit("entities"));
        }
        let cell = self.cell(point);
        let growth = if self.scan_rows.len() == self.scan_rows.capacity() {
            self.scan_rows
                .capacity()
                .max(4)
                .min(self.max_entities - self.scan_rows.len())
        } else {
            0
        };
        let additional = ENTITY_CREDIT
            + usize::from(!self.occupancy.contains_key(&cell)) * CELL_CREDIT
            + growth * std::mem::size_of::<(Uuid, Point)>();
        if self.accounted_index_bytes() + additional > self.memory_budget {
            return Err(SpatialError::Limit("memory budget"));
        }
        if growth != 0 {
            self.scan_rows
                .try_reserve_exact(growth)
                .map_err(|_| SpatialError::Limit("scan allocation"))?;
        }
        self.points.insert(id, self.scan_rows.len());
        self.scan_rows.push((id, point));
        self.cells.insert((cell, id), point);
        *self.occupancy.entry(cell).or_default() += 1;
        Ok(())
    }

    pub fn remove(&mut self, id: Uuid) -> SpatialResult<()> {
        let slot = self.points.remove(&id).ok_or(SpatialError::Missing)?;
        let (_, point) = self.scan_rows.swap_remove(slot);
        if let Some((moved, _)) = self.scan_rows.get(slot) {
            self.points.insert(*moved, slot);
        }
        let cell = self.cell(point);
        self.cells.remove(&(cell, id));
        self.decrement(cell);
        Ok(())
    }

    pub fn update(&mut self, id: Uuid, point: Point) -> SpatialResult<()> {
        validate_point(point)?;
        let slot = *self.points.get(&id).ok_or(SpatialError::Missing)?;
        let old = self.scan_rows[slot].1;
        let old_key = (self.cell(old), id);
        let new_key = (self.cell(point), id);
        if old_key != new_key {
            if self.occupancy[&old_key.0] > 1
                && !self.occupancy.contains_key(&new_key.0)
                && self.accounted_index_bytes() + CELL_CREDIT > self.memory_budget
            {
                return Err(SpatialError::Limit("memory budget"));
            }
            self.cells.remove(&old_key);
            self.decrement(old_key.0);
            *self.occupancy.entry(new_key.0).or_default() += 1;
        }
        self.cells.insert(new_key, point);
        self.scan_rows[slot].1 = point;
        Ok(())
    }

    pub fn query(&self, query: Query) -> SpatialResult<Vec<Hit>> {
        self.query_with_strategy(query, QueryStrategy::Auto)
            .map(|(hits, _)| hits)
    }

    pub fn query_with_strategy(
        &self,
        query: Query,
        strategy: QueryStrategy,
    ) -> SpatialResult<(Vec<Hit>, QueryTelemetry)> {
        let mut candidates = MAX_CANDIDATES;
        self.query_counted(
            query,
            strategy,
            &mut candidates,
            self.memory_budget,
            MAX_RESULTS,
        )
    }

    fn query_counted(
        &self,
        query: Query,
        strategy: QueryStrategy,
        candidates: &mut usize,
        budget: usize,
        result_limit: usize,
    ) -> SpatialResult<(Vec<Hit>, QueryTelemetry)> {
        let bounds = query.bounds()?;
        let lo = self.cell(bounds.min);
        let hi = self.cell(bounds.max);
        let cell_count: i128 = (0..3)
            .map(|axis| i128::from(hi[axis] - lo[axis] + 1))
            .product();
        let cells = || {
            (lo[0]..=hi[0]).flat_map(move |x| {
                (lo[1]..=hi[1]).flat_map(move |y| (lo[2]..=hi[2]).map(move |z| [x, y, z]))
            })
        };
        let n = self.points.len();
        let bounded_grid = cell_count <= MAX_CELLS as i128;
        let dense = n > self.occupancy.len() * 8;
        let exact_estimate = bounded_grid && dense && strategy == QueryStrategy::Auto;
        let estimated = if exact_estimate {
            cells()
                .map(|cell| self.occupancy.get(&cell).copied().unwrap_or(0))
                .sum()
        } else {
            (cell_count.min(n as i128) as usize)
                .saturating_mul(n.div_ceil(self.occupancy.len().max(1)))
                .min(n)
        };
        let grid_work = (cell_count.min(usize::MAX as i128) as usize)
            .saturating_mul(12)
            .saturating_add(estimated.saturating_mul(if dense { 12 } else { 2 }));
        let selected = match strategy {
            QueryStrategy::Grid if !bounded_grid => return Err(SpatialError::Limit("grid cells")),
            QueryStrategy::Auto if !bounded_grid || grid_work >= n => QueryStrategy::FullScan,
            QueryStrategy::Auto => QueryStrategy::Grid,
            forced => forced,
        };
        let before = *candidates;
        let room = budget.saturating_sub(self.accounted_index_bytes()) / RESULT_CREDIT;
        let capacity = room.min(result_limit).min(self.points.len());
        let mut hits = BinaryHeap::new();
        let mut all = Vec::new();
        let mut visit = |id, point: Point| -> SpatialResult<()> {
            *candidates = candidates
                .checked_sub(1)
                .ok_or(SpatialError::Limit("candidate work"))?;
            if (0..3).any(|axis| point[axis] < bounds.min[axis] || point[axis] > bounds.max[axis]) {
                return Ok(());
            }
            let distance_squared = if let Some((center, limit)) = bounds.radius {
                let d: i128 = (0..3)
                    .map(|axis| i128::from(point[axis] - center[axis]).pow(2))
                    .sum();
                if d > limit {
                    return Ok(());
                }
                Some(d)
            } else {
                None
            };
            let hit = Hit {
                distance_squared,
                id,
            };
            if bounds.nearest.is_none() {
                if all.len() == capacity {
                    return Err(SpatialError::Limit("query results or memory"));
                }
                if all.len() == all.capacity() {
                    all.try_reserve_exact(all.capacity().max(4).min(capacity - all.len()))
                        .map_err(|_| SpatialError::Limit("query allocation"))?;
                }
                all.push(hit);
                return Ok(());
            }
            if bounds.nearest.is_some_and(|count| hits.len() == count) {
                if let Some(mut worst) = hits.peek_mut()
                    && hit < *worst
                {
                    *worst = hit;
                }
                return Ok(());
            }
            if hits.len() == capacity {
                return Err(SpatialError::Limit("query results or memory"));
            }
            if hits.len() == hits.capacity() {
                let step = hits.capacity().max(4).min(capacity - hits.len());
                hits.try_reserve_exact(step)
                    .map_err(|_| SpatialError::Limit("query allocation"))?;
            }
            hits.push(hit);
            Ok(())
        };
        // A large or sparse cell box is cheaper to scan by stable ID than to enumerate.
        if selected == QueryStrategy::FullScan {
            for &(id, point) in &self.scan_rows {
                visit(id, point)?;
            }
        } else {
            for cell in cells() {
                let range = (Included((cell, Uuid::nil())), Included((cell, Uuid::max())));
                for (&(_, id), &point) in self.cells.range(range) {
                    visit(id, point)?;
                }
            }
        }
        let output = if bounds.nearest.is_some() {
            hits.into_sorted_vec()
        } else {
            all.sort_unstable();
            all
        };
        Ok((
            output,
            QueryTelemetry {
                selected,
                cells_in_range: cell_count.to_string(),
                estimated_index_candidates: estimated,
                exact_estimate,
                estimated_grid_work: grid_work,
                estimated_scan_work: n,
                candidates_checked: before - *candidates,
            },
        ))
    }
}

#[derive(Debug, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Mutation {
    Insert { id: Uuid, point: Point },
    Move { id: Uuid, point: Point },
    Remove { id: Uuid },
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SpatialBatchV1 {
    pub version: u32,
    pub world: Uuid,
    pub frame: String,
    pub generation: u64,
    pub cell_edge_cm: i64,
    pub entity_limit: usize,
    pub memory_budget_bytes: usize,
    pub mutations: Vec<Mutation>,
    pub queries: Vec<Query>,
}

#[derive(Debug, Serialize)]
pub struct SpatialBatchResult {
    pub world: Uuid,
    pub frame: String,
    pub generation: u64,
    pub accounted_index_bytes: usize,
    pub results: Vec<Vec<Hit>>,
    pub density: Density,
    pub telemetry: Vec<QueryTelemetry>,
}

/// Execute one in-memory fixture. Repeated IDs may occur across successive commands.
/// A failed command or query publishes no result and retains no server-side state.
pub fn run_batch(batch: SpatialBatchV1) -> SpatialResult<SpatialBatchResult> {
    run_batch_with_strategy(batch, QueryStrategy::Auto)
}

pub fn run_batch_with_strategy(
    batch: SpatialBatchV1,
    strategy: QueryStrategy,
) -> SpatialResult<SpatialBatchResult> {
    if batch.version != 1
        || batch.world.is_nil()
        || batch.generation > crate::world_state::MAX_REVISION
        || batch.frame.is_empty()
        || batch.frame.len() > 64
        || !batch
            .frame
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
    {
        return Err(SpatialError::Identity);
    }
    if batch.mutations.len() > MAX_ENTITIES * 2 || batch.queries.len() > MAX_QUERIES {
        return Err(SpatialError::Limit("batch operations"));
    }
    let mut grid = PointGrid::new(
        batch.cell_edge_cm,
        batch.entity_limit,
        batch.memory_budget_bytes,
    )?;
    for mutation in batch.mutations {
        match mutation {
            Mutation::Insert { id, point } => grid.insert(id, point)?,
            Mutation::Move { id, point } => grid.update(id, point)?,
            Mutation::Remove { id } => grid.remove(id)?,
        }
    }
    let mut results = Vec::with_capacity(batch.queries.len());
    let mut telemetry = Vec::with_capacity(batch.queries.len());
    let mut budget = batch.memory_budget_bytes;
    let mut result_limit = MAX_RESULTS;
    let mut candidates = MAX_CANDIDATES;
    for query in batch.queries {
        let (hits, trace) =
            grid.query_counted(query, strategy, &mut candidates, budget, result_limit)?;
        telemetry.push(trace);
        result_limit -= hits.len();
        budget = budget
            .checked_sub(hits.capacity() * RESULT_CREDIT)
            .filter(|remaining| *remaining >= grid.accounted_index_bytes())
            .ok_or(SpatialError::Limit("batch result memory"))?;
        results.push(hits);
    }
    Ok(SpatialBatchResult {
        world: batch.world,
        frame: batch.frame,
        generation: batch.generation,
        accounted_index_bytes: grid.accounted_index_bytes(),
        results,
        density: grid.density(),
        telemetry,
    })
}
