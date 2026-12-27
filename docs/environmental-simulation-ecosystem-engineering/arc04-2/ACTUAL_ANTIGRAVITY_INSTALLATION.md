# Actual Antigravity installation (ARC 04.2)

## Release and plugin identity

- Content release commit: `e4fe6d26fc6608385fbf030207ae554cd0fc6348` (14 new specialists, 13 extended skills, 24 legacy length remediations, registries, router and tests).
- Installation tooling commit and synchronized release revision: `7d69966dee742b4bc8023d01c4d9d0572e6f1a99`.
- Plugin: `unreal-sdk-specialists`, version `2.0.0-alpha.2`, enabled at `%USERPROFILE%/.gemini/config/plugins/unreal-sdk-specialists/`.
- Master skill: `%USERPROFILE%/.gemini/config/skills/unreal-game-development-sdk/SKILL.md`, byte-identical to `antigravity/skills/unreal-game-development-sdk/SKILL.md`.
- Receipt: `.local/antigravity-sdk-releases/7d69966dee74-asxw0e3x/receipt.json` (gitignored; contains commit, version, install mode, all 207 discovered skill names and 797 installed file SHA-256 digests).
- Backup of the previous 193-skill installation and master skill: `.local/antigravity-sdk-releases/e4fe6d26fc66-xt3fmu4f/previous-plugin/` and `previous-master/`.

## Synchronization steps and locked-hub recovery

1. `python scripts/sync_antigravity_sdk.py preview` at `e4fe6d2` reported total 207, new 14, existing 193, retired 0.
2. The first `sync` staged and validated the 207-skill plugin (the Antigravity validator reported 207 skills and only the informational logo note), updated the global master skill, copied the previous plugin and master to the release backup, and then `agy plugin install` failed with `plugin is in use by another process` because the operator's running Antigravity Hub held the installed plugin directory. Windows refused to rename the directory aside. No user process was terminated.
3. The already-validated staged tree was applied in place to the user-level plugin with per-file temp-and-replace writes: 105 new files and 37 changed files (797 installed files total), preserving the running hub session. File digests then matched the validated stage exactly.
4. `scripts/sync_antigravity_sdk.py` was extended with a conservative fallback used only when `agy plugin install` reports the locked-directory error: it mirrors missing/changed staged files into the existing plugin directory with atomic per-file replacement, removes stale files, updates `plugin.json` only if changed, records the mode in the receipt, and still enforces the existing enabled-state, inventory and digest-tree equality checks. Ordinary installs continue to use `agy plugin install`. The change was committed and pushed as `7d69966`, then `preview` and `sync` were rerun from the clean verified checkout.
5. The rerun succeeded with receipt `install_mode: validated_in_place_update_locked_hub (0 files)` because the installed tree already held the validated 207-skill payload; the receipt confirms 207 enabled skills, all 207 expected names and exact digest equality for all 797 installed files against the staged release.

## Installed validation

- `agy plugin validate %USERPROFILE%/.gemini/config/plugins/unreal-sdk-specialists --json`: 207 skills, zero errors, zero warnings, one informational note (`no logo`).
- `agy plugin list --json`: `unreal-sdk-specialists` enabled, version `2.0.0-alpha.2`, 207 unique skill names including all 14 new specialists.
- All 24 legacy body-length warnings present in the previous installation are eliminated (0 skill bodies exceed 24,000 bytes; validator reports no body-length warnings).

## Fresh-session discovery and activation

Two fresh ACP stdio sessions (`agy acp --stdio`) were initialized against the canonical SDK workspace and an unrelated disposable fixture workspace. Both sessions advertised 207 of 207 SDK skills plus the `unreal-game-development-sdk` master skill, with 239 unique commands total (up from 225 in the 193-skill ARC 04.1 installation). All 14 new specialist commands were present.

No-edit plan-mode print activations were checked for four new commands; each returned relevant native UE 5.8.4 guidance in one turn:

- `/ue-computational-botany` - deterministic offline L-system/space-colonization skeleton generation and Geometry Script to Static Mesh handoff with PCG/ISM/HISM foliage scattering and vertex wind data.
- `/ue-surface-water-and-capillarity` - wetness snapshot controller, MaterialParameterCollection/RVT mirroring, surface wetness and window rivulet materials, offline hydrology masks.
- `/ue-geospatial-world-integration` - CRS/WGS84 to local ENU, 16-bit heightmap and orthophoto `ALandscape` import, RVT, World Partition, optional Cesium for Unreal 3D Tiles.
- `/ue-environmental-simulation-profiling` - locked scenario matrix benchmarking using Unreal Insights, `stat` commands, CSV profiler and `ConsoleVariables.ini` with p50/p95/p99 ledger evidence.

## Notes

- The running Antigravity IDE/Hub was not closed or modified; it may continue to show its already-loaded session state until restarted, while fresh CLI sessions read the updated 207-skill installation.
- No paid service, account purchase or cloud asset was used. Additional expenditure: INR 0.
