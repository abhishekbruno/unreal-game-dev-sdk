# Regression Report (SDK V2.2)

**Branch:** `sdk-v2` (V1 baseline preserved at tag `sdk-v1-baseline`; V2.0 checkpoint preserved at tag `sdk-v2.0-baseline` @ `81f13af`)  
**Zero-Cost Constraint:** Verified local-only execution (`127.0.0.1`), `₹0` external spend.

## 1. Automated Rust & Python Regression Results

| Suite / Command | Scope Verified | Outcome | Details Observed |
|---|---|---|---|
| `cargo fmt --check` | Full Rust Cargo workspace (`11` crates) | **PASS** | Exit code `0`, clean formatting |
| `cargo clippy --workspace --all-targets -- -D warnings` | Strict lints (`-D warnings`) across all bins, libs, and integration tests | **PASS** | Exit code `0`, `0` warnings |
| `cargo test --workspace` | Unit + CLI + MCP stdio integration suite | **PASS** | `22 passed, 0 failed` (`sdk-assets: 1`, `sdk-certification: 1`, `sdk-cli: 4`, `sdk-core: 2`, `sdk-orchestrator: 1`, `sdk-rendering: 4`, `sdk-security: 3`, `sdk-unreal-adapter: 2`, `sdk-visual: 4`) |
| `cargo build --release` | Production `target/release/uesdk.exe` | **PASS** | Exit code `0` |
| `python -m unittest discover -s tests -v` | SDK V1/V2/V2.2 Python & release binary parity suite | **PASS** | `26 passed, 0 failed` |
| `uesdk.exe skills validate` | Registry integrity (`89` skills, `173` capabilities across `7` studios) | **PASS** | `valid: true` |

## 2. Targeted V2.2 Behavioral Assertions Covered

- **GPU & Compatibility Gating (`sdk-rendering`):** Verifies RTX 2050 Ampere (`8.6`) blocks DLSS Frame Generation and HWRT (`< 6 GB` VRAM floor), rejects simultaneous mutually exclusive upscalers, applies adaptive hysteresis deadbands, and enforces guarded INI checkpoint/rollback.
- **Material, Ownership, Atmosphere & Certification Guards (`sdk-visual`):** Rejects uniform glossy or over-emissive (`> 3.5`) realistic materials, rejects over-dense fog (`> 0.03`) and paid third-party sky pack requirements, blocks unmanaged actor deletion without approval, and refuses `human_accepted: true` certification without explicit operator confirmation.
- **Security & MCP (`sdk-security`, `sdk-cli`, `sdk-unreal-adapter`):** Rejects non-loopback endpoints (`0.0.0.0`, LAN IPs), verifies Windows `UnrealEditor.exe` PID + `.uproject` identity, enforces operator approval / dirty-world checks, and validates MCP stdio tool calls including V2.2 rendering and visual tools.

## 3. Live Unreal Engine 5.8.4 End-to-End Verification (`IndustrialRealism`)

- **UBT Win64 Development Compile:** `IndustrialRealismEditor` (`SDKVisualCore`, `IndustrialRealism`, `AntigravityWorldState`) compiled cleanly (`exit code 0`).
- **Offline Build & Material Pipeline (`UnrealEditor-Cmd.exe`):** `31` assets built & validated (`18` textures, `M_IndustrialLayeredPBR`, `11` instances, `L_IndustrialRealism.umap`) with `0` Python errors.
- **Live PIE AutoTest (`-IndustrialRealismAutoTest` / `run_autotest.flag`):**
  - `AUTOTEST_PAWN possessed=true grounded=true Z=95.2 name=BP_ThirdPersonCharacter_C_...`
  - `AUTOTEST_LOCKED_DOOR_CHECK label=ControlRoom allowed=false`
  - `AUTOTEST_GRAPHICS_SETTINGS apply=true revert=true gpu=NVIDIA GeForce RTX 2050`
  - `AUTOTEST_ENV_CONTROLLER rain=true dusk=true reset=true` (`ASDKEnvironmentController` native day/night + weather sweep)
  - `CORE_COLLECTED` (`4/4`), `DOOR_TOGGLED` (`3` doors), `VICTORY_ACHIEVED`, `INDUSTRIAL_REALISM_AUTOTEST_PASSED`
  - `0` Script / Blueprint / EnhancedInput errors (`scan_output_log.py` clean).
- **Standalone `-game` 1080p Upscaling Sweep:** `7/7` passes completed (`137`–`170` frames/pass, `54.67`–`67.80 FPS` with `VolumetricCloud` + `2` `ALocalFogVolume` active, verified `ECVF_SetByConsole` CVar switching).
- **Close & Reopen Persistence:** Cleanly reopened Unreal Editor (`127.0.0.1:51196`) -> verified `/Game/IndustrialRealism/Maps/L_IndustrialRealism`, `136` actors, `12` materials, `15` lighting/atmosphere/camera actors, `dirtyPackages: []`.
