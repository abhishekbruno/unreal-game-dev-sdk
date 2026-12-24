use sdk_core::spatial::*;
use std::collections::BTreeMap;
use uuid::Uuid;

fn oracle(points: &BTreeMap<Uuid, Point>, query: Query) -> Vec<Hit> {
    let mut hits = Vec::new();
    for (&id, p) in points {
        match query {
            Query::Region { min, max } => {
                if p.iter()
                    .zip(min)
                    .zip(max)
                    .all(|((&v, lo), hi)| lo <= v && v <= hi)
                {
                    hits.push(Hit {
                        id,
                        distance_squared: None,
                    });
                }
            }
            Query::Radius { center, radius } | Query::Nearest { center, radius, .. } => {
                let d: i128 = p
                    .iter()
                    .zip(center)
                    .map(|(&v, c)| {
                        let delta = i128::from(v) - i128::from(c);
                        delta * delta
                    })
                    .sum();
                if d <= i128::from(radius) * i128::from(radius) {
                    hits.push(Hit {
                        id,
                        distance_squared: Some(d),
                    });
                }
            }
        }
    }
    hits.sort_unstable_by_key(|hit| (hit.distance_squared, hit.id.as_u128()));
    if let Query::Nearest { count, .. } = query {
        hits.truncate(count);
    }
    hits
}

fn random(seed: &mut u64, bound: u64) -> u64 {
    *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
    (*seed >> 32) % bound
}

#[test]
fn randomized_mutations_and_all_query_types_match_exhaustive_scan() {
    for (seed, edge) in [(53, 7), (796, 18), (1121, 64)] {
        let mut seed = seed;
        let mut grid = PointGrid::new(edge, 512, MAX_MEMORY_BUDGET).unwrap();
        let mut truth = BTreeMap::new();
        for _ in 0..4000 {
            let id = Uuid::from_u128(u128::from(random(&mut seed, 512)) + 1);
            let point = [(); 3].map(|_| random(&mut seed, 91) as i64 - 45);
            match (random(&mut seed, 3), truth.contains_key(&id)) {
                (0, false) => {
                    grid.insert(id, point).unwrap();
                    truth.insert(id, point);
                }
                (1, true) => {
                    grid.remove(id).unwrap();
                    truth.remove(&id);
                }
                (_, true) => {
                    grid.update(id, point).unwrap();
                    truth.insert(id, point);
                }
                _ => assert_eq!(grid.update(id, point), Err(SpatialError::Missing)),
            }
            let center = [(); 3].map(|_| random(&mut seed, 61) as i64 - 30);
            let radius = random(&mut seed, 25) as i64;
            for query in [
                Query::Radius { center, radius },
                Query::Nearest {
                    center,
                    radius,
                    count: 5,
                },
                Query::Region {
                    min: center.map(|x| x - radius),
                    max: center.map(|x| x + radius),
                },
            ] {
                assert_eq!(grid.query(query).unwrap(), oracle(&truth, query));
            }
        }
    }
}

#[test]
fn empty_ties_boundaries_extremes_and_invalid_inputs() {
    let mut grid = PointGrid::new(10, 8, MAX_MEMORY_BUDGET).unwrap();
    let zero = Query::Radius {
        center: [-10, 10, 0],
        radius: 0,
    };
    assert!(grid.query(zero).unwrap().is_empty());
    let extreme = [COORDINATE_LIMIT, -COORDINATE_LIMIT, COORDINATE_LIMIT];
    let truth = [
        (2, [-10, 10, 0]),
        (1, [-10, 10, 0]),
        (3, [-11, 0, 0]),
        (4, [-9, 9, 9]),
        (5, extreme),
        (6, extreme.map(|v| -v)),
    ]
    .into_iter()
    .map(|(id, p)| (Uuid::from_u128(id), p))
    .collect::<BTreeMap<_, _>>();
    for (&id, &point) in truth.iter().rev() {
        grid.insert(id, point).unwrap();
    }
    for query in [
        zero,
        Query::Radius {
            center: [0; 3],
            radius: 2 * COORDINATE_LIMIT,
        },
        Query::Nearest {
            center: extreme,
            radius: COORDINATE_LIMIT,
            count: 1,
        },
        Query::Region {
            min: [-10, 9, 0],
            max: [-9, 10, 9],
        },
    ] {
        assert_eq!(grid.query(query).unwrap(), oracle(&truth, query));
    }
    assert_eq!(
        grid.insert(Uuid::from_u128(1), [0; 3]),
        Err(SpatialError::Duplicate)
    );
    assert_eq!(
        grid.insert(Uuid::nil(), [0; 3]),
        Err(SpatialError::Identity)
    );
    assert_eq!(
        grid.update(Uuid::from_u128(1), [i64::MIN, 0, 0]),
        Err(SpatialError::Coordinate)
    );
    assert_eq!(grid.query(zero).unwrap(), oracle(&truth, zero));
    assert_eq!(
        grid.query(Query::Region {
            min: [1; 3],
            max: [0; 3]
        }),
        Err(SpatialError::Dimensions)
    );
    assert_eq!(
        grid.query(Query::Radius {
            center: [0; 3],
            radius: -1
        }),
        Err(SpatialError::Dimensions)
    );
    assert_eq!(
        quantize_centimetres([f64::NAN, 0.0, 0.0]),
        Err(SpatialError::Coordinate)
    );
    assert_eq!(
        quantize_centimetres([f64::INFINITY, 0.0, 0.0]),
        Err(SpatialError::Coordinate)
    );
    assert_eq!(quantize_centimetres([-0.5, 0.5, 2.4]).unwrap(), [-1, 1, 2]);
    assert!(PointGrid::new(0, 8, MAX_MEMORY_BUDGET).is_err());
}

#[test]
fn entity_and_query_memory_caps_fail_without_altering_grid() {
    let id = Uuid::from_u128(1);
    let mut grid = PointGrid::new(1, 2, 1744).unwrap();
    grid.insert(id, [0; 3]).unwrap();
    assert_eq!(
        grid.insert(Uuid::from_u128(2), [0; 3]),
        Err(SpatialError::Limit("memory budget"))
    );
    assert_eq!(
        grid.query(Query::Radius {
            center: [0; 3],
            radius: 1
        }),
        Err(SpatialError::Limit("query results or memory"))
    );
    grid.remove(id).unwrap();
    assert_eq!(grid.accounted_index_bytes(), 1104);
    let mut empty = PointGrid::new(1, 0, MAX_MEMORY_BUDGET).unwrap();
    assert_eq!(
        empty.insert(id, [0; 3]),
        Err(SpatialError::Limit("entities"))
    );
}

#[test]
fn adaptive_strategies_agree_with_oracle_and_report_density() {
    for dense in [false, true] {
        let mut grid = PointGrid::new(10, 2000, MAX_MEMORY_BUDGET).unwrap();
        let mut truth = BTreeMap::new();
        for i in 1..=2000 {
            let point = if dense { [i % 5, 0, 0] } else { [i * 10, 0, 0] };
            let id = Uuid::from_u128(i as u128);
            grid.insert(id, point).unwrap();
            truth.insert(id, point);
        }
        let q = Query::Radius {
            center: [0; 3],
            radius: 4,
        };
        let expected = oracle(&truth, q);
        for strategy in [
            QueryStrategy::Auto,
            QueryStrategy::Grid,
            QueryStrategy::FullScan,
        ] {
            let (hits, trace) = grid.query_with_strategy(q, strategy).unwrap();
            assert_eq!(hits, expected);
            let selected = if strategy == QueryStrategy::Auto {
                if dense {
                    QueryStrategy::FullScan
                } else {
                    QueryStrategy::Grid
                }
            } else {
                strategy
            };
            assert_eq!(trace.selected, selected);
            assert_eq!(
                trace.exact_estimate,
                dense && strategy == QueryStrategy::Auto
            );
        }
        assert_eq!(grid.density().occupied_cells, if dense { 1 } else { 2000 });
        assert!(
            grid.query_with_strategy(
                Query::Radius {
                    center: [0; 3],
                    radius: 10_000
                },
                QueryStrategy::Grid
            )
            .is_err()
        );
    }
}
