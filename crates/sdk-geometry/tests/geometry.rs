use sdk_geometry::*;
use std::collections::BTreeSet;

fn unit_cube() -> MeshInput {
    let vertices = vec![
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [1.0, 1.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [1.0, 0.0, 1.0],
        [1.0, 1.0, 1.0],
        [0.0, 1.0, 1.0],
    ];
    let triangles = vec![
        [0, 3, 2],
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
    ];
    MeshInput {
        vertices,
        triangles,
    }
}

fn grid_plane(cells: usize) -> MeshInput {
    let side = cells + 1;
    let mut vertices = Vec::new();
    for y in 0..side {
        for x in 0..side {
            vertices.push([x as f64, y as f64, 0.0]);
        }
    }
    let mut triangles = Vec::new();
    for y in 0..cells {
        for x in 0..cells {
            let v00 = (y * side + x) as u32;
            let v10 = v00 + 1;
            let v01 = v00 + side as u32;
            let v11 = v01 + 1;
            triangles.push([v00, v10, v11]);
            triangles.push([v00, v11, v01]);
        }
    }
    MeshInput {
        vertices,
        triangles,
    }
}

#[test]
fn cube_is_closed_outward_and_manifold() {
    let report = inspect(&unit_cube()).unwrap();
    assert_eq!(report.vertex_count, 8);
    assert_eq!(report.triangle_count, 12);
    assert_eq!(report.boundary_edges, 0);
    assert_eq!(report.non_manifold_edges, 0);
    assert_eq!(report.inconsistent_winding_edges, 0);
    assert_eq!(report.connected_components, 1);
    assert_eq!(report.euler_characteristic, 2);
    assert_eq!(report.total_genus, Some(0));
    assert!(report.closed && report.manifold && report.watertight);
    assert_eq!(report.outward_orientation, Some(true));
    assert!((report.signed_volume - 1.0).abs() < 1e-12);
    assert!((report.surface_area - 6.0).abs() < 1e-12);
    assert_eq!(report.bounding_box_min, [0.0, 0.0, 0.0]);
    assert_eq!(report.bounding_box_max, [1.0, 1.0, 1.0]);
}

#[test]
fn inspect_detects_open_nonmanifold_degenerate_and_duplicate_faces() {
    let quad = MeshInput {
        vertices: vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
        ],
        triangles: vec![[0, 1, 2], [0, 2, 3]],
    };
    let report = inspect(&quad).unwrap();
    assert_eq!(report.boundary_edges, 4);
    assert!(!report.closed && !report.watertight);
    assert_eq!(report.inconsistent_winding_edges, 0);
    assert_eq!(report.euler_characteristic, 1);
    assert!((report.signed_volume).abs() < 1e-12);

    let flipped = MeshInput {
        triangles: vec![[0, 1, 2], [0, 3, 2]],
        ..quad.clone()
    };
    assert_eq!(inspect(&flipped).unwrap().inconsistent_winding_edges, 1);

    let fan = MeshInput {
        vertices: vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, -1.0, 0.0],
            [0.0, 0.0, 1.0],
        ],
        triangles: vec![[0, 1, 2], [0, 1, 3], [0, 1, 4]],
    };
    let fan_report = inspect(&fan).unwrap();
    assert_eq!(fan_report.non_manifold_edges, 1);
    assert!(!fan_report.manifold);

    let dirty = MeshInput {
        vertices: {
            let mut vertices = unit_cube().vertices;
            vertices.push([10.0, 10.0, 10.0]);
            vertices
        },
        triangles: {
            let mut triangles = unit_cube().triangles;
            triangles.push([0, 0, 1]);
            triangles.push([0, 3, 2]);
            triangles
        },
    };
    let dirty_report = inspect(&dirty).unwrap();
    assert_eq!(dirty_report.degenerate_triangles, 1);
    assert_eq!(dirty_report.duplicate_triangles, 1);
    assert_eq!(dirty_report.isolated_vertices, 1);
    assert!(!dirty_report.closed);
    assert_eq!(dirty_report.non_degenerate_triangles, 13);
    assert_eq!(dirty_report.connected_components, 1);
    // Each duplicated edge is now used by three faces (two in one direction),
    // so it is non-manifold rather than inconsistent.
    assert_eq!(dirty_report.non_manifold_edges, 3);
    assert_eq!(dirty_report.inconsistent_winding_edges, 0);
    assert_eq!(dirty_report.euler_characteristic, 3);
    assert!((dirty_report.signed_volume - 1.0).abs() < 1e-12);
}

#[test]
fn inspect_rejects_invalid_mesh_input() {
    let out_of_range = MeshInput {
        vertices: vec![[0.0, 0.0, 0.0]],
        triangles: vec![[0, 1, 2]],
    };
    assert!(inspect(&out_of_range).is_err());
    let non_finite = MeshInput {
        vertices: vec![[f64::NAN, 0.0, 0.0]],
        triangles: vec![],
    };
    assert!(inspect(&non_finite).is_err());
    let empty = MeshInput {
        vertices: vec![],
        triangles: vec![],
    };
    let report = inspect(&empty).unwrap();
    assert_eq!(report.triangle_count, 0);
    assert!(!report.closed);
}

#[test]
fn weld_merges_duplicate_and_nearby_vertices_then_compacts() {
    let split = MeshInput {
        vertices: vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0005, 0.0002, 0.0],
            [1.0002, 0.0001, 0.0],
            [1.0001, 1.0001, 0.0],
            [50.0, 0.0, 0.0],
        ],
        triangles: vec![[0, 1, 2], [3, 5, 4]],
    };
    let (welded, report) = weld(&split, 0.001).unwrap();
    assert_eq!(report.input_vertices, 7);
    assert_eq!(report.output_vertices, 3);
    assert_eq!(report.merged_vertices, 3);
    assert_eq!(report.removed_unreferenced_vertices, 1);
    assert_eq!(report.output_triangles, 2);
    let inspection = inspect(&welded).unwrap();
    assert_eq!(inspection.connected_components, 1);
    // The two surviving triangles form an opposite-wound closed zero-volume sheet.
    assert_eq!(inspection.boundary_edges, 0);
    assert_eq!(inspection.inconsistent_winding_edges, 0);
    assert!(inspection.closed);
    assert!(inspection.signed_volume.abs() < 1e-12);

    // Merging the duplicated corner flattens this collinear strip to zero area.
    let exact = MeshInput {
        vertices: vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [2.0, 0.0, 0.0],
            [0.0, 0.0, 0.0],
        ],
        triangles: vec![[0, 1, 2], [3, 2, 1]],
    };
    let (collapsed, collapsed_report) = weld(&exact, 0.0).unwrap();
    assert_eq!(collapsed_report.output_vertices, 0);
    assert_eq!(collapsed.triangles.len(), 0);
    assert!(weld(&exact, -1.0).is_err());
}

#[test]
fn vertex_cache_reorder_improves_misses_and_preserves_triangles() {
    let plane = grid_plane(12);
    let mut shuffled = plane.clone();
    let count = shuffled.triangles.len();
    shuffled.triangles = (0..count)
        .map(|i| plane.triangles[(i * 97 + 11) % count])
        .collect();
    let (optimized, report) = vertex_cache_reorder(&shuffled, 16).unwrap();
    assert_eq!(report.triangle_count, count);
    assert!(report.acmr_after < report.acmr_before);
    assert!(report.misses_after <= report.misses_before);
    assert_eq!(optimized.vertices, plane.vertices);
    let before: BTreeSet<[u32; 3]> = shuffled.triangles.iter().copied().collect();
    let after: BTreeSet<[u32; 3]> = optimized.triangles.iter().copied().collect();
    assert_eq!(before, after);
    let inspection = inspect(&optimized).unwrap();
    assert_eq!(inspection.triangle_count, count);
    assert_eq!(inspection.connected_components, 1);

    assert!(vertex_cache_reorder(&plane, 3).is_err());
    let mut dirty = plane.clone();
    dirty.triangles.push([0, 0, 1]);
    assert!(vertex_cache_reorder(&dirty, 16).is_err());
}

#[test]
fn cluster_simplify_hits_target_and_is_deterministic() {
    let plane = grid_plane(24);
    assert_eq!(plane.triangles.len(), 24 * 24 * 2);
    let (simplified, report) = cluster_simplify(&plane, 0.25).unwrap();
    assert!(report.output_triangles > 0);
    assert!(report.output_triangles <= report.target_triangles);
    assert!(report.achieved_ratio <= 0.25 + 1e-12);
    assert!(report.output_vertices < plane.vertices.len());
    let (again, report_again) = cluster_simplify(&plane, 0.25).unwrap();
    assert_eq!(report, report_again);
    assert_eq!(simplified, again);
    let inspection = inspect(&simplified).unwrap();
    assert_eq!(inspection.degenerate_triangles, 0);
    assert_eq!(inspection.triangle_count, report.output_triangles);

    // A plain cube cannot partially cluster; the fallback returns it unchanged.
    let (cube_out, cube_report) = cluster_simplify(&unit_cube(), 0.5).unwrap();
    assert_eq!(cube_out.triangles.len(), 12);
    assert_eq!(cube_report.target_triangles, 6);
    assert!(cluster_simplify(&plane, 0.0).is_err());
    assert!(cluster_simplify(&plane, 1.0).is_err());
}

#[test]
fn optimize_pipeline_combines_weld_simplify_and_cache_reorder() {
    let mut dirty = grid_plane(16);
    dirty.vertices.push([99.0, 99.0, 99.0]);
    let request = MeshOptimizeRequest {
        mesh: dirty,
        weld_epsilon: Some(0.0001),
        simplify_ratio: Some(0.5),
        cache_size: Some(16),
    };
    let report = optimize(&request).unwrap();
    assert!(report.weld.is_some());
    assert!(report.simplification.is_some());
    assert!(report.cache.is_some());
    assert_eq!(report.input_triangle_count, 512);
    assert!(report.output_triangle_count <= 256);
    assert!(report.output_vertex_count < report.input_vertex_count);
    assert_eq!(
        report.output_inspection.triangle_count,
        report.output_triangle_count
    );
    let again = optimize(&request).unwrap();
    assert_eq!(report.mesh, again.mesh);
    assert_eq!(report.output_inspection, again.output_inspection);
}

fn sphere_node() -> SdfNode {
    SdfNode::Sphere {
        center: [0.0, 0.0, 0.0],
        radius: 2.0,
    }
}

#[test]
fn sdf_sphere_surface_net_is_closed_and_volume_accurate() {
    let request = SdfMeshRequest {
        min: [-3.0, -3.0, -3.0],
        max: [3.0, 3.0, 3.0],
        resolution: [24, 24, 24],
        iso: 0.0,
        root: sphere_node(),
    };
    let report = mesh_sdf(&request).unwrap();
    assert!(report.triangle_count > 500);
    assert_eq!(report.node_count, 1);
    assert!(report.inspection.closed, "{:?}", report.inspection);
    assert!(report.inspection.watertight);
    assert_eq!(report.inspection.outward_orientation, Some(true));
    assert_eq!(report.inspection.total_genus, Some(0));
    let expected = 4.0 / 3.0 * std::f64::consts::PI * 8.0;
    let error = (report.inspection.signed_volume - expected).abs() / expected;
    assert!(error < 0.12, "volume error {error}");
    let again = mesh_sdf(&request).unwrap();
    assert_eq!(report.mesh, again.mesh);
    assert_eq!(
        report.inspection.signed_volume,
        again.inspection.signed_volume
    );
}

#[test]
fn sdf_csg_union_and_subtraction_are_closed() {
    let union = SdfNode::Union {
        children: vec![
            SdfNode::Sphere {
                center: [-0.8, 0.0, 0.0],
                radius: 1.6,
            },
            SdfNode::Box {
                center: [1.0, 0.0, 0.0],
                half_extents: [1.0, 1.0, 1.0],
            },
        ],
    };
    let report = mesh_sdf(&SdfMeshRequest {
        min: [-3.0, -2.0, -2.0],
        max: [3.0, 2.0, 2.0],
        resolution: [28, 20, 20],
        iso: 0.0,
        root: union,
    })
    .unwrap();
    assert!(report.inspection.closed, "{:?}", report.inspection);
    let sphere_volume = 4.0 / 3.0 * std::f64::consts::PI * 1.6f64.powi(3);
    assert!(report.inspection.signed_volume > sphere_volume + 4.0);
    assert_eq!(report.node_count, 3);

    let subtract = SdfNode::Subtract {
        base: Box::new(SdfNode::Box {
            center: [0.0, 0.0, 0.0],
            half_extents: [2.0, 2.0, 2.0],
        }),
        cutter: Box::new(SdfNode::Translate {
            offset: [0.0, 0.0, 0.0],
            child: Box::new(SdfNode::Sphere {
                center: [0.0, 0.0, 0.0],
                radius: 1.6,
            }),
        }),
    };
    let cut = mesh_sdf(&SdfMeshRequest {
        min: [-2.4, -2.4, -2.4],
        max: [2.4, 2.4, 2.4],
        resolution: [26, 26, 26],
        iso: 0.0,
        root: subtract,
    })
    .unwrap();
    assert!(cut.inspection.closed, "{:?}", cut.inspection);
    assert_eq!(cut.inspection.outward_orientation, Some(true));
    let expected = 64.0 - sphere_volume;
    let error = (cut.inspection.signed_volume - expected).abs() / expected;
    assert!(error < 0.12, "subtract volume error {error}");
}

#[test]
fn sdf_torus_has_genus_one_and_validation_rejects_bad_inputs() {
    let torus = SdfNode::Torus {
        center: [0.0, 0.0, 0.0],
        major_radius: 2.0,
        minor_radius: 0.7,
    };
    let report = mesh_sdf(&SdfMeshRequest {
        min: [-3.1, -3.1, -1.1],
        max: [3.1, 3.1, 1.1],
        resolution: [32, 32, 14],
        iso: 0.0,
        root: torus,
    })
    .unwrap();
    assert!(report.inspection.closed, "{:?}", report.inspection);
    assert_eq!(report.inspection.total_genus, Some(1));
    assert!(report.inspection.signed_volume > 0.0);

    let bad_resolution = mesh_sdf(&SdfMeshRequest {
        min: [-1.0, -1.0, -1.0],
        max: [1.0, 1.0, 1.0],
        resolution: [2, 8, 8],
        iso: 0.0,
        root: sphere_node(),
    });
    assert!(bad_resolution.is_err());
    let bad_bounds = mesh_sdf(&SdfMeshRequest {
        min: [1.0, -1.0, -1.0],
        max: [1.0, 1.0, 1.0],
        resolution: [8, 8, 8],
        iso: 0.0,
        root: sphere_node(),
    });
    assert!(bad_bounds.is_err());
    let bad_node = mesh_sdf(&SdfMeshRequest {
        min: [-1.0, -1.0, -1.0],
        max: [1.0, 1.0, 1.0],
        resolution: [8, 8, 8],
        iso: 0.0,
        root: SdfNode::Union { children: vec![] },
    });
    assert!(bad_node.is_err());
}

fn base_building() -> BuildingSpec {
    serde_json::from_value(serde_json::json!({
        "width": 12.0,
        "depth": 8.0,
        "storeys": 2,
        "storey_height": 3.0,
        "bays_x": 4,
        "bays_y": 3,
    }))
    .unwrap()
}

#[test]
fn facade_building_is_closed_with_expected_windows_and_floors() {
    let report = generate_building(&base_building()).unwrap();
    assert_eq!(report.window_openings, 2 * (2 * 4 + 2 * 3));
    assert_eq!(report.bays_x, 4);
    assert_eq!(report.bays_y, 3);
    assert_eq!(
        report.inspection.connected_components,
        report.component_shells
    );
    assert!(report.inspection.closed, "{:?}", report.inspection);
    assert!(report.inspection.watertight);
    assert_eq!(report.inspection.outward_orientation, Some(true));
    assert!(report.inspection.signed_volume > 0.0);
    assert_eq!(report.inspection.boundary_edges, 0);
    assert_eq!(report.inspection.degenerate_triangles, 0);
    assert_eq!(report.triangle_count, report.component_shells * 12);
    assert!((report.footprint_area_m2 - 96.0).abs() < 1e-9);
    assert!((report.gross_floor_area_m2 - 192.0).abs() < 1e-9);
    assert!((report.total_height_m - (0.45 + 6.0 + 0.15 + 0.9)).abs() < 1e-9);
    let again = generate_building(&base_building()).unwrap();
    assert_eq!(report.mesh, again.mesh);
    assert_eq!(report.component_shells, again.component_shells);

    let mut spec = base_building();
    spec.detail = DetailLevel::Massing;
    spec.glazing = false;
    let massing = generate_building(&spec).unwrap();
    assert!(massing.component_shells < report.component_shells);
    assert_eq!(massing.window_openings, 0);
    assert!(massing.inspection.closed);
}

#[test]
fn roof_variants_are_watertight_and_auto_bays_apply() {
    for roof in [
        RoofSpec::Flat {
            parapet_height: 1.0,
        },
        RoofSpec::Gable { rise: 3.0 },
        RoofSpec::Hip { rise: 2.5 },
    ] {
        for (width, depth) in [(12.0, 8.0), (8.0, 12.0), (9.0, 9.0)] {
            let mut spec = base_building();
            spec.width = width;
            spec.depth = depth;
            spec.bays_x = 0;
            spec.bays_y = 0;
            spec.glazing = false;
            spec.roof = roof.clone();
            let report = generate_building(&spec).unwrap();
            assert!(
                report.inspection.closed,
                "roof {roof:?} w={width} d={depth}: {:?}",
                report.inspection
            );
            assert!(report.inspection.watertight);
            assert_eq!(report.inspection.outward_orientation, Some(true));
            assert!(report.inspection.signed_volume > 0.0);
            assert!(report.bays_x >= 1 && report.bays_y >= 1);
            let expected_wall = 0.45 + 2.0 * 3.0;
            let roof_height = match roof {
                RoofSpec::Flat { parapet_height } => 0.15 + parapet_height,
                RoofSpec::Gable { rise } | RoofSpec::Hip { rise } => rise,
            };
            assert!((report.total_height_m - (expected_wall + roof_height)).abs() < 1e-9);
        }
    }
    let mut invalid = base_building();
    invalid.storeys = 0;
    assert!(generate_building(&invalid).is_err());
    let mut invalid = base_building();
    invalid.window_height_ratio = 0.8;
    assert!(generate_building(&invalid).is_err());
}

#[test]
fn uv_packing_handles_rotation_and_stays_in_atlas() {
    let square = UvPackRequest {
        islands: vec![
            UvIsland {
                width: 1.0,
                height: 1.0,
            },
            UvIsland {
                width: 1.0,
                height: 1.0,
            },
            UvIsland {
                width: 1.0,
                height: 1.0,
            },
            UvIsland {
                width: 1.0,
                height: 1.0,
            },
        ],
        padding: 0.0,
        allow_rotation: false,
        power_of_two: true,
        min_atlas_size: 1.0,
    };
    let report = pack_uv(&square).unwrap();
    assert_eq!((report.atlas_width, report.atlas_height), (2.0, 2.0));
    assert!((report.occupied_area_ratio - 1.0).abs() < 1e-12);
    assert_eq!(report.placements.len(), 4);
    for (index, placement) in report.placements.iter().enumerate() {
        assert_eq!(placement.index, index);
        assert!(placement.x + placement.width <= report.atlas_width + 1e-9);
        assert!(placement.y + placement.height <= report.atlas_height + 1e-9);
    }

    let rotated = UvPackRequest {
        islands: vec![
            UvIsland {
                width: 1.0,
                height: 2.0,
            },
            UvIsland {
                width: 2.0,
                height: 1.0,
            },
        ],
        padding: 0.0,
        allow_rotation: true,
        power_of_two: true,
        min_atlas_size: 1.0,
    };
    let rotated_report = pack_uv(&rotated).unwrap();
    assert_eq!(
        (rotated_report.atlas_width, rotated_report.atlas_height),
        (2.0, 2.0)
    );
    assert!((rotated_report.occupied_area_ratio - 1.0).abs() < 1e-12);
    let no_rotation = UvPackRequest {
        allow_rotation: false,
        ..rotated
    };
    let fixed_report = pack_uv(&no_rotation).unwrap();
    assert!(fixed_report.occupied_area_ratio < rotated_report.occupied_area_ratio);

    let mixed = UvPackRequest {
        islands: (0..24)
            .map(|i| UvIsland {
                width: 0.5 + (i % 5) as f64 * 0.35,
                height: 0.8 + (i % 7) as f64 * 0.27,
            })
            .collect(),
        padding: 0.02,
        allow_rotation: true,
        power_of_two: true,
        min_atlas_size: 2.0,
    };
    let mixed_report = pack_uv(&mixed).unwrap();
    for (slot, placement) in mixed_report.placements.iter().enumerate() {
        let size_matches = (placement.width - mixed.islands[placement.index].width).abs() < 1e-9
            && (placement.height - mixed.islands[placement.index].height).abs() < 1e-9
            || (placement.width - mixed.islands[placement.index].height).abs() < 1e-9
                && (placement.height - mixed.islands[placement.index].width).abs() < 1e-9;
        assert!(size_matches, "island {slot}");
        assert!(placement.x >= mixed.padding - 1e-9);
        assert!(placement.y >= mixed.padding - 1e-9);
        assert!(placement.x + placement.width + mixed.padding <= mixed_report.atlas_width + 1e-9);
        assert!(placement.y + placement.height + mixed.padding <= mixed_report.atlas_height + 1e-9);
        for other in mixed_report.placements.iter().skip(slot + 1) {
            let separated = placement.x + placement.width <= other.x + 1e-9
                || other.x + other.width <= placement.x + 1e-9
                || placement.y + placement.height <= other.y + 1e-9
                || other.y + other.height <= placement.y + 1e-9;
            assert!(separated, "overlap {placement:?} vs {other:?}");
        }
    }
    assert!(mixed_report.occupied_area_ratio > 0.0 && mixed_report.occupied_area_ratio <= 1.0);
    assert!(
        pack_uv(&UvPackRequest {
            islands: vec![],
            padding: 0.0,
            allow_rotation: false,
            power_of_two: true,
            min_atlas_size: 1.0,
        })
        .is_err()
    );
}

#[test]
fn hydrology_fills_depressions_and_routes_d8_accumulation() {
    let width = 5usize;
    let height = 5usize;
    let mut heights = Vec::new();
    for _y in 0..height {
        for x in 0..width {
            heights.push(x as f64);
        }
    }
    let report = analyze_hydrology(&HydrologyParams {
        width,
        height,
        heights: heights.clone(),
        include_accumulation: true,
        top_k: 4,
        river_threshold: 4,
    })
    .unwrap();
    assert_eq!(report.depression_filled_cells, 0);
    assert_eq!(report.max_fill_depth, 0.0);
    assert_eq!(report.filled_heights, heights);
    assert_eq!(report.boundary_outlets, 16);
    assert_eq!(report.drainage_cells, 16);
    // All boundary cells are open outlets, so the run from x=4 is cut at the
    // right edge and the row interior drains four cells into the left edge.
    assert_eq!(report.max_accumulation, 4);
    assert_eq!(report.top_accumulation[0].accumulation, 4);
    assert_eq!(report.top_accumulation[0].x, 0);
    let accumulation = report.accumulation.as_ref().unwrap();
    let outlet_sum: usize = (0..width * height)
        .filter(|index| {
            let x = index % width;
            let y = index / width;
            x == 0 || y == 0 || x == width - 1 || y == height - 1
        })
        .map(|index| accumulation[index])
        .sum();
    assert_eq!(outlet_sum, width * height);
    assert_eq!(report.river_cells, 3);

    let mut bowl = vec![5.0f64; 25];
    bowl[2 * width + 2] = 0.0;
    let bowl_report = analyze_hydrology(&HydrologyParams {
        width,
        height,
        heights: bowl,
        include_accumulation: false,
        top_k: 2,
        river_threshold: 4,
    })
    .unwrap();
    assert_eq!(bowl_report.depression_filled_cells, 1);
    assert!((bowl_report.max_fill_depth - 5.0).abs() < 1e-12);
    assert!((bowl_report.mean_fill_depth - 5.0).abs() < 1e-12);
    assert_eq!(bowl_report.filled_heights[12], 5.0);
    assert!(bowl_report.accumulation.is_none());
    assert!(
        analyze_hydrology(&HydrologyParams {
            width: 2,
            height: 2,
            heights: vec![0.0; 3],
            include_accumulation: false,
            top_k: 2,
            river_threshold: 4,
        })
        .is_err()
    );
}

fn hill_field(size: usize) -> Vec<f64> {
    let center = (size as f64 - 1.0) / 2.0;
    let mut heights = Vec::with_capacity(size * size);
    for y in 0..size {
        for x in 0..size {
            let dx = x as f64 - center;
            let dy = y as f64 - center;
            let distance = (dx * dx + dy * dy).sqrt();
            let normalized = (1.0 - distance / (size as f64 * 0.5)).max(0.0);
            heights.push(0.25 + 6.0 * normalized * normalized);
        }
    }
    heights
}

#[test]
fn hydraulic_erosion_is_deterministic_and_changes_relief() {
    let size = 17usize;
    let heights = hill_field(size);
    let request = TerrainErosionRequest::Hydraulic(HydraulicErosionParams {
        width: size,
        height: size,
        heights: heights.clone(),
        seed: 42,
        droplets: 600,
        erosion_radius: 3,
        inertia: 0.05,
        sediment_capacity_factor: 4.0,
        min_sediment_capacity: 0.01,
        erode_speed: 0.3,
        deposit_speed: 0.3,
        evaporate_speed: 0.02,
        gravity: 4.0,
        max_lifetime: 30,
        initial_water_volume: 1.0,
        initial_speed: 1.0,
    });
    let report = simulate_erosion(&request).unwrap();
    assert_eq!(report.kind, "hydraulic");
    assert_eq!(report.iterations, 600);
    assert_ne!(report.heights, heights);
    assert!(report.total_eroded > 0.0);
    assert!(report.max_abs_change > 0.0);
    assert!(report.mean_abs_change > 0.0);
    assert!(report.final_min >= report.initial_min - 1e-12);
    assert!(report.final_max <= report.initial_max + 1e-12);
    assert!(report.heights.iter().all(|value| value.is_finite()));
    assert_eq!(report.fingerprint_sha256.len(), 64);
    let again = simulate_erosion(&request).unwrap();
    assert_eq!(report.fingerprint_sha256, again.fingerprint_sha256);
    assert_eq!(report.heights, again.heights);
    let mut different = request;
    if let TerrainErosionRequest::Hydraulic(params) = &mut different {
        params.seed = 43;
    }
    let other = simulate_erosion(&different).unwrap();
    assert_ne!(report.fingerprint_sha256, other.fingerprint_sha256);

    let too_many = TerrainErosionRequest::Hydraulic(HydraulicErosionParams {
        width: 17,
        height: 17,
        heights: heights.clone(),
        seed: 1,
        droplets: 100_000,
        erosion_radius: 3,
        inertia: 0.05,
        sediment_capacity_factor: 4.0,
        min_sediment_capacity: 0.01,
        erode_speed: 0.3,
        deposit_speed: 0.3,
        evaporate_speed: 0.01,
        gravity: 4.0,
        max_lifetime: 128,
        initial_water_volume: 1.0,
        initial_speed: 1.0,
    });
    assert!(simulate_erosion(&too_many).is_err());
    assert!(
        simulate_erosion(&TerrainErosionRequest::Thermal(ThermalErosionParams {
            width: 3,
            height: 3,
            heights: vec![0.0; 8],
            cell_size: 1.0,
            talus_angle_deg: 35.0,
            iterations: 20,
            rate: 0.5,
        }))
        .is_err()
    );
}

#[test]
fn thermal_erosion_relaxes_spike_and_conserves_mass() {
    let width = 9usize;
    let height = 9usize;
    let mut heights = vec![0.0f64; width * height];
    heights[4 * width + 4] = 10.0;
    let request = TerrainErosionRequest::Thermal(ThermalErosionParams {
        width,
        height,
        heights: heights.clone(),
        cell_size: 1.0,
        talus_angle_deg: 30.0,
        iterations: 40,
        rate: 0.5,
    });
    let report = simulate_erosion(&request).unwrap();
    assert_eq!(report.kind, "thermal");
    assert!(report.heights[4 * width + 4] < 10.0);
    assert!(report.heights[4 * width + 5] > 0.0);
    assert!(report.heights.iter().all(|value| *value >= 0.0));
    let initial_sum: f64 = heights.iter().sum();
    let final_sum: f64 = report.heights.iter().sum();
    assert!((initial_sum - final_sum).abs() < 1e-9);
    let again = simulate_erosion(&request).unwrap();
    assert_eq!(report.fingerprint_sha256, again.fingerprint_sha256);
    assert_eq!(
        encode_height16(&report.heights)
            .unwrap()
            .iter()
            .copied()
            .max(),
        Some(65535)
    );
    assert!(encode_height16(&[]).is_err());
    assert_eq!(encode_height16(&[1.0, 1.0, 1.0]).unwrap(), vec![0, 0, 0]);
}
