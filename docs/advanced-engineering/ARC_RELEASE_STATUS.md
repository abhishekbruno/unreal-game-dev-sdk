# Advanced Runtime release gates

Each completed ARC is published to the SDK's GitHub `main` branch after verification in an isolated review worktree. Prototype work stays local until its own gate passes.

| ARC | Current evidence | Release gate still open |
| --- | --- | --- |
| 01 Parallel simulation | Deterministic bounded workers, conflict-aware waves, cancellation, shared spatial reads and measured serial parity | Offline scope passed |
| 02 Native runtime | UE 5.8.4 commandlet actor readback and offline world-context checkpoint staging | PIE and standalone application through guarded lifecycle, physics and event paths |
| 03 Hardware intelligence | Measured host inventory and bounded sample-to-plan policy | Live collection and safe policy actuation across hardware and Unreal workloads |
| 04 GPU compute | RTX 2050 standalone dispatch, CPU parity and measured transfer/readback overhead | Suitable throughput-positive workload, native RDG binding, device-loss recovery |
| 05 Detailed creation | Bevelled dimensioned L1 housing with UV and material partitions | Native collision, LODs, production/hero evidence |
| 06 Rendering intelligence | Existing rendering profiles and offline PBR findings | Native capture/diagnostic fixtures for materials, lighting and visual defects |
| 07 World intelligence | Existing spatial, environmental event, persistence and navigation infrastructure | Integrated, native navigable world generation and environmental behavior |
| 08 Character optimization | Existing character and animation SDK coverage | Live distance-budget and visual/motion verification |
| 09 Optimization | Matched-profile comparison and retention/rollback proposals | Approved live baseline, application, recapture and rollback |
| 10 Quality | Objective geometry/material checks and existing QA infrastructure | Screenshot and native gameplay acceptance on the new fixtures |
| 11 Maintenance | Exported inventory findings and a review-only proposal flow | Native inventory acquisition and reversible repair verification |
| 12 Skills and bridge | Tested SDK registrations and a separate bridge discovery commit | Deployment and live identity-verified bridge round trip |
| 13 Certification | Independent editor and standalone GPU receipts | Full gameplay acceptance, restart, persistence and human review |
