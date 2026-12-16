# SDK V2.3 Final Certification Report

## Certification Outcome

- **Automated Verification Status**: **AUTOMATED_VERIFIED_AWAITING_HUMAN_ACCEPTANCE**
- **Human Visual Acceptance**: **Pending (`human_accepted: false`, `human_rating_out_of_10: null`)** — benchmark environment has not yet been inspected by the human operator post-V2.3 changes.
- **Baseline Reference**: `D:\work\skilltest\IndustrialOutpost.uproject` preserved completely unmodified (`6/10` human visual baseline).
- **Policy Compliance**: `₹0` mandatory zero-cost budget upheld; `sdk-v1-baseline` and `sdk-v2.0-baseline` preserved; `main` untouched; all changes remain scoped to branch `sdk-v2`.

## Verified Scope & Evidence

1. **Upstream Audit & Attribution**:
   - Audited 4 V2.3 upstream zips: `agent-unreal-main.zip` (MIT), `cc-blender-skill-main.zip` (MIT, 30 skills), `unreal-engine-skills-main_(1).zip` (SHA-256 duplicate deduplicated cleanly), `unreal-game-assets-creation-skill-main.zip` (unlicensed -> quarantined, zero files copied).
   - Updated `registry/skills-v2.json` (**124** skills), `registry/capabilities-v2.json` (**208** capabilities), `registry/skill-provenance.json`, and `antigravity/skills/unreal-game-development-sdk/SKILL.md`.
2. **Rust & Python Build / Test Verification**:
   - `StudioId::AssetProductionStudio` integrated across `sdk-core`, `sdk-cli`, `sdk-mcp`, and `sdk-capabilities`.
   - `sdk-assets::pipeline` added FBX header inspector, Blender discovery, zero-cost + VRAM preflight gate, and owned-PID guard (`4` unit tests passing).
   - `sdk-mcp` expanded with `blender_status`, `preflight_asset_pipeline`, and `inspect_exported_asset`.
   - Full `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, `cargo build --release`, and `python -m unittest discover -s tests -v` (`26/26` passing) verified green after final edits.
3. **Live Blender 4.5.9 -> UE 5.8.4 Execution & Persistence**:
   - Headless `Blender 4.5.9 LTS` produced `SM_HighPressureManifold` and `SM_SwitchgearCabinet` (`.fbx` + `.glb` + PBR textures, SHA-256 verified via `uesdk.exe`).
   - Guarded UE 5.8.4 import created 3 LODs, verified convex collision (`4` hulls / `1` hull), bound `M_IndustrialLayeredPBR` child materials, saved to `/Game/IndustrialRealism/Maps/L_IndustrialRealism`, and passed cold reopen persistence + live loopback MCP (`http://127.0.0.1:51196/mcp` `GetWorldState` `dirtyPackages: []`).
   - Visual critique loop caught & resolved coarse normal-map rippling and manifold rotation (`evidence/After/v23_*.png`).
4. **Live Standalone 1080p Gameplay & FPS (`evidence/Performance/upscaling_benchmark_v23.json`, `evidence/Runtime/gameplay_v23_log.txt`)**:
   - `INDUSTRIAL_REALISM_AUTOTEST_PASSED` (`AUTOTEST_LOCKED_DOOR_CHECK`, `AUTOTEST_GRAPHICS_SETTINGS apply/revert`, `AUTOTEST_ENV_CONTROLLER rain/dusk/reset`, `3` doors, `4/4` cores, `VICTORY_ACHIEVED`).
   - Measured 1080p Standalone FPS on **RTX 2050 (4 GB VRAM)** with Blender props active:
     - `Native_100`: `61.52 FPS` (1% low `52.01 FPS`, GPU `16.11 ms`)
     - `FXAA_100`: `63.91 FPS` (1% low `56.16 FPS`, GPU `15.53 ms`)
     - `TAA_100`: `61.58 FPS` (1% low `53.77 FPS`, GPU `16.10 ms`)
     - `TSR_Quality_85`: `53.92 FPS` (1% low `45.74 FPS`, GPU `18.58 ms`)
     - `TSR_Balanced_77`: `58.86 FPS` (1% low `49.93 FPS`, GPU `16.95 ms`)
     - `TSR_Performance_67`: `65.88 FPS` (1% low `54.25 FPS`, GPU `15.05 ms`)
     - `DynamicResolution_TSR`: `52.98 FPS` (1% low `47.22 FPS`, GPU `18.93 ms`)
   - Automated Visual Certification Scorecard (`evidence/Runtime/visual_cert_v23_result.json`): `agent_score_total: 87 / 100` (`agent_rating_out_of_10: 8.7`), `meets_performance_floor: true`.
5. **Known Remaining Items / Honest Limitations**:
   - Live Colab cloud execution (`uccb`) was not invoked on an active remote Colab GPU session (`uccb_status` verified `manual_colab` transport only); unquantized `Hunyuan3d2` local GPU inference requires `>= 8192 MB` VRAM and is properly blocked on 4 GB hardware.
   - `DLSS`/`FSR`/`XeSS` vendor plugins remain unbundled in `IndustrialRealism` (`plugins` flag false) and stay cleanly disabled without fabrication; UE `TSR` provides verified native reconstruction.
   - Human visual inspection (`human_accepted`) awaits operator review.
