# Engine Version Compatibility & Skew Analysis

## Critical Finding (`5.8.4` vs `5.9.0`)

Inspection of `R001` (`UnrealEngine-release.zip`, `793,932,863` bytes, `261,318` archive entries) `Engine/Build/Build.version` established:
- **Archive `R001` Version:** `5.9.0` (`BranchName: "UE5"`, `IsPromotedBuild: 0`)
- **Installed Workstation Engine (`D:\UE_5.8`):** `5.8.4` (`BranchName: "++UE5+Release-5.8"`, `Changelist: 58902052`)

`check_engine_version_compatibility("5.8.4", "5.9.0")` in `crates/sdk-unreal-adapter/src/native_source.rs` explicitly flags `exact_match = false` and `major_minor_match = false` so APIs introduced in 5.9.0 are never assumed present in 5.8.4.

## Other Upstream Engine Targets Audited
- `R045` Project Jatra: Targets `EngineAssociation: "5.8"` (`MIT`).
- `R047` Learned Motion Matching UE5: Targets `EngineAssociation: "5.3"` (`UNLICENSED_QUARANTINED`).
- `R052` Unreal Motion: References UE `5.5` build paths (`UNLICENSED_QUARANTINED`).
