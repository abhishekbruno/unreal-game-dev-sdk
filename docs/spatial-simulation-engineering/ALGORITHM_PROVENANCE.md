# Kernel algorithm provenance

| Source and disposition | Inspected paths or reference | Extracted principle and decision |
| --- | --- | --- |
| Random123, algorithm reference | `include/Random123/philox.h`, `tests/kat_vectors` | Published Philox4x32-10 arithmetic. Original Rust implementation verified against three factual known-answer vectors. |
| RecastNavigation, Unreal reference | `Detour/Source/DetourNavMeshQuery.cpp`, `DetourTileCache/Source/DetourTileCache.cpp`, `Tests/DetourCrowd/Tests_DetourPathCorridor.cpp` | Preserve partial and exhausted outcomes and validate against the relevant nav generation. |
| Parry and Rapier, algorithm references | `src/partitioning/bvh/bvh_queries.rs`, `src/pipeline/query_pipeline.rs` | Keep broad-phase candidate selection separate from exact predicates. A BVH can be evaluated if spatial extent or observed distribution warrants it. |
| Flecs and EnTT, architecture references | `src/stage.c`, `src/observable.c`, `src/addons/pipeline/pipeline.c`, `src/entt/signal/dispatcher.hpp` | Stage pending work and separate subscriber routing from state effects. |
| SPUD and redb, architecture references | `Source/SPUD/Private/SpudSubsystem.cpp`, `src/transactions.rs` | Separate identity, committed state and transactional publication. Reuse SDK checkpoint code. |
| UE Tasks and Mass, native references | Public Epic documentation | Keep dependency planning offline and let the native owning task system enforce engine lifetimes. |

The spatial cost model and serial fixture scheduler are SDK-owned. Multi-level grids, R*-trees, KD-trees, dynamic trees and SIMD scans were evaluated as alternatives using the earlier [domain analysis](SPATIAL_ALGORITHM_ANALYSIS.md). No third-party source was imported. [Hierarchical spatial hashing](https://cybertron.cg.tu-berlin.de/eitz/pdf/2007_hsh.pdf) · [Philox paper](https://thesalmons.org/john/random123/papers/random123sc11.pdf) · [UE Tasks](https://dev.epicgames.com/documentation/unreal-engine/tasks-systems-in-unreal-engine)
