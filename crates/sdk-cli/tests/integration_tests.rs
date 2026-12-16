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
    assert_eq!(val["skill_count"], 47);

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

    drop(stdin);
    let _ = child.wait();
}
