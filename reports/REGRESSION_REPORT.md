# Regression Report (SDK V1 + SDK V2 + Bridge)

## Summary

All Rust V2 unit/integration checks, Python V1+V2 unit tests, Antigravity CLI strict plugin checks, and the external `unreal-antigravity-bridge` checkout test suite were executed against the `sdk-v2` branch without regressing SDK V1 rollback (`sdk-v1-baseline` tag on `main`).

## Suite Results

| Suite | Command | Scope | Result |
| --- | --- | --- | --- |
| Rust Formatting | `cargo fmt --check` | All 10 Cargo workspace crates | Passed |
| Rust Linter | `cargo clippy --workspace --all-targets -- -D warnings` | All crates, binaries, tests | Passed (`0` warnings) |
| Rust Unit & Integration Tests | `cargo test --workspace` | `sdk-core`, `sdk-security`, `sdk-assets`, `sdk-orchestrator`, `sdk-certification`, `sdk-unreal-adapter`, `sdk-cli` CLI & `rmcp` MCP stdio integration | 12 passed, 0 failed |
| Rust Release Build | `cargo build --release` | `target/release/uesdk.exe` | Passed |
| Python SDK V1 + V2 Tests | `python -m unittest discover -s tests -v` | All 24 V1 regression tests + 2 V2 registry/CLI parity tests | 26 passed, 0 failed |
| Antigravity CLI Validation | `agy plugin validate --strict` | 7 V1 studio bundles + V2 `unreal-game-development-sdk` plugin | 8 bundles passed |
| Bridge Checkout Suite | `pytest -q <bridge-checkout>\tests` | Existing bridge security, MCP, playtest, and orchestrator suite | 397 passed |

## Non-Blocking / Environment Notes

- Live Antigravity model-prompt inference check was previously recorded as blocked by `HTTP 429` (insufficient AI credits) in `ARC_STATUS.md` and `docs/ANTIGRAVITY_SKILL_SETUP.md`; local Antigravity CLI (`1.5.31`) plugin validation and global skill installation (`%USERPROFILE%\.gemini\config\skills\unreal-game-development-sdk`) succeeded.
- `antigravity-sdk-quality-skill.zip` was absent on host storage; replaced by original SDK V2 `ue-sdk-quality-certification`.
- `unreal-engine-skills-master.zip` remains quarantined (`QUARANTINED_UNLICENSED_AND_UE59`).
