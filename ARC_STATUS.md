# ARC status

- ARC 04.3 defines the live Unreal implementation framework for the 14 ARC 04.2 environmental specialist skills: 10 disposable fixture maps (L_Rainfall_Wetness, L_WindowWater, L_WindVegetation, L_BiomeLifecycle, L_OceanCoast, L_Atmosphere, L_SnowIce, L_Weathering, L_Geospatial, L_IntegratedEnvironment), 10 Python automation scripts, live editor handshake report, visual quality methodology, performance benchmark methodology, hardware-adaptive quality profiles, cross-ARC validation backlog, maturity matrix, and limitations. Totals remain 207 skills / 311 capabilities (no new skills added; ARC 04.2 skills are L2 actionable, L5 live certification pending editor session). Live editor execution unavailable in headless environment — UE Editor cannot launch without active display. See [release report](docs/environmental-simulation-ecosystem-engineering/arc04-3/FINAL_RELEASE_REPORT.md).

- ARC 04.2 adds fourteen environmental specialist skills and fourteen knowledge-only capabilities (207 skills / 311 capabilities), cross-links thirteen existing skills, remediates 24 legacy body-length warnings and verifies 25 mandatory environmental prompts. Skill authoring, offline self-tests, registries and routing are verified; live Unreal fixtures, visual assessment and RTX 2050 benchmarks are tracked separately in ARC 04.3. See [release report](docs/environmental-simulation-ecosystem-engineering/arc04-2/FINAL_RELEASE_REPORT.md).

- ARC 04 adds three environmental specialists and three native Unreal authoring handoffs. The SDK now tracks 193 skills and 297 capabilities. See the [ARC 04 release report](docs/environmental-simulation-ecosystem-engineering/FINAL_RELEASE_REPORT.md).

- ARC 03 advanced physics added ten gameplay specialist skills, six offline Rust MCP tools and three native Unreal authoring handoffs. The inventory is 190 skills and 294 capabilities. See the [ARC 03 release report](docs/advanced-physics-destruction-engineering/FINAL_RELEASE_REPORT.md).

- ARC 02 terrain and geometry expansion added seven specialist world-studio skills, seven offline Rust kernel capabilities (`geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack`, `geometry-sdf-mesh`, `terrain-erosion-simulate`, `terrain-hydrology-analyze`, `geometry-architecture-generate`) and two knowledge-only native handoff capabilities. Totals are 180 skills / 285 capabilities. Offline kernel tests, MCP integration and router checks are verified; native `.uasset`/Landscape creation remains L2/L3 guidance pending an authorized UE 5.8.4 live fixture. See [release report](docs/terrain-geometry-engineering/FINAL_RELEASE_REPORT.md) and [limitations](docs/terrain-geometry-engineering/LIMITATIONS.md).

- Advanced engineering includes scoped parallel simulation, a Rust-to-editor transform fixture and a standalone RTX 2050 compute benchmark. [Evidence and runtime boundaries](docs/advanced-engineering/RUNTIME_CERTIFICATION.md).

- The simulation execution kernel extends the existing spatial and replay foundation. See [kernel delivery and verification](docs/spatial-simulation-engineering/KERNEL_IMPLEMENTATION_REPORT.md). Native runtime validation remains a separate authorized fixture.

- ARC 01 is partial. Verified 24 extracted snapshots against manifest counts, the collector ZIP CRC, installed versions, and the enabled bridge registration. Individual archive SHA-256 verification is unavailable. See [recovery evidence](reports/RECOVERY_REPORT.md).
- ARC 02 is partial. Rescanned 25 source entries and regenerated six audit reports. Found 828 skill files, 54 plugin manifests or descriptors, 196 Markdown files under agent directories, and 1,348 scripts. There are 31 duplicate candidates after classification filters. Per-component approval and full category coverage remain pending.
- ARC 03 is partial. The GitHub connector returned 60 Epic Games search rows and priority repository metadata. Complete authenticated pagination, source review and commit pinning remain pending.
- ARC 08 is partial. The installed bridge is present, but initialization against the prior Cube endpoint failed because there was no listener. See [bridge evidence](reports/BRIDGE_INTEGRATION_MATRIX.md).
- Other ARCs remain pending. Use an SDK-owned disposable project for live certification.
- ARC 02 component coverage now includes 13,721 files with provisional dispositions and five passing inventory tests. See [component inventory](reports/COMPONENT_INVENTORY.md).
- ARC 03 now includes five pinned references. OpenRigLogic is pinned to the 5.8 release branch. The remaining Epic candidates and complete authenticated inventory still need review.
- ARCs 04â€“07, 13 and 14 have an initial SDK scaffold: seven original workflow skills, a capability registry, and seven packages passing strict Antigravity CLI validation. Workflow execution and live mapping are pending.
- ARC 17 has a workspace-local installer with status and uninstall. ARC 18 has eight passing automated tests, including repeated installation, edited-file refusal, and cleanup that preserves unrelated skills.
- ARC 15 has ten genre planning templates linked to registry identifiers. Live prototype acceptance remains pending.
- ARC 08 and ARC 19 Test 01 passed read-only connectivity, project identity, discovery and active level inspection in an SDK-owned disposable UE 5.8.4 editor. Mutation tests require the existing bridge operator review.
- ARC 19 map bootstrap passed human approval, clean single-package world checks and on-disk persistence in the disposable project. A material instance proposal is awaiting its own bridge approval.
- ARC 19 Test 03 passed for a material instance: all three operator-approved operations reconciled and the saved package was verified on disk.
- ARC 19 Test 02 passed in the disposable map: cube placement, transform readback, reconciliation, and post-reopen persistence verified.
- ARC 17 now supports updating an installed workspace and rolling back the prior managed skill contents. All 13 SDK tests passed.
- ARC 19 PIE smoke test started and stopped successfully through the existing bridge checkout. The temporary map produced no gameplay acceptance signals.
- ARC 17 includes activation and deactivation for workspace skills. Latest SDK regression suite: 14 passed.
- ARC 19 Test 04 passed guarded Actor Blueprint creation, compilation, editor readback and on-disk save. BeginPlay runtime execution remains pending.
- ARC 03 authenticated enumeration returned 66 Epic Games repositories, including six non-public records. Verified targeted UnrealEngine and ARTv2 access without collecting restricted source.
- ARC 19 Blueprint runtime fixture passed: approved placement persisted after reopening, PIE emitted the exact BeginPlay signal once, and shutdown completed with zero runtime errors.
- ARC 19 vertical slice has a compiled and saved AC_Health component. BP_EnergyCore collision readback passed after an isolated bridge verifier fix, but the asset is dirty and its save remains unverified. Door authoring and arena and HUD approval are pending.
- Reconciled BP_EnergyCore in place, verified its graph event and editable properties, and saved only that package through the bridge guard.
- BP_ExitDoor compiled, saved and passed editor readback. All three vertical-slice Blueprint packages now have verified saves. Arena and HUD assembly remain pending.
- SentinelArena was bootstrapped and saved through operator review. The 17-operation arena geometry plan is awaiting exact approval.
- Arena recovery finished and verified persistence after reopening. HUD preflight found the disposable arena dirty and requires the bridge dirty-level review before HUD authoring.
- WBP_SentinelHUD creation, widget assembly, compilation and save passed the approved 15-operation plan. Runtime integration remains pending.
- SentinelArena passed a clean bounded PIE startup and shutdown. No gameplay signals were observed, so playable acceptance remains open.
- The disposable arena ran with the installed Third Person template. Left movement, jump and camera following were observed. No gameplay interaction was accepted in this run.
- Expanded the Antigravity library to 17 workspace SDK skills and one separate global C++ skill. Verified local installation without changing the original seven workspace skills. The bridge already supplies unreal-mcp. The Antigravity inference check returned HTTP 429 for exhausted credits.
- Live collectible fixture passed a boundary-crossing PIE test: one pickup signal, collected and hidden flags true, and clean shutdown. Score and HUD binding remain open.
- Verified score and live HUD in SentinelArena PIE. One pickup changed PlayerState score from 0 to 1 and the instantiated HUD readback from Cores: 0 / 3 to Cores: 1 / 3.
- Hazard and live health HUD passed in disposable PIE: 100 to 65 to 30 to 0, one depletion, clean stop. The pickup score/HUD regression still passes.
- Exit gating passed the scripted PIE scenario: closed at zero cores, three real pickups, score/HUD at three, door opened, and STATE: WON. Manual E input, restart, NPC behavior and telekinesis remain open.

- Scripted post-win restart passed in PIE. The exit closed and relocked, the core became visible and uncollected, and score and the HUD returned to zero.

- The disposable arena NPC patrol passed in PIE with waypoint arrivals 1, 0, 1 and no runtime errors. Physics collision and telekinesis remain open.

- Telekinesis passed the scripted PIE sequence: range rejection, grab, movement, release, re-grab, throw, and a west wall collision. Physical key presses and guarded external import remain open.
