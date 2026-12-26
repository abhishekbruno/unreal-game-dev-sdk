use serde_json::Value;
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::process::{Command, Stdio};

fn sdk_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .parent()
        .unwrap()
        .to_path_buf()
}

#[test]
fn cli_validates_skills_and_lists_capabilities() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();

    let out = Command::new(bin)
        .args(["--sdk-root", root.to_str().unwrap(), "skills", "validate"])
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    let val: Value = serde_json::from_slice(&out.stdout).unwrap();
    assert_eq!(val["valid"], true);
    assert!(val["skill_count"].as_u64().unwrap() >= 124);

    let cap_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "capabilities",
            "inspect",
            "quality-certification-gate",
        ])
        .output()
        .unwrap();
    assert!(cap_out.status.success());
    let cap: Value = serde_json::from_slice(&cap_out.stdout).unwrap();
    assert_eq!(cap["studio"], "production-studio");
    assert_eq!(cap["primary_skill"], "ue-sdk-quality-certification");
}

#[test]
fn cli_workspace_install_edit_refusal_and_uninstall() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();
    let tmp = tempfile::tempdir().unwrap();
    let ws = tmp.path();

    // Unrelated skill must be preserved
    let other_dir = ws.join(".agents").join("skills").join("unrelated-custom");
    std::fs::create_dir_all(&other_dir).unwrap();
    std::fs::write(other_dir.join("SKILL.md"), "keep-me").unwrap();

    let install_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "install",
            "--workspace",
            ws.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(
        install_out.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&install_out.stderr)
    );
    assert!(
        ws.join(".agents/skills/ue-sdk-quality-certification/SKILL.md")
            .is_file()
    );
    assert!(
        ws.join(".agents/skills/ue-physics-collision/references")
            .is_dir()
    );

    // Local edit must block uninstall
    let edited = ws.join(".agents/skills/ue-sdk-quality-certification/SKILL.md");
    let orig = std::fs::read_to_string(&edited).unwrap();
    std::fs::write(&edited, "edited locally").unwrap();
    let blocked = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "uninstall",
            "--workspace",
            ws.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(!blocked.status.success());

    // Restore original bytes and uninstall cleanly while preserving unrelated skill
    std::fs::write(&edited, orig).unwrap();
    let clean_uninst = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "uninstall",
            "--workspace",
            ws.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(clean_uninst.status.success());
    assert_eq!(
        std::fs::read_to_string(other_dir.join("SKILL.md")).unwrap(),
        "keep-me"
    );
    assert!(!edited.exists());
}

#[test]
fn mcp_stdio_server_handles_initialize_and_tool_calls() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();

    let mut child = Command::new(bin)
        .args(["--sdk-root", root.to_str().unwrap(), "mcp-serve"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();

    let mut stdin = child.stdin.take().unwrap();
    let stdout = child.stdout.take().unwrap();
    let mut reader = BufReader::new(stdout);

    let init_req = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": { "name": "integration-test", "version": "1.0.0" }
        }
    });
    writeln!(stdin, "{init_req}").unwrap();
    stdin.flush().unwrap();

    let mut line = String::new();
    reader.read_line(&mut line).unwrap();
    let init_resp: Value = serde_json::from_str(&line).unwrap();
    assert_eq!(init_resp["id"], 1);
    assert!(init_resp.get("result").is_some(), "resp: {init_resp}");

    let initialized = serde_json::json!({
        "jsonrpc": "2.0",
        "method": "notifications/initialized"
    });
    writeln!(stdin, "{initialized}").unwrap();

    let list_req = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    });
    writeln!(stdin, "{list_req}").unwrap();
    stdin.flush().unwrap();

    line.clear();
    reader.read_line(&mut line).unwrap();
    let list_resp: Value = serde_json::from_str(&line).unwrap();
    let tools = list_resp["result"]["tools"].as_array().unwrap();
    assert!(tools.iter().any(|t| t["name"] == "list_studios"));
    assert!(tools.iter().any(|t| t["name"] == "unreal_read_tool"));
    assert!(tools.iter().any(|t| t["name"] == "gpu_inspect"));
    assert!(tools.iter().any(|t| t["name"] == "rendering_compatibility"));
    assert!(tools.iter().any(|t| t["name"] == "rendering_apply_guarded"));
    assert!(tools.iter().any(|t| t["name"] == "validate_material_spec"));
    assert!(
        tools
            .iter()
            .any(|t| t["name"] == "validate_atmosphere_spec")
    );
    assert!(tools.iter().any(|t| t["name"] == "visual_certify"));
    assert!(
        tools
            .iter()
            .any(|t| t["name"] == "character_validate_motion")
    );
    assert!(tools.iter().any(|t| t["name"] == "character_inspect_dna"));
    assert!(tools.iter().any(|t| t["name"] == "character_profiles"));
    assert!(tools.iter().any(|t| t["name"] == "character_route_skills"));
    assert!(
        tools
            .iter()
            .any(|t| t["name"] == "character_check_dependencies")
    );
    assert!(tools.iter().any(|t| t["name"] == "native_discover_engine"));
    assert!(tools.iter().any(|t| t["name"] == "native_metahuman_stack"));
    assert!(tools.iter().any(|t| t["name"] == "shader_validate_hlsl"));
    assert!(tools.iter().any(|t| t["name"] == "native_diagnose_log"));
    assert!(tools.iter().any(|t| t["name"] == "native_route_skills"));
    for name in [
        "geometry_mesh_inspect",
        "geometry_mesh_optimize",
        "geometry_sdf_mesh",
        "terrain_erosion_simulate",
        "terrain_hydrology_analyze",
        "geometry_architecture_generate",
        "geometry_uv_pack",
        "physics_structure_analyze",
        "physics_fracture_propagate",
        "physics_material_validate",
        "physics_budget_estimate",
        "physics_stability_check",
        "physics_consistency_verify",
    ] {
        assert!(tools.iter().any(|t| t["name"] == name), "missing {name}");
    }

    let call_req = serde_json::json!({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "list_studios",
            "arguments": {}
        }
    });
    writeln!(stdin, "{call_req}").unwrap();
    stdin.flush().unwrap();

    line.clear();
    reader.read_line(&mut line).unwrap();
    let call_resp: Value = serde_json::from_str(&line).unwrap();
    assert_eq!(call_resp["id"], 3);
    assert!(call_resp["result"]["content"].is_array());

    let base = include_str!(
        "../../../studios/world-studio/skills/ue-world-simulation-state/templates/snapshot-v1.json"
    );
    let target = base.replace("\"revision\": 7", "\"revision\": 8");
    let mut call = |id, name, arguments| {
        let request = serde_json::json!({
            "jsonrpc": "2.0", "id": id, "method": "tools/call",
            "params": {"name": name, "arguments": arguments}
        });
        writeln!(stdin, "{request}").unwrap();
        stdin.flush().unwrap();
        line.clear();
        reader.read_line(&mut line).unwrap();
        let response: Value = serde_json::from_str(&line).unwrap();
        assert_eq!(response["id"], id);
        response
    };
    let normalized = call(
        4,
        "world_state_validate",
        serde_json::json!({"snapshot":target}),
    );
    let delta = call(
        5,
        "world_state_delta",
        serde_json::json!({"base":base,"target":target}),
    );
    let data = |response: &Value| {
        let structured = &response["result"]["structuredContent"]["data"];
        if structured.is_null() {
            let content = response["result"]["content"][0]["text"].as_str().unwrap();
            serde_json::from_str::<Value>(content).unwrap()["data"].clone()
        } else {
            structured.clone()
        }
    };
    assert!(data(&delta).is_string(), "{delta}");
    let restored = call(
        6,
        "world_state_restore",
        serde_json::json!({"base":base,"delta":data(&delta)}),
    );
    assert_eq!(data(&restored), data(&normalized));
    let invalid = call(
        7,
        "world_state_validate",
        serde_json::json!({"snapshot":"../Private.uproject"}),
    );
    assert!(invalid.get("error").is_some() || invalid["result"]["isError"] == true);
    let filesystem = call(
        9,
        "world_state_validate",
        serde_json::json!({"snapshot":base, "path":"../Private.uproject"}),
    );
    assert!(filesystem.get("error").is_some() || filesystem["result"]["isError"] == true);
    let route = call(
        8,
        "native_route_skills",
        serde_json::json!({
            "prompt":"Store environmental state and compressed simulation snapshots during world streaming"
        }),
    );
    assert_eq!(
        data(&route)["selected_skills"],
        serde_json::json!([
            "ue-serialization-savegames",
            "ue-world-level-streaming",
            "ue-world-simulation-state"
        ])
    );

    let (world, revision, digest) = sdk_core::world_state::checkpoint_identity(base).unwrap();
    let point_id = "9aa01199-f368-4e94-9f10-0ef0e073e1d2";
    let batch = serde_json::json!({
        "version":1, "world":world, "frame":"fixture", "generation":1,
        "cell_edge_cm":10, "entity_limit":2, "memory_budget_bytes":8192,
        "mutations":[{"kind":"insert","id":point_id,"point":[-1,0,0]}],
        "queries":[{"kind":"radius","center":[0,0,0],"radius":1},
                   {"kind":"region","min":[-1,0,0],"max":[-1,0,0]}]
    });
    let spatial = call(
        10,
        "spatial_query_batch",
        serde_json::json!({"batch":batch.to_string()}),
    );
    assert_eq!(data(&spatial)["results"][0][0]["distance_squared"], "1");
    assert_eq!(data(&spatial)["results"][1][0]["id"], point_id);
    let prohibited = call(
        11,
        "spatial_query_batch",
        serde_json::json!({
            "batch":batch.to_string(), "path":"../Private.uproject"
        }),
    );
    assert!(prohibited.get("error").is_some() || prohibited["result"]["isError"] == true);
    let clock = call(
        12,
        "simulation_clock_advance",
        serde_json::json!({
            "initial_tick":0, "rate_hz":60, "max_steps":4, "frames":"[100000000,0]"
        }),
    );
    assert_eq!(data(&clock)[0]["pending_ticks"], 2);
    assert_eq!(data(&clock)[1]["through_tick"], 6);
    let replay = serde_json::json!({
        "version":1,"world":world,"seed":7,"initial_tick":0,"through_tick":8,
        "rate_hz":60,"max_steps":4,"base_revision":revision,"base_sha256":digest,
        "events":[{"tick":2,"phase":1,"producer":point_id,"sequence":0,"kind":"rain","payload":"{}"},
                  {"tick":1,"phase":1,"producer":point_id,"sequence":0,"kind":"rain","payload":"{}"}]
    });
    let prepared = call(
        13,
        "simulation_replay_prepare",
        serde_json::json!({"base":base,"replay":replay.to_string()}),
    );
    let replay_data = data(&prepared);
    let wire = replay_data["transcript"].as_str().unwrap();
    let transcript: Value = serde_json::from_str(wire).unwrap();
    assert_eq!(transcript["events"][0]["tick"], 1);
    assert_eq!(
        replay_data["transcript_sha256"],
        sdk_security::sha256_hex(wire.as_bytes())
    );
    let route = call(
        14,
        "native_route_skills",
        serde_json::json!({"prompt":"Test a spatial grid and deterministic replay with a NavMesh fixture"}),
    );
    assert_eq!(
        data(&route)["selected_skills"],
        serde_json::json!([
            "ue-ai-navigation",
            "ue-mass-entity",
            "ue-world-simulation-state"
        ])
    );

    let random = call(
        15,
        "simulation_random_sample",
        serde_json::json!({
            "world":world,"system":point_id,"entity":point_id,"seed":"7","tick":1,"sample":"0"
        }),
    );
    assert_eq!(data(&random)["algorithm"], "philox4x32-10/address-v1");
    assert_eq!(data(&random)["words"].as_array().unwrap().len(), 4);
    let frames: Vec<_> = (1..=8)
        .map(|tick| {
            serde_json::json!({
                "tick":tick,"event_count":usize::from(tick <= 2),"expected_state_sha256":digest
            })
        })
        .collect();
    let result = call(
        16,
        "simulation_replay_verify",
        serde_json::json!({
            "base":base,"replay":serde_json::json!({"version":1,"input":replay,
                "transcript_sha256":replay_data["transcript_sha256"],"frames":frames}).to_string()
        }),
    );
    assert_eq!(data(&result)["replay_status"], "matched");
    let doc = |value: Value| serde_json::json!({"document":value.to_string()});
    let schedule = call(
        17,
        "simulation_schedule_fixture",
        doc(serde_json::json!({
            "profile":"eco","work_budget":1,"failures":[],"tasks":[{
                "id":"terrain","domain":"world","dependencies":[],"reads":[],"writes":["terrain"],
                "priority":0,"environment":"offline","max_work":1
            }]
        })),
    );
    assert_eq!(data(&schedule)["outcomes"][0]["status"], "completed");
    let events = call(
        18,
        "simulation_route_events",
        doc(serde_json::json!({
            "world":world,"since_tick":0,"through_tick":1,"max_count":1,"max_bytes":8192,
            "subscriptions":[{"subscriber":"terrain","kind":"rainfall_changed"}],
            "events":[{"version":1,"world":world,"tick":1,"phase":0,"source":"weather","sequence":0,
                "payload":{"kind":"rainfall_changed","micrometres_per_hour":100}}]
        })),
    );
    assert_eq!(data(&events)[0]["subscribers"][0], "terrain");
    let budget = call(
        19,
        "simulation_workload_budget",
        doc(serde_json::json!({"profile":"high"})),
    );
    assert_eq!(data(&budget)["limits"]["active_entities"], 25_000);
    let navigation = call(
        20,
        "simulation_navigation_validate",
        doc(serde_json::json!({
            "request":{"version":1,"request_id":"path","generation":1,"start_cm":[0,0,0],
                "destination_cm":[10,0,0],"tolerance_cm":1,"max_points":2,"allow_partial":false},
            "capture":{"request_id":"path","generation":1,"status":"complete","path_cm":[[0,0,0],[10,0,0]]}
        })),
    );
    assert_eq!(data(&navigation)["point_count"], 2);
    let forced = call(
        21,
        "spatial_query_batch",
        serde_json::json!({
            "batch":batch.to_string(), "strategy":"FULL_SCAN"
        }),
    );
    assert_eq!(data(&forced)["telemetry"][0]["selected"], "FULL_SCAN");

    let parallel = call(
        22,
        "simulation_execute_parallel",
        doc(serde_json::json!({
            "work_budget":8,"workers":2,"cancelled":false,"tasks":[{
                "id":"partition","domain":"simulation","dependencies":[],"reads":["world"],
                "writes":[],"priority":0,"environment":"offline","max_work":8
            }]
        })),
    );
    assert_eq!(data(&parallel)["outcomes"][0]["status"], "completed");
    let noise = call(
        23,
        "compute_noise_fixture",
        doc(serde_json::json!({
            "width":2,"height":2,"seed":42,"output_budget_bytes":16
        })),
    );
    assert_eq!(data(&noise)["values"].as_array().unwrap().len(), 4);
    let ctx = serde_json::json!({"project_sha256":"a".repeat(64),"world_id":world,
        "instance_id":"fixture","generation":1,"mode":"pie"});
    let staged = call(
        24,
        "runtime_exchange_stage",
        doc(serde_json::json!({
            "version":1,"captured":ctx,"current":ctx,"tick":1,"base_checkpoint":base,
            "expected_base_sha256":digest,"state_delta":data(&delta),"cancelled":false,"world_closing":false
        })),
    );
    assert_eq!(data(&staged)["revision"], 8);
    let pressure = call(
        25,
        "hardware_pressure_plan",
        doc(serde_json::json!({
            "worker_limit":4,"samples":[{"timestamp_ms":0,"available_ram_mib":900,"cpu_percent":70,
                "vram_used_mib":1024,"vram_budget_mib":4096,"gpu_percent":50}]
        })),
    );
    assert_eq!(data(&pressure)[0]["pressure"], "low_memory");
    let maintenance = call(
        26,
        "maintenance_inventory_review",
        doc(serde_json::json!([{
            "id":"/Game/A","content_sha256":"c".repeat(64),"references":["/Game/Missing"],"redirect_to":null
        }])),
    );
    assert_eq!(
        data(&maintenance)["missing_references"][0][1],
        "/Game/Missing"
    );
    let quality = call(
        27,
        "asset_geometry_quality",
        doc(serde_json::json!({
            "vertices_mm":[[0,0,0],[1,0,0],[0,1,0]],"triangles":[[0,1,2]],
            "expected_dimensions_mm":[1,1,0],"tolerance_mm":0,"camera_distance_cm":10,
            "hero":true,"has_uvs":false,"has_collision":false,"has_lods":false,"materials":[]
        })),
    );
    assert_eq!(data(&quality)["target_detail"], "L4");
    let capture = |fps| {
        (0..20).map(|i| serde_json::json!({
        "timestamp_s":i,"native_fps":fps,"displayed_fps":fps,"generated_fps":0,
        "gpu_frame_ms":10,"game_thread_ms":10,"render_thread_ms":5,"vram_used_mb":2000,
        "vram_budget_mb":4096,"draw_calls":20,"resolution":"1920x1080","upscaler":"native"
    })).collect::<Vec<_>>()
    };
    let comparison = call(
        28,
        "performance_capture_compare",
        doc(serde_json::json!({
            "baseline_fixture":"test","candidate_fixture":"test","baseline":capture(40),
            "candidate":capture(60),"quality_review_accepted":false
        })),
    );
    assert_eq!(data(&comparison)["recommendation"], "await_quality_review");

    let tetra = call(
        29,
        "geometry_mesh_inspect",
        doc(serde_json::json!({
            "vertices":[[0,0,0],[1,0,0],[0,1,0],[0,0,1]],
            "triangles":[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]
        })),
    );
    let tetra_data = data(&tetra);
    assert_eq!(tetra_data["closed"], true);
    assert_eq!(tetra_data["watertight"], true);
    assert_eq!(tetra_data["manifold"], true);
    assert_eq!(tetra_data["euler_characteristic"], 2);
    assert_eq!(tetra_data["outward_orientation"], true);
    assert!((tetra_data["signed_volume"].as_f64().unwrap() - 1.0 / 6.0).abs() < 1e-12);

    let side = 9usize;
    let mut plane_vertices = Vec::new();
    for y in 0..side {
        for x in 0..side {
            plane_vertices.push(serde_json::json!([x as f64, y as f64, 0.0]));
        }
    }
    let mut plane_triangles = Vec::new();
    for y in 0..side - 1 {
        for x in 0..side - 1 {
            let v = (y * side + x) as u32;
            let s = side as u32;
            plane_triangles.push(serde_json::json!([v, v + 1, v + s + 1]));
            plane_triangles.push(serde_json::json!([v, v + s + 1, v + s]));
        }
    }
    let optimized = call(
        30,
        "geometry_mesh_optimize",
        doc(serde_json::json!({
            "mesh":{"vertices":plane_vertices,"triangles":plane_triangles},
            "weld_epsilon":0.0001,"simplify_ratio":0.5,"cache_size":16
        })),
    );
    let optimized_data = data(&optimized);
    assert_eq!(optimized_data["input_triangle_count"], 128);
    assert!(optimized_data["output_triangle_count"].as_u64().unwrap() <= 64);
    assert!(
        optimized_data["cache"]["acmr_after"].as_f64().unwrap()
            <= optimized_data["cache"]["acmr_before"].as_f64().unwrap()
    );
    assert_eq!(
        optimized_data["output_inspection"]["triangle_count"],
        optimized_data["output_triangle_count"]
    );

    let sdf = call(
        31,
        "geometry_sdf_mesh",
        doc(serde_json::json!({
            "min":[-1.5,-1.5,-1.5],"max":[1.5,1.5,1.5],"resolution":[16,16,16],
            "root":{"op":"sphere","center":[0,0,0],"radius":1.0}
        })),
    );
    let sdf_data = data(&sdf);
    assert_eq!(sdf_data["inspection"]["closed"], true);
    assert_eq!(sdf_data["node_count"], 1);
    let sphere_volume = 4.0 / 3.0 * std::f64::consts::PI;
    let sdf_error = (sdf_data["inspection"]["signed_volume"].as_f64().unwrap() - sphere_volume)
        .abs()
        / sphere_volume;
    assert!(sdf_error < 0.2, "sdf volume error {sdf_error}");

    let mut hill = Vec::new();
    for y in 0..11 {
        for x in 0..11 {
            let dx = x as f64 - 5.0;
            let dy = y as f64 - 5.0;
            hill.push(0.5 + 4.0 * (1.0 - (dx * dx + dy * dy).sqrt() / 6.0).max(0.0));
        }
    }
    let erosion = call(
        32,
        "terrain_erosion_simulate",
        doc(serde_json::json!({
            "kind":"hydraulic","width":11,"height":11,"heights":hill,
            "seed":7,"droplets":200,"erode_speed":0.3,"deposit_speed":0.3
        })),
    );
    let erosion_data = data(&erosion);
    assert_eq!(erosion_data["kind"], "hydraulic");
    assert!(erosion_data["max_abs_change"].as_f64().unwrap() > 0.0);
    assert_eq!(erosion_data["heights"].as_array().unwrap().len(), 121);
    assert_eq!(
        erosion_data["fingerprint_sha256"].as_str().unwrap().len(),
        64
    );

    let hydrology = call(
        33,
        "terrain_hydrology_analyze",
        doc(serde_json::json!({
            "width":5,"height":5,
            "heights":[5,5,5,5,5, 5,5,5,5,5, 5,5,0,5,5, 5,5,5,5,5, 5,5,5,5,5],
            "include_accumulation":true,"top_k":3,"river_threshold":2
        })),
    );
    let hydrology_data = data(&hydrology);
    assert_eq!(hydrology_data["depression_filled_cells"], 1);
    assert_eq!(hydrology_data["filled_heights"][12], 5.0);
    assert_eq!(hydrology_data["max_accumulation"], 4);
    assert_eq!(hydrology_data["top_accumulation"][0]["index"], 0);
    assert_eq!(hydrology_data["accumulation"].as_array().unwrap().len(), 25);

    let building = call(
        34,
        "geometry_architecture_generate",
        doc(serde_json::json!({
            "width":12,"depth":8,"storeys":2,"storey_height":3,"bays_x":4,"bays_y":3
        })),
    );
    let building_data = data(&building);
    assert_eq!(building_data["window_openings"], 28);
    assert_eq!(building_data["inspection"]["closed"], true);
    assert_eq!(
        building_data["triangle_count"],
        building_data["component_shells"].as_u64().unwrap() * 12
    );

    let packed = call(
        35,
        "geometry_uv_pack",
        doc(serde_json::json!({
            "islands":[{"width":1,"height":1},{"width":1,"height":1},{"width":1,"height":1},{"width":1,"height":1}],
            "padding":0,"allow_rotation":false,"power_of_two":true
        })),
    );
    let packed_data = data(&packed);
    assert_eq!(packed_data["atlas_width"], 2.0);
    assert_eq!(packed_data["atlas_height"], 2.0);
    assert_eq!(packed_data["placements"].as_array().unwrap().len(), 4);
    let invalid_pack = call(
        36,
        "geometry_uv_pack",
        doc(serde_json::json!({"islands":[]})),
    );
    assert!(
        invalid_pack.get("error").is_some() || invalid_pack["result"]["isError"] == true,
        "{invalid_pack}"
    );

    // --- ARC 03 physics kernel tools ---
    let structure = call(
        37,
        "physics_structure_analyze",
        doc(serde_json::json!({
            "nodes":[
                {"position":[0,0,0],"mass_kg":10,"supported":true},
                {"position":[0,0,1],"mass_kg":10,"supported":false},
                {"position":[0,0,2],"mass_kg":10,"supported":false}
            ],
            "members":[
                {"a":0,"b":1,"area_m2":0.05,"material":"concrete"},
                {"a":1,"b":2,"area_m2":0.05,"material":"concrete"}
            ],
            "loads":[{"node":2,"force_n":[0,0,-50]}],
            "gravity_mps2":9.81
        })),
    );
    let structure_data = data(&structure);
    assert_eq!(structure_data["stable_under_gravity"], true);
    assert_eq!(structure_data["unresolved_load_n"], 0.0);
    assert_eq!(
        structure_data["bridge_members"].as_array().unwrap().len(),
        2
    );
    assert_eq!(structure_data["load_path_redundancy"], 1.0);
    assert_eq!(
        structure_data["fingerprint_sha256"].as_str().unwrap().len(),
        64
    );

    let fracture = call(
        38,
        "physics_fracture_propagate",
        doc(serde_json::json!({
            "fragments":[
                {"position":[0,0,0],"mass_kg":5,"radius_m":0.5,"strength":1000,"supported":true},
                {"position":[0,0,1],"mass_kg":5,"radius_m":0.5,"strength":1000,"supported":false},
                {"position":[0,0,2],"mass_kg":5,"radius_m":0.5,"strength":1000,"supported":false}
            ],
            "bonds":[
                {"a":0,"b":1,"strength":200},
                {"a":1,"b":2,"strength":200}
            ],
            "impacts":[{"position":[0,0,1],"radius_m":0.9,"energy_j":5000}],
            "cascade":true,
            "max_cascade_steps":16
        })),
    );
    let fracture_data = data(&fracture);
    assert!(fracture_data["bonds_broken"].as_u64().unwrap() >= 1);
    assert_eq!(fracture_data["fragments_dislodged"], 2);
    assert_eq!(fracture_data["collapse_predicted"], true);
    assert_eq!(
        fracture_data["fingerprint_sha256"].as_str().unwrap().len(),
        64
    );

    let materials = call(
        39,
        "physics_material_validate",
        doc(serde_json::json!({
            "materials":[
                {"name":"test_glass","density_kg_m3":2500,"youngs_modulus_pa":7e10,
                 "compressive_strength_pa":1e9,"tensile_strength_pa":5e7,"shear_strength_pa":4e7,
                 "fracture_toughness_mpa_sqrtm":0.75,"friction_static":0.4,"friction_dynamic":0.4,
                 "friction_static_wet":0.3,"restitution":0.55,"mohs_hardness":5.5,"brittle":true},
                {"name":"bad_rubber","density_kg_m3":1200,"youngs_modulus_pa":1e7,
                 "compressive_strength_pa":2e7,"tensile_strength_pa":1.5e7,"shear_strength_pa":5e6,
                 "fracture_toughness_mpa_sqrtm":5,"friction_static":1.0,"friction_dynamic":1.5,
                 "friction_static_wet":0.7,"restitution":1.5,"mohs_hardness":2,"brittle":false}
            ],
            "include_table":false
        })),
    );
    let materials_data = data(&materials);
    assert_eq!(materials_data["error_count"], 1);
    let classes = materials_data["classes"].as_array().unwrap();
    assert_eq!(classes[0]["fracture_mode"], "shatter");
    assert!(
        classes[0]["specific_fracture_energy_j_m3"]
            .as_f64()
            .unwrap()
            > 1.0
    );
    assert!(
        materials_data["issues"]
            .as_array()
            .unwrap()
            .iter()
            .any(|i| i["field"] == "restitution" && i["severity"] == "error"),
        "{materials_data}"
    );

    let budget = call(
        40,
        "physics_budget_estimate",
        doc(serde_json::json!({
            "rigid_bodies":50000,"constraints":10000,"destruction_fragments":5000,
            "position_iterations":8,"velocity_iterations":4,"substeps":1,"target_fps":30,
            "hardware_tier":"medium"
        })),
    );
    let budget_data = data(&budget);
    assert_eq!(budget_data["fits_budget"], false);
    assert!(budget_data["headroom_ms"].as_f64().unwrap() < 0.0);
    assert!(
        !budget_data["recommendations"]
            .as_array()
            .unwrap()
            .is_empty()
    );
    assert_eq!(budget_data["confidence"], "estimated");

    let stability = call(
        41,
        "physics_stability_check",
        doc(serde_json::json!({
            "constraints":[
                {"kind":"spring","stiffness":1e6,"damping":0,"mass_a_kg":1,"mass_b_kg":1,
                 "rest_length_m":0,"compliance":0,"max_mass_ratio":10}
            ],
            "timestep_s":0.0166667,"substeps":1,"gravity_mps2":9.81
        })),
    );
    let stability_data = data(&stability);
    assert_eq!(stability_data["stable"], false);
    assert_eq!(stability_data["recommended_substeps"], 30);
    assert!(stability_data["error_count"].as_u64().unwrap() >= 1);

    let consistency = call(
        42,
        "physics_consistency_verify",
        doc(serde_json::json!({
            "bodies":[
                {"name":"crate","mass_kg":20,"dimensions_m":[0.5,0.5,0.5],"density_kg_m3":800,
                 "restitution":0.3,"friction_static":0.5,"friction_dynamic":0.4,"kinematic":false},
                {"name":"door","mass_kg":0,"dimensions_m":[1.0,0.1,2.0],
                 "restitution":0.3,"friction_static":0.5,"friction_dynamic":0.4,"kinematic":true}
            ],
            "total_mass_budget_kg":15,"gravity_mps2":9.81
        })),
    );
    let consistency_data = data(&consistency);
    assert_eq!(consistency_data["verdict"], "warnings");
    assert_eq!(consistency_data["mass_density_mismatches"], 1);
    assert_eq!(consistency_data["total_mass_kg"], 20.0);

    let bad_structure = call(
        43,
        "physics_structure_analyze",
        doc(serde_json::json!({"nodes":[],"members":[]})),
    );
    assert!(
        bad_structure.get("error").is_some() || bad_structure["result"]["isError"] == true,
        "{bad_structure}"
    );

    drop(stdin);
    let _ = child.wait();
}

#[test]
fn cli_v22_rendering_guard_profiles_and_visual_evidence() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();
    let tmp = tempfile::tempdir().unwrap();
    let proj_dir = tmp.path();
    let uproj = proj_dir.join("Dummy.uproject");
    std::fs::write(&uproj, r#"{"FileVersion":3,"Plugins":[]}"#).unwrap();
    let cfg_dir = proj_dir.join("Config");
    std::fs::create_dir_all(&cfg_dir).unwrap();
    let ini = cfg_dir.join("DefaultEngine.ini");
    std::fs::write(&ini, "[URL]\nGameName=Dummy\n").unwrap();

    // Rendering profiles list all 8 profiles
    let prof_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "rendering",
            "profiles",
        ])
        .output()
        .unwrap();
    assert!(prof_out.status.success());
    let profs: Value = serde_json::from_slice(&prof_out.stdout).unwrap();
    assert_eq!(profs.as_array().unwrap().len(), 8);

    // Guarded rendering apply refuses without --approve
    let denied = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "rendering",
            "apply",
            "--uproject",
            uproj.to_str().unwrap(),
            "--profile",
            "balanced",
        ])
        .output()
        .unwrap();
    assert!(!denied.status.success());

    // Guarded rendering apply succeeds with --approve and rolls back cleanly
    let approved = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "rendering",
            "apply",
            "--uproject",
            uproj.to_str().unwrap(),
            "--profile",
            "balanced",
            "--approve",
        ])
        .output()
        .unwrap();
    assert!(
        approved.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&approved.stderr)
    );
    assert!(
        std::fs::read_to_string(&ini)
            .unwrap()
            .contains("r.SDK.Profile=balanced")
    );

    let rb = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "rendering",
            "rollback",
            "--uproject",
            uproj.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(rb.status.success());
    assert_eq!(
        std::fs::read_to_string(&ini).unwrap(),
        "[URL]\nGameName=Dummy\n"
    );

    // Visual evidence inspection against Evidence/Before
    let ev_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "visual",
            "inspect",
            "--dir",
            root.join("Evidence/Before").to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(ev_out.status.success());
    let ev: Value = serde_json::from_slice(&ev_out.stdout).unwrap();
    assert_eq!(ev["multi_angle_verified"], true);
}

#[test]
fn cli_v23_fbx_validation_and_pipeline_preflight() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();
    let tmp = tempfile::tempdir().unwrap();

    // Verify binary FBX validation via CLI
    let fbx = tmp.path().join("SM_TestProp.fbx");
    let mut bytes = Vec::new();
    bytes.extend_from_slice(b"Kaydara FBX Binary  \0\x1a\x00");
    bytes.extend_from_slice(&7500u32.to_le_bytes());
    bytes.extend_from_slice(&[0u8; 32]);
    std::fs::write(&fbx, &bytes).unwrap();

    let fbx_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "assets",
            "validate",
            "--path",
            fbx.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(
        fbx_out.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&fbx_out.stderr)
    );
    let fbx_val: Value = serde_json::from_slice(&fbx_out.stdout).unwrap();
    assert_eq!(fbx_val["fbx"]["valid"], true);
    assert_eq!(fbx_val["fbx"]["version"], 7500);

    // Zero-cost gate rejects non-zero budget
    let paid_spec = tmp.path().join("paid_spec.json");
    std::fs::write(
        &paid_spec,
        serde_json::json!({
            "job_id": "v23-paid",
            "asset_name": "SM_Test",
            "backend": "google_colab_mcp",
            "model_kind": "hunyuan3d2",
            "budget_inr": 100
        })
        .to_string(),
    )
    .unwrap();
    let denied = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "assets",
            "pipeline-preflight",
            "--spec",
            paid_spec.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(!denied.status.success());

    // AssetProductionStudio capabilities are registered
    let cap_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "capabilities",
            "inspect",
            "blender-blender-modeling",
        ])
        .output()
        .unwrap();
    assert!(cap_out.status.success());
    let cap: Value = serde_json::from_slice(&cap_out.stdout).unwrap();
    assert_eq!(cap["studio"], "asset-production-studio");

    // V2.4 Scenario expert skill + 13-dimension Expert Visual Quality Gate
    let gate_cap = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "capabilities",
            "inspect",
            "expert-visual-quality-gate",
        ])
        .output()
        .unwrap();
    assert!(gate_cap.status.success());
    let gval: Value = serde_json::from_slice(&gate_cap.stdout).unwrap();
    assert_eq!(gval["studio"], "production-studio");
    assert_eq!(gval["status"], "NATIVE_RUST");

    let gate_in = tmp.path().join("expert_gate.json");
    std::fs::write(
        &gate_in,
        serde_json::json!({
            "project_name": "IndustrialRealism",
            "iteration": 1,
            "max_iterations": 3,
            "baseline_project_name": "IndustrialOutpost",
            "baseline_human_rating_out_of_10": 6.0,
            "target_rating_out_of_10": 8.0,
            "evidence_dir": root.join("Evidence/After").to_str().unwrap(),
            "materials": [{
                "name": "MI_BrushedSteel",
                "style": "industrial",
                "material_class": "brushed_metal",
                "metallic": 0.9,
                "roughness_min": 0.24,
                "roughness_max": 0.44,
                "emissive_strength": 0.0,
                "has_normal_map": true,
                "has_orm_map": true,
                "imperfection_layers": ["scratches"],
                "depth_technique": "normal_plus_orm"
            }],
            "atmosphere": {
                "name": "IndustrialOvercast",
                "style": "industrial",
                "weather_state": "OvercastHaze",
                "time_of_day_hours": 15.5,
                "solar_kelvin": 5600.0,
                "global_fog_density": 0.005,
                "local_fog_extinction": 0.22,
                "volumetric_clouds_enabled": true,
                "bloom_intensity": 0.22,
                "exposure_min_brightness": 0.08,
                "exposure_max_brightness": 1.4,
                "requires_third_party_sky_pack": false
            },
            "assets": [{
                "asset_name": "SM_HighPressureManifold",
                "lod_count": 3,
                "collision_hull_count": 4,
                "uv_channels": 1,
                "non_manifold_edges": 0,
                "degenerate_triangles": 0,
                "max_ground_gap_cm": 0.0,
                "weighted_normals_applied": true,
                "fbx_or_glb_verified": true
            }],
            "rendering": {
                "physical_light_units_explicit": true,
                "light_kelvin_min": 3200.0,
                "light_kelvin_max": 5600.0,
                "unbound_ppv_present": true,
                "exposure_range_warning": false,
                "ambient_occlusion_levels": 2,
                "double_occlusion_detected": false,
                "contact_shadow_length": 0.08,
                "contact_shadows_enabled": true,
                "temporal_reconstruction_method": "tsr",
                "temporal_artifacts_detected": false,
                "target_native_fps": 40.0,
                "measured_native_fps": 58.86,
                "measured_vram_mb": 2969,
                "vram_budget_mb": 4096
            },
            "human_rating_out_of_10": null,
            "human_accepted": false
        })
        .to_string(),
    )
    .unwrap();
    let gate_out = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "visual",
            "expert-gate",
            "--input",
            gate_in.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(
        gate_out.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&gate_out.stderr)
    );
    let greport: Value = serde_json::from_slice(&gate_out.stdout).unwrap();
    assert_eq!(greport["dimensions"].as_array().unwrap().len(), 13);
    assert_eq!(greport["beats_baseline"], true);
    assert_eq!(greport["human_accepted"], false);
}

#[test]
fn cli_character_engineering_profiles_locomotion_and_routing() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();

    let prof = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "character",
            "profiles",
            "--vram-mb",
            "4096",
        ])
        .output()
        .unwrap();
    assert!(prof.status.success());
    let plist: Value = serde_json::from_slice(&prof.stdout).unwrap();
    assert_eq!(plist.as_array().unwrap().len(), 4);

    let dual = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "character",
            "locomotion-select",
            "--arch",
            "jatra",
            "--dual-mandatory",
        ])
        .output()
        .unwrap();
    assert!(!dual.status.success());

    let lmm = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "character",
            "locomotion-select",
            "--arch",
            "lmm",
        ])
        .output()
        .unwrap();
    assert!(!lmm.status.success());

    let route = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "character",
            "route",
            "--prompt",
            "Make this MetaHuman speak using audio",
        ])
        .output()
        .unwrap();
    assert!(route.status.success());
    let routed: Value = serde_json::from_slice(&route.stdout).unwrap();
    let sel = routed["selected_skills"].as_array().unwrap();
    assert!(sel.iter().any(|s| s == "ue-lip-synchronization"));
}

#[test]
fn cli_epic_native_engineering_shader_log_and_routing() {
    let bin = env!("CARGO_BIN_EXE_uesdk");
    let root = sdk_root();
    let tmp = tempfile::tempdir().unwrap();

    // Toolchain & shader compiler probe
    let sc = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "native",
            "shader-compiler",
        ])
        .output()
        .unwrap();
    assert!(sc.status.success());

    let tc = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "native",
            "toolchain-status",
        ])
        .output()
        .unwrap();
    assert!(tc.status.success());
    let tc_val: Value = serde_json::from_slice(&tc.stdout).unwrap();
    assert_eq!(tc_val["git_primary_vcs"], true);
    assert_eq!(tc_val["lore_auto_migrate"], false);

    // Log diagnostic test
    let log_file = tmp.path().join("ubt_fail.log");
    std::fs::write(
        &log_file,
        "Test.cpp(12): error C2065: 'X': undeclared\nLogScript: Error: Accessed None\n",
    )
    .unwrap();
    let diag = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "native",
            "diagnose-log",
            "--log",
            log_file.to_str().unwrap(),
        ])
        .output()
        .unwrap();
    assert!(diag.status.success());
    let dval: Value = serde_json::from_slice(&diag.stdout).unwrap();
    assert_eq!(dval["error_count"], 2);

    // Route water compute shader prompt
    let rt = Command::new(bin)
        .args([
            "--sdk-root",
            root.to_str().unwrap(),
            "native",
            "route",
            "--prompt",
            "Create realistic water simulation with a custom compute shader",
        ])
        .output()
        .unwrap();
    assert!(rt.status.success());
    let rval: Value = serde_json::from_slice(&rt.stdout).unwrap();
    let sel = rval["selected_skills"].as_array().unwrap();
    assert!(sel.iter().any(|s| s == "ue-compute-shaders"));

    // Live DXC test when installed
    let sc_val: Value = serde_json::from_slice(&sc.stdout).unwrap();
    if sc_val["installed"] == true {
        let good_cs = tmp.path().join("good.hlsl");
        std::fs::write(
            &good_cs,
            "RWStructuredBuffer<float> Out : register(u0); [numthreads(64,1,1)] void CSMain(uint3 id : SV_DispatchThreadID) { Out[id.x] = 1.0; }",
        )
        .unwrap();
        let sv_ok = Command::new(bin)
            .args([
                "--sdk-root",
                root.to_str().unwrap(),
                "native",
                "shader-validate",
                "--source",
                good_cs.to_str().unwrap(),
                "--profile",
                "cs_6_0",
                "--entry",
                "CSMain",
            ])
            .output()
            .unwrap();
        assert!(sv_ok.status.success());

        let bad_cs = tmp.path().join("bad.hlsl");
        std::fs::write(&bad_cs, "float4 Bad() : SV_Target { return missing_sym; }").unwrap();
        let sv_bad = Command::new(bin)
            .args([
                "--sdk-root",
                root.to_str().unwrap(),
                "native",
                "shader-validate",
                "--source",
                bad_cs.to_str().unwrap(),
                "--profile",
                "ps_6_0",
                "--entry",
                "Bad",
            ])
            .output()
            .unwrap();
        assert!(!sv_bad.status.success());
    }
}
