use sdk_physics::*;

fn node(z: f64, mass: f64, supported: bool) -> StructureNode {
    StructureNode {
        position: [0.0, 0.0, z],
        mass_kg: mass,
        supported,
    }
}

fn member(a: usize, b: usize) -> StructureMember {
    StructureMember {
        a,
        b,
        area_m2: 0.05,
        material: Some("concrete".into()),
    }
}

fn tower_request() -> StructureRequest {
    StructureRequest {
        nodes: vec![
            node(0.0, 10.0, true),
            node(1.0, 10.0, false),
            node(2.0, 10.0, false),
            node(3.0, 10.0, false),
        ],
        members: vec![member(0, 1), member(1, 2), member(2, 3)],
        loads: vec![StructureLoad {
            node: 3,
            force_n: [0.0, 0.0, -50.0],
        }],
        gravity_mps2: 9.81,
    }
}

#[test]
fn structure_traces_tower_load_to_supports() {
    let report = analyze_structure(&tower_request()).expect("tower analysis");
    assert!(report.stable_under_gravity);
    assert_eq!(report.unresolved_load_n, 0.0);
    assert_eq!(report.component_count, 1);
    assert!(report.unsupported_components.is_empty());
    // a chain is entirely bridges; internal nodes are articulation points
    assert_eq!(report.bridge_members, vec![0, 1, 2]);
    assert_eq!(report.articulation_nodes, vec![1, 2]);
    assert_eq!(report.load_path_redundancy, 1.0);
    // node 3 demand = 10*9.81 + 50 = 148.1 N routed through every member
    // node 2 adds 98.1 N, node 1 adds 98.1 N -> base member carries 344.3 N
    let base = &report.member_flows[0];
    assert!((base.axial_force_n - 344.3).abs() < 0.2, "{base:?}");
    assert!(base.carries_load);
    assert!(base.capacity_n.is_some());
    assert!(base.utilization.is_some());
    assert!(report.nodes[0].supported);
    assert!(report.nodes[3].reachable_to_support);
    assert_eq!(report.fingerprint_sha256.len(), 64);
}

#[test]
fn structure_flags_unsupported_components_as_falling() {
    let mut req = tower_request();
    req.nodes.push(node(10.0, 5.0, false));
    req.nodes.push(node(11.0, 5.0, false));
    req.members.push(StructureMember {
        a: 4,
        b: 5,
        area_m2: 0.05,
        material: None,
    });
    req.loads.push(StructureLoad {
        node: 5,
        force_n: [0.0, 0.0, -20.0],
    });
    let report = analyze_structure(&req).expect("analysis");
    assert!(!report.stable_under_gravity);
    assert_eq!(report.unsupported_node_count, 2);
    assert!((report.unsupported_mass_kg - 10.0).abs() < 1.0e-6);
    assert!(report.unresolved_load_n > 0.0);
    assert_eq!(report.component_count, 2);
}

#[test]
fn structure_counts_parallel_load_paths_as_redundancy() {
    let req = StructureRequest {
        nodes: vec![
            StructureNode {
                position: [0.0, 0.0, 2.0],
                mass_kg: 0.0,
                supported: false,
            },
            StructureNode {
                position: [0.0, 0.0, 1.0],
                mass_kg: 0.0,
                supported: true,
            },
            StructureNode {
                position: [1.0, 0.0, 1.0],
                mass_kg: 0.0,
                supported: true,
            },
        ],
        members: vec![
            StructureMember {
                a: 0,
                b: 1,
                area_m2: 0.05,
                material: None,
            },
            StructureMember {
                a: 0,
                b: 2,
                area_m2: 0.05,
                material: None,
            },
        ],
        loads: vec![StructureLoad {
            node: 0,
            force_n: [0.0, 0.0, -10.0],
        }],
        gravity_mps2: 9.81,
    };
    let report = analyze_structure(&req).expect("analysis");
    assert_eq!(report.load_path_redundancy, 2.0);
    assert!(report.stable_under_gravity);
    assert_eq!(report.unresolved_load_n, 0.0);
}

#[test]
fn fracture_impact_breaks_bonds_and_cascades() {
    let mut fragments = Vec::new();
    for i in 0..4 {
        fragments.push(FractureFragment {
            position: [0.0, 0.0, i as f64],
            mass_kg: 5.0,
            radius_m: 0.5,
            strength: 1000.0,
            supported: i == 0,
        });
    }
    let bonds = vec![
        FractureBond {
            a: 0,
            b: 1,
            strength: 200.0,
        },
        FractureBond {
            a: 1,
            b: 2,
            strength: 200.0,
        },
        FractureBond {
            a: 2,
            b: 3,
            strength: 200.0,
        },
    ];
    let req = FractureRequest {
        fragments,
        bonds,
        impacts: vec![FractureImpact {
            position: [0.0, 0.0, 1.0],
            radius_m: 0.9,
            energy_j: 5000.0,
        }],
        gravity_mps2: 9.81,
        strain_falloff_per_m: 0.0,
        cascade: true,
        max_cascade_steps: 64,
    };
    let report = propagate_fracture(&req).expect("fracture");
    // bonds (0,1) and (1,2) see strain >= 200; bond (2,3) peaks at ~161.7
    assert_eq!(report.bonds_broken, 2, "{:?}", report.broken_bond_indices);
    assert_eq!(report.fragments_dislodged, 3);
    assert!((report.dislodged_mass_kg - 15.0).abs() < 1.0e-6);
    assert!(report.collapse_predicted);
    assert!(report.cascade_steps_used >= 1);
    let scale = 5000.0 / (4.0 * std::f64::consts::PI * 0.81);
    assert!(
        (report.peak_strain_per_impact[0] - scale).abs() < 1.0,
        "{:?}",
        report.peak_strain_per_impact
    );
    assert_eq!(report.debris_size_histogram.iter().sum::<usize>(), 3);
    assert_eq!(report.fingerprint_sha256.len(), 64);
}

#[test]
fn fracture_supported_wall_survives_small_impact() {
    let mut fragments = Vec::new();
    let mut bonds = Vec::new();
    let side = 3usize;
    for y in 0..side {
        for x in 0..side {
            fragments.push(FractureFragment {
                position: [x as f64, 0.0, y as f64],
                mass_kg: 5.0,
                radius_m: 0.5,
                strength: 1000.0,
                supported: y == 0,
            });
        }
    }
    for y in 0..side {
        for x in 0..side {
            let i = y * side + x;
            if x + 1 < side {
                bonds.push(FractureBond {
                    a: i,
                    b: i + 1,
                    strength: 500.0,
                });
            }
            if y + 1 < side {
                bonds.push(FractureBond {
                    a: i,
                    b: i + side,
                    strength: 500.0,
                });
            }
        }
    }
    let req = FractureRequest {
        fragments,
        bonds,
        impacts: vec![FractureImpact {
            position: [1.0, 0.0, 1.0],
            radius_m: 0.5,
            energy_j: 10.0,
        }],
        gravity_mps2: 9.81,
        strain_falloff_per_m: 0.0,
        cascade: true,
        max_cascade_steps: 64,
    };
    let report = propagate_fracture(&req).expect("fracture");
    assert_eq!(report.bonds_broken, 0);
    assert_eq!(report.fragments_dislodged, 0);
    assert!(!report.collapse_predicted);
}

#[test]
fn material_table_validates_and_derives_classes() {
    let table = builtin_material_table();
    assert!(table.len() >= 12);
    let glass = table.iter().find(|m| m.name == "glass").expect("glass");
    let wood = table.iter().find(|m| m.name == "pine_wood").expect("wood");
    let sand = table.iter().find(|m| m.name == "sand").expect("sand");
    let rubber = table.iter().find(|m| m.name == "rubber").expect("rubber");

    let req = MaterialValidateRequest {
        materials: table.clone(),
        include_table: false,
    };
    let report = validate_materials(&req).expect("validation");
    assert_eq!(report.error_count, 0, "{:?}", report.issues);
    let mode = |name: &str| {
        report
            .classes
            .iter()
            .find(|c| c.name == name)
            .expect("class")
            .fracture_mode
            .clone()
    };
    assert_eq!(mode("glass"), "shatter");
    assert_eq!(mode("ice"), "crack");
    assert_eq!(mode("pine_wood"), "splinter");
    assert_eq!(mode("rubber"), "bounce");
    assert_eq!(mode("sand"), "displace");
    assert_eq!(mode("wet_mud"), "extrude");
    assert_eq!(mode("steel"), "deform");
    // glass specific fracture energy K_IC^2/(2E) ~ 4 J/m^3
    let glass_class = report.classes.iter().find(|c| c.name == "glass").unwrap();
    assert!(glass_class.specific_fracture_energy_j_m3 > 1.0);
    assert!(glass_class.specific_fracture_energy_j_m3 < 20.0);
    // wave speeds plausible
    assert!(glass_class.wave_speed_mps > 1000.0 && glass_class.wave_speed_mps < 10000.0);
    let _ = (glass, wood, sand, rubber);
}

#[test]
fn material_validation_reports_errors_and_warnings() {
    let bad = MaterialProfile {
        name: "broken".into(),
        density_kg_m3: 1000.0,
        youngs_modulus_pa: 1.0e9,
        compressive_strength_pa: 1.0e6,
        tensile_strength_pa: 1.0e5,
        shear_strength_pa: 1.0e5,
        fracture_toughness_mpa_sqrtm: 1.0,
        friction_static: 0.4,
        friction_dynamic: 1.5,
        friction_static_wet: 1.8,
        restitution: 1.4,
        mohs_hardness: 3.0,
        brittle: false,
        granular: false,
        porous: false,
    };
    let mut negative = bad.clone();
    negative.name = "negative".into();
    negative.friction_static = -0.5;
    negative.friction_dynamic = 0.3;
    negative.friction_static_wet = 0.2;
    negative.restitution = 0.3;
    let report = validate_materials(&MaterialValidateRequest {
        materials: vec![bad, negative],
        include_table: false,
    })
    .expect("report");
    assert!(report.error_count >= 2);
    let fields: Vec<&str> = report
        .issues
        .iter()
        .filter(|i| i.severity == "error")
        .map(|i| i.field.as_str())
        .collect();
    assert!(fields.contains(&"friction_static"));
    assert!(fields.contains(&"restitution"));
    let warnings: Vec<&str> = report
        .issues
        .iter()
        .filter(|i| i.severity == "warning")
        .map(|i| i.field.as_str())
        .collect();
    assert!(warnings.contains(&"friction_dynamic"));
    assert!(warnings.contains(&"friction_static_wet"));
}

#[test]
fn budget_estimates_small_and_large_workloads() {
    let small = estimate_physics_budget(&PhysicsWorkload {
        rigid_bodies: 100,
        constraints: 50,
        ..Default::default()
    })
    .expect("small");
    assert!(small.fits_budget);
    assert!(small.recommendations.is_empty());
    assert_eq!(small.confidence, "estimated");
    assert!((small.budget_ms - 1000.0 / 30.0).abs() < 1.0e-3);

    let large = estimate_physics_budget(&PhysicsWorkload {
        rigid_bodies: 50_000,
        constraints: 10_000,
        destruction_fragments: 5_000,
        ..Default::default()
    })
    .expect("large");
    assert!(!large.fits_budget);
    assert!(large.headroom_ms < 0.0);
    assert!(!large.recommendations.is_empty());
    assert!(large.memory_estimate_mb > 0.0);

    let low = estimate_physics_budget(&PhysicsWorkload {
        rigid_bodies: 5_000,
        hardware_tier: "low".into(),
        ..Default::default()
    })
    .expect("low");
    assert_eq!(low.tier, "low");
    let medium = estimate_physics_budget(&PhysicsWorkload {
        rigid_bodies: 5_000,
        hardware_tier: "medium".into(),
        ..Default::default()
    })
    .expect("medium");
    assert!(low.estimated_ms.total > medium.estimated_ms.total);
}

#[test]
fn stability_flags_unstable_spring_and_recommends_substeps() {
    let stiff = StabilityConstraint {
        kind: "spring".into(),
        stiffness: 1.0e6,
        damping: 0.0,
        mass_a_kg: 1.0,
        mass_b_kg: 1.0,
        rest_length_m: 0.0,
        compliance: 0.0,
        max_mass_ratio: 10.0,
    };
    let report = check_stability(&StabilityRequest {
        constraints: vec![stiff.clone()],
        timestep_s: 1.0 / 60.0,
        substeps: 1,
        gravity_mps2: 9.81,
    })
    .expect("stability");
    assert!(!report.stable);
    assert!(report.error_count >= 1);
    // omega = sqrt(1e6/0.5) = 1414.2 rad/s -> dt_max = 0.8/omega -> 30 substeps
    assert_eq!(report.recommended_substeps, 30);
    assert!(report.natural_frequency_hz[0] > 200.0);

    let soft = StabilityConstraint {
        stiffness: 100.0,
        ..stiff.clone()
    };
    let ok = check_stability(&StabilityRequest {
        constraints: vec![soft],
        timestep_s: 1.0 / 60.0,
        substeps: 1,
        gravity_mps2: 9.81,
    })
    .expect("stability");
    assert!(ok.stable);
    assert_eq!(ok.error_count, 0);
    assert_eq!(ok.recommended_substeps, 1);
}

#[test]
fn stability_warns_on_mass_ratio_and_bad_kind() {
    let lopsided = StabilityConstraint {
        kind: "joint".into(),
        stiffness: 100.0,
        damping: 0.0,
        mass_a_kg: 1000.0,
        mass_b_kg: 1.0,
        rest_length_m: 1.0,
        compliance: 0.0,
        max_mass_ratio: 10.0,
    };
    let report = check_stability(&StabilityRequest {
        constraints: vec![lopsided.clone()],
        timestep_s: 1.0 / 60.0,
        substeps: 1,
        gravity_mps2: 9.81,
    })
    .expect("stability");
    assert!(report.stable);
    assert!(report.warning_count >= 1);
    assert!(
        report
            .issues
            .iter()
            .any(|i| i.message.contains("mass ratio"))
    );

    let bad_kind = StabilityConstraint {
        kind: "wobble".into(),
        ..lopsided.clone()
    };
    let err = check_stability(&StabilityRequest {
        constraints: vec![bad_kind],
        timestep_s: 1.0 / 60.0,
        substeps: 1,
        gravity_mps2: 9.81,
    });
    assert!(err.is_err());
}

#[test]
fn consistency_detects_mismatches_and_errors() {
    let req = ConsistencyRequest {
        bodies: vec![
            ConsistencyBody {
                name: "crate".into(),
                mass_kg: 20.0,
                dimensions_m: [0.5, 0.5, 0.5],
                density_kg_m3: Some(800.0),
                restitution: 1.5,
                friction_static: 0.5,
                friction_dynamic: 0.4,
                kinematic: false,
            },
            ConsistencyBody {
                name: "door".into(),
                mass_kg: 0.0,
                dimensions_m: [1.0, 0.1, 2.0],
                density_kg_m3: None,
                restitution: 0.3,
                friction_static: 0.5,
                friction_dynamic: 0.6,
                kinematic: true,
            },
        ],
        total_mass_budget_kg: Some(15.0),
        gravity_mps2: 9.81,
    };
    let report = verify_consistency(&req).expect("consistency");
    assert_eq!(report.verdict, "errors");
    assert!(report.error_count >= 1);
    assert_eq!(report.mass_density_mismatches, 1);
    assert_eq!(report.total_mass_kg, 20.0);
    assert_eq!(report.heaviest_body.as_deref(), Some("crate"));
    assert!(
        report
            .issues
            .iter()
            .any(|i| i.message.contains("exceeds budget"))
    );
    assert!(
        report
            .issues
            .iter()
            .any(|i| i.field == "friction_dynamic" && i.severity == "warning")
    );
}

#[test]
fn kernel_enforces_bounds() {
    let mut too_many = tower_request();
    too_many.nodes = (0..513).map(|i| node(i as f64, 1.0, i == 0)).collect();
    assert!(analyze_structure(&too_many).is_err());

    let mut selfloop = tower_request();
    selfloop.members.push(StructureMember {
        a: 1,
        b: 1,
        area_m2: 0.1,
        material: None,
    });
    assert!(analyze_structure(&selfloop).is_err());

    let empty_fracture = FractureRequest {
        fragments: vec![],
        bonds: vec![],
        impacts: vec![],
        gravity_mps2: 9.81,
        strain_falloff_per_m: 0.0,
        cascade: true,
        max_cascade_steps: 8,
    };
    assert!(propagate_fracture(&empty_fracture).is_err());

    let bad_tier = estimate_physics_budget(&PhysicsWorkload {
        hardware_tier: "quantum".into(),
        ..Default::default()
    });
    assert!(bad_tier.is_err());

    let empty_stability = check_stability(&StabilityRequest {
        constraints: vec![],
        timestep_s: 0.5,
        substeps: 1,
        gravity_mps2: 9.81,
    });
    assert!(empty_stability.is_err());

    let empty_consistency = verify_consistency(&ConsistencyRequest {
        bodies: vec![],
        total_mass_budget_kg: None,
        gravity_mps2: 9.81,
    });
    assert!(empty_consistency.is_err());
}

#[test]
fn kernels_are_deterministic() {
    let a = analyze_structure(&tower_request()).expect("run a");
    let b = analyze_structure(&tower_request()).expect("run b");
    assert_eq!(a.fingerprint_sha256, b.fingerprint_sha256);
    assert_eq!(a.member_flows, b.member_flows);

    let workload = PhysicsWorkload {
        rigid_bodies: 500,
        constraints: 200,
        cloth_particles: 1000,
        destruction_fragments: 50,
        ..Default::default()
    };
    let ba = estimate_physics_budget(&workload).expect("budget a");
    let bb = estimate_physics_budget(&workload).expect("budget b");
    assert_eq!(ba.fingerprint_sha256, bb.fingerprint_sha256);
    assert_eq!(ba.estimated_ms, bb.estimated_ms);
}

#[test]
fn requests_deserialize_with_defaults() {
    let raw = r#"{
        "nodes": [
            {"position": [0,0,0], "mass_kg": 10, "supported": true},
            {"position": [0,0,1], "mass_kg": 10, "supported": false}
        ],
        "members": [{"a": 0, "b": 1, "area_m2": 0.05}]
    }"#;
    let req: StructureRequest = serde_json::from_str(raw).expect("parse");
    assert_eq!(req.gravity_mps2, 9.81);
    assert!(req.loads.is_empty());
    let report = analyze_structure(&req).expect("analyze");
    assert!(report.stable_under_gravity);

    let fracture_raw = r#"{
        "fragments": [
            {"position": [0,0,0], "mass_kg": 1, "radius_m": 0.5, "strength": 100, "supported": true}
        ]
    }"#;
    let freq: FractureRequest = serde_json::from_str(fracture_raw).expect("parse fracture");
    assert!(freq.cascade);
    assert_eq!(freq.max_cascade_steps, 64);
}
