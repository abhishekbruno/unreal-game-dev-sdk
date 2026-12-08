# ARC status

- ARC 01 is partial. Verified 24 extracted snapshots against manifest counts, the collector ZIP CRC, installed versions, and the enabled bridge registration. Individual archive SHA-256 verification is unavailable. See [recovery evidence](reports/RECOVERY_REPORT.md).
- ARC 02 is partial. Rescanned 25 source entries and regenerated six audit reports. Found 828 skill files, 54 plugin manifests or descriptors, 196 Markdown files under agent directories, and 1,348 scripts. There are 31 duplicate candidates after classification filters. Per-component approval and full category coverage remain pending.
- ARC 03 is partial. The GitHub connector returned 60 Epic Games search rows and priority repository metadata. Complete authenticated pagination, source review and commit pinning remain pending.
- ARC 08 is partial. The installed bridge is present, but initialization against the prior Cube endpoint failed because there was no listener. See [bridge evidence](reports/BRIDGE_INTEGRATION_MATRIX.md).
- Other ARCs remain pending. Use an SDK-owned disposable project for live certification.
- ARC 02 component coverage now includes 13,721 files with provisional dispositions and five passing inventory tests. See [component inventory](reports/COMPONENT_INVENTORY.md).
- ARC 03 now includes five pinned references. OpenRigLogic is pinned to the 5.8 release branch. The remaining Epic candidates and complete authenticated inventory still need review.
- ARCs 04–07, 13 and 14 have an initial SDK scaffold: seven original workflow skills, a capability registry, and seven packages passing strict Antigravity CLI validation. Workflow execution and live mapping are pending.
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
