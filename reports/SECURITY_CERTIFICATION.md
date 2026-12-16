# Security Certification Report

## SDK V1 Baseline Security Controls (Preserved)

The SDK release passed local checks for path containment, duplicate skill activation, preservation of unrelated workspace content, update and rollback, and removal refusal for an edited skill. Package building stages only registered manifests and Markdown skills, keeping executable upstream content and competing MCP configurations out of packages.

## SDK V2 Upstream Archive Quarantine & Provenance Controls

- **`unreal-engine-skills-master.zip` (84 skills, 3 scripts):** Quarantined (`QUARANTINED_UNLICENSED_AND_UE59`) due to missing `LICENSE` files, UE 5.9.0 target mismatch against installed UE 5.8.4, and unreviewed `.mjs` scripts.
- **`unreal-engine-skills-for-claude-code-plugin-main (2).zip`:** Quarantined Claude-specific `.claude-plugin/plugin.json`, `hooks/hooks.json`, and Unix `hooks/unreal-context.sh`; deduplicated `create-toolset`, `unreal-mcp`, and `unreal-skill` to the already installed `unreal-antigravity-bridge`.
- **`unreal-engine-skills-main.zip` (31 skills, MIT):** Verified UE 5.8 target, zero Claude hooks, zero executable scripts; converted into `studios/<studio>/skills/` with MIT `LICENSE` preserved.

## Rust Gateway & Bridge Security Enforcement (`sdk-security` + `sdk-orchestrator`)

- **Path Containment & SHA-256 Markers:** `sdk-core::safe_child` rejects `..`, absolute paths, drive letters, and `:`; `uesdk` workspace/global installers verify `.unreal-sdk-v2-sha256` markers before modifying or removing skills.
- **Loopback-Only Enforcement:** `validate_loopback_endpoint` permits only plain `http://127.0.0.1`, `http://localhost`, or `http://[::1]` with explicit path, rejecting `0.0.0.0`, `::`, LAN IPs, `https://`, embedded credentials, query strings, and fragments. `LoopbackUnrealClient` configures `redirect::Policy::none()` and `no_proxy()`.
- **Two-Factor Windows Process Identity:** `verify_process_identity` verifies the TCP port listener's `UnrealEditor.exe` executable path and unique `.uproject` command-line argument before dispatching tool calls.
- **Mutation Guard & Approval:** `enforce_execution_policy` blocks unapproved writes (`ApprovalRequired`), dirty-world writes (`DirtyWorldBlocked`), and blocked capabilities (`CapabilityBlocked`). `ExecutionGateway` serializes all non-read-only operations behind a `tokio::sync::Mutex`.
- **Zero-Cost Compliance (`₹0`):** Zero paid external AI APIs, zero API keys, and zero external cloud endpoints are used by the Rust SDK runtime.
