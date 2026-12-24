//! Run with cargo run --release -p sdk-core --example spatial_bench.
use std::alloc::{GlobalAlloc, Layout, System};
use std::hint::black_box;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::Instant;

use sdk_core::spatial::{Hit, MAX_MEMORY_BUDGET, Point, PointGrid, Query, QueryStrategy};
use uuid::Uuid;

struct Accounting;
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);

fn allocated(bytes: usize) {
    PEAK.fetch_max(LIVE.fetch_add(bytes, Relaxed) + bytes, Relaxed);
}

// All layouts and pointers are forwarded unchanged to System. Counters only track requested bytes.
unsafe impl GlobalAlloc for Accounting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let pointer = unsafe { System.alloc(layout) };
        if !pointer.is_null() {
            allocated(layout.size());
        }
        pointer
    }

    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        LIVE.fetch_sub(layout.size(), Relaxed);
        unsafe { System.dealloc(pointer, layout) };
    }
}

#[global_allocator]
static ALLOCATOR: Accounting = Accounting;

type Row = (Uuid, Point);

fn sample(seed: &mut u64, range: i64) -> i64 {
    *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
    ((*seed >> 32) % range as u64) as i64
}

fn scan(rows: &[Row], center: Point, radius: i64) -> Vec<Hit> {
    let cap = i128::from(radius).pow(2);
    let mut hits: Vec<_> = rows
        .iter()
        .filter_map(|&(id, point)| {
            let delta = std::array::from_fn::<_, 3, _>(|axis| point[axis] - center[axis]);
            if delta.into_iter().any(|v| v.abs() > radius) {
                return None;
            }
            let distance = delta.into_iter().map(|v| i128::from(v).pow(2)).sum();
            (distance <= cap).then_some(Hit {
                distance_squared: Some(distance),
                id,
            })
        })
        .collect();
    hits.sort_unstable();
    hits
}

fn percentile(values: &mut [u128], percent: usize) -> u128 {
    values.sort_unstable();
    values[(percent * values.len()).div_ceil(100) - 1]
}

fn main() {
    println!(
        "distribution,entities,index_live_bytes,index_build_peak_bytes,grid_query_scratch_peak_bytes,scan_query_scratch_peak_bytes,index_accounted_bytes,insert_ns_per_op,move_ns_per_op,remove_ns_per_op,auto_p50_ns,auto_p95_ns,auto_p99_ns,scan_p50_ns,scan_p95_ns,scan_p99_ns,forced_grid_p95_ns,forced_scan_p95_ns,auto_grid_queries,auto_queries,selection_overhead_p50_ns,mean_hits"
    );
    for distribution in ["uniform", "clustered", "boundary"] {
        for count in [1_000, 10_000, 50_000] {
            measure(distribution, count);
        }
    }
}

fn measure(distribution: &str, count: usize) {
    const EDGE: i64 = 128;
    const RADIUS: i64 = 220;
    const QUERIES: usize = 64;
    let mut seed = 810_901;
    let rows: Vec<Row> = (0..count)
        .map(|i| {
            let point = match distribution {
                "uniform" => [(); 3].map(|_| sample(&mut seed, 5001) - 2500),
                "clustered" => std::array::from_fn(|axis| {
                    ((i >> axis) & 1) as i64 * 1600 + sample(&mut seed, 321) - 160
                }),
                _ => {
                    [(); 3].map(|_| (sample(&mut seed, 48) - 24) * EDGE + sample(&mut seed, 3) - 1)
                }
            };
            (Uuid::from_u128(i as u128 + 1), point)
        })
        .collect();
    let centers: [Point; QUERIES] =
        [(); QUERIES].map(|_| rows[sample(&mut seed, count as i64) as usize].1);
    let mut index_live = 0;
    let mut index_peak = 0;
    let mut grid_scratch = 0;
    let mut scan_scratch = 0;
    let mut accounted = 0;
    let mut matches = 0;
    let mut grid_times = Vec::with_capacity(5 * QUERIES);
    let mut scan_times = Vec::with_capacity(5 * QUERIES);
    let mut forced_grid = Vec::with_capacity(5 * QUERIES);
    let mut forced_scan = Vec::with_capacity(5 * QUERIES);
    let mut overhead = Vec::with_capacity(5 * QUERIES);
    let mut grid_selections = 0;
    let mut insert_times = [0; 5];
    let mut move_times = [0; 5];
    let mut remove_times = [0; 5];
    for repetition in 0..5 {
        let baseline = LIVE.load(Relaxed);
        PEAK.store(baseline, Relaxed);
        let mut grid = PointGrid::new(EDGE, count, MAX_MEMORY_BUDGET).unwrap();
        let start = Instant::now();
        for &(id, point) in &rows {
            grid.insert(id, point).unwrap();
        }
        insert_times[repetition] = start.elapsed().as_nanos() / count as u128;
        accounted = grid.accounted_index_bytes();
        index_live = index_live.max(LIVE.load(Relaxed) - baseline);
        index_peak = index_peak.max(PEAK.load(Relaxed) - baseline);
        for center in centers {
            // Alternate ordering to reduce systematic warm-cache effects.
            let index = |strategy| {
                grid.query_with_strategy(
                    Query::Radius {
                        center,
                        radius: RADIUS,
                    },
                    strategy,
                )
                .unwrap()
            };
            let exhaustive = || scan(&rows, center, RADIUS);
            if repetition == 0 {
                let expected = exhaustive();
                for strategy in [
                    QueryStrategy::Auto,
                    QueryStrategy::Grid,
                    QueryStrategy::FullScan,
                ] {
                    assert_eq!(index(strategy).0, expected);
                }
            }
            let timed_scan = || {
                let baseline = LIVE.load(Relaxed);
                PEAK.store(baseline, Relaxed);
                let start = Instant::now();
                let hits = exhaustive();
                let elapsed = start.elapsed().as_nanos();
                (
                    elapsed,
                    PEAK.load(Relaxed) - baseline,
                    black_box(hits.len()),
                )
            };
            let timed_index = |strategy| {
                let baseline = LIVE.load(Relaxed);
                PEAK.store(baseline, Relaxed);
                let start = Instant::now();
                let hits = index(strategy);
                let elapsed = start.elapsed().as_nanos();
                (
                    elapsed,
                    PEAK.load(Relaxed) - baseline,
                    black_box(hits.1.selected),
                )
            };
            let (scanned, auto) = if repetition % 2 == 0 {
                (timed_scan(), timed_index(QueryStrategy::Auto))
            } else {
                let auto = timed_index(QueryStrategy::Auto);
                (timed_scan(), auto)
            };
            let forced_a = timed_index(QueryStrategy::Grid).0;
            let forced_b = timed_index(QueryStrategy::FullScan).0;
            let selected_grid = auto.2 == QueryStrategy::Grid;
            grid_selections += usize::from(selected_grid);
            let matching_force = if selected_grid { forced_a } else { forced_b };
            overhead.push(auto.0 as i128 - matching_force as i128);
            grid_scratch = grid_scratch.max(auto.1);
            scan_scratch = scan_scratch.max(scanned.1);
            matches += scanned.2;
            grid_times.push(auto.0);
            scan_times.push(scanned.0);
            forced_grid.push(forced_a);
            forced_scan.push(forced_b);
        }
        let start = Instant::now();
        for &(id, point) in &rows {
            grid.update(id, [point[0] + EDGE, point[1], point[2]])
                .unwrap();
        }
        move_times[repetition] = start.elapsed().as_nanos() / count as u128;
        let start = Instant::now();
        for &(id, _) in &rows {
            grid.remove(id).unwrap();
        }
        remove_times[repetition] = start.elapsed().as_nanos() / count as u128;
    }
    let mean_hits = matches / scan_times.len();
    let auto_count = grid_times.len();
    overhead.sort_unstable();
    let selection_overhead = overhead[overhead.len() / 2];
    println!(
        "{distribution},{count},{index_live},{index_peak},{grid_scratch},{scan_scratch},{accounted},{},{},{},{},{},{},{},{},{},{},{},{grid_selections},{auto_count},{selection_overhead},{mean_hits}",
        percentile(&mut insert_times, 50),
        percentile(&mut move_times, 50),
        percentile(&mut remove_times, 50),
        percentile(&mut grid_times, 50),
        percentile(&mut grid_times, 95),
        percentile(&mut grid_times, 99),
        percentile(&mut scan_times, 50),
        percentile(&mut scan_times, 95),
        percentile(&mut scan_times, 99),
        percentile(&mut forced_grid, 95),
        percentile(&mut forced_scan, 95)
    );
}
