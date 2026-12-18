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
