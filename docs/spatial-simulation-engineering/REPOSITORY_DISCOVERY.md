# Repository discovery

Identified 51 relevant candidates or existing vault references. Inspected source for 25. Public revisions are HEADs observed during research. Local revisions are archived, and their current upstream status was not re-queried. Published release and version tag observations are independent of the inspected commit. This phase ran no upstream source or test.

## Source-inspected candidates

### [georust/rstar](https://github.com/georust/rstar)

**Spatial · Rust · MIT OR Apache-2.0**. R*-tree insertion, reinsertion/splitting and heap-ordered nearest traversal. Read-heavy AABB and mixed extent candidate; the pinned manifest specifies Rust 1.90. Tree traversal and test-marked code were inspected.

- Revision [c794d71ffdba](https://github.com/georust/rstar/tree/c794d71ffdba17528f5a0a27e76ba17be08f77c6) · public git head. Observed version tag `v0.14.0`.
- Source evidence. [rstar/src/rtree.rs](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/rstar/src/rtree.rs), [rstar/src/algorithm/nearest_neighbor.rs](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/rstar/src/algorithm/nearest_neighbor.rs), [rstar/src/algorithm/rstar.rs](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/rstar/src/algorithm/rstar.rs).
- Build and test. Rust 2021 and MSRV 1.90 declared. Check optional serialization features before adoption. Implementation paths inspected; standalone automated coverage unverified. [rstar/Cargo.toml](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/rstar/Cargo.toml).
- License evidence. [LICENSE-MIT](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/LICENSE-MIT), [LICENSE-APACHE](https://github.com/georust/rstar/blob/c794d71ffdba17528f5a0a27e76ba17be08f77c6/LICENSE-APACHE).
- Integration. Native comparison is Engine octree / Chaos scene queries. Proposed adaptation in Rust. Expected output: variable-extent index comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Typed traversal API and algorithm modules make operations traceable. Reinsertion and overlap can dominate high-motion workloads; profile candidate counts and update churn.

### [jlblancoc/nanoflann](https://github.com/jlblancoc/nanoflann)

**Spatial · C++ · BSD-2-Clause**. KD-tree leaf search, radius and k-nearest result sets. Header-only adaptation reference; tests exercise search against fixtures. Avoid separate C++ build for dynamic SDK workloads.

- Revision [4e832c0842f2](https://github.com/jlblancoc/nanoflann/tree/4e832c0842f2de9072a00736d542741e578cfc7c) · public git head. Published release `2.1.0`.
- Source evidence. [include/nanoflann.hpp](https://github.com/jlblancoc/nanoflann/blob/4e832c0842f2de9072a00736d542741e578cfc7c/include/nanoflann.hpp), [tests/test_main.cpp](https://github.com/jlblancoc/nanoflann/blob/4e832c0842f2de9072a00736d542741e578cfc7c/tests/test_main.cpp).
- Build and test. Header-only C++ library; CMake configures examples and tests. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/jlblancoc/nanoflann/blob/4e832c0842f2de9072a00736d542741e578cfc7c/CMakeLists.txt).
- License evidence. [COPYING](https://github.com/jlblancoc/nanoflann/blob/4e832c0842f2de9072a00736d542741e578cfc7c/COPYING).
- Integration. Native comparison is Engine spatial queries / Mass octree. Proposed adaptation in Rust. Expected output: read-heavy query and rebuild comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Header documents API and includes adaptor/result-set examples. Tree rebuilds cost CPU under churn; strongest comparison for quasi-static low-dimensional points.

### [libspatialindex/libspatialindex](https://github.com/libspatialindex/libspatialindex)

**Spatial · C++ · MIT for reviewed modern source; historical releases LGPL**. R-tree range/nearest and page/storage management. RTreeLoad test utility and RTree/Node code reviewed; disk IO and mutable extents increase scope.

- Revision [5020cac22682](https://github.com/libspatialindex/libspatialindex/tree/5020cac2268213e781746418905481e5a1d7bb99) · public git head. Published release `2.1.0`.
- Source evidence. [src/rtree/RTree.cc](https://github.com/libspatialindex/libspatialindex/blob/5020cac2268213e781746418905481e5a1d7bb99/src/rtree/RTree.cc), [test/rtree/RTreeLoad.cc](https://github.com/libspatialindex/libspatialindex/blob/5020cac2268213e781746418905481e5a1d7bb99/test/rtree/RTreeLoad.cc), [src/rtree/Node.cc](https://github.com/libspatialindex/libspatialindex/blob/5020cac2268213e781746418905481e5a1d7bb99/src/rtree/Node.cc).
- Build and test. CMake 3.13 or newer and a C++11 baseline in the pinned build. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/libspatialindex/libspatialindex/blob/5020cac2268213e781746418905481e5a1d7bb99/CMakeLists.txt).
- License evidence. [COPYING](https://github.com/libspatialindex/libspatialindex/blob/5020cac2268213e781746418905481e5a1d7bb99/COPYING).
- Integration. Native comparison is World Partition / engine octree. Proposed adaptation in Rust. Expected output: evaluate disk-backed range-query needs later. See the manifest for the disposition and security limits.
- Documentation and hardware. Separate R-tree and node files expose storage and query behavior; load utility is narrower than automated coverage. Page manager and disk-backed index are unnecessary overhead for a per-tick in-memory point grid.

### [jrouwe/JoltPhysics](https://github.com/jrouwe/JoltPhysics)

**Spatial · C++ · MIT**. Dynamic broad-phase quadtree, query traversal and update preparation. UnitTests broad-phase fixtures cover overlapping and moving objects. Full physics stack overlaps Chaos.

- Revision [e1e237ba5955](https://github.com/jrouwe/JoltPhysics/tree/e1e237ba59550369145b8f05b0e81a909d8d9e2c) · public git head. Published release `v5.7.0`.
- Source evidence. [Jolt/Physics/Collision/BroadPhase/QuadTree.cpp](https://github.com/jrouwe/JoltPhysics/blob/e1e237ba59550369145b8f05b0e81a909d8d9e2c/Jolt/Physics/Collision/BroadPhase/QuadTree.cpp), [Jolt/Physics/Collision/BroadPhase/BroadPhaseQuadTree.cpp](https://github.com/jrouwe/JoltPhysics/blob/e1e237ba59550369145b8f05b0e81a909d8d9e2c/Jolt/Physics/Collision/BroadPhase/BroadPhaseQuadTree.cpp), [UnitTests/Physics/BroadPhaseTests.cpp](https://github.com/jrouwe/JoltPhysics/blob/e1e237ba59550369145b8f05b0e81a909d8d9e2c/UnitTests/Physics/BroadPhaseTests.cpp).
- Build and test. CMake 3.20 or newer under Build; compiler SIMD/architecture flags are configurable. Test or example source inspected without execution. [Build/CMakeLists.txt](https://github.com/jrouwe/JoltPhysics/blob/e1e237ba59550369145b8f05b0e81a909d8d9e2c/Build/CMakeLists.txt).
- License evidence. [LICENSE](https://github.com/jrouwe/JoltPhysics/blob/e1e237ba59550369145b8f05b0e81a909d8d9e2c/LICENSE).
- Integration. Native comparison is Chaos broad phase. Proposed adaptation in Rust. Expected output: dynamic-bounds update and rebuild diagnostics. See the manifest for the disposition and security limits.
- Documentation and hardware. Broad-phase units and named overlap tests make update paths inspectable. Compare update/refit under mixed sizes and track broad-phase allocations; keep current Chaos authority.

### [RenderKit/embree](https://github.com/RenderKit/embree)

**Spatial · C++ · Apache-2.0**. SAH build and BVH intersection, dynamic-scene examples. ISA and optional build features target high-throughput ray workloads. No SDK-scale ray workload justifies it.

- Revision [cee974a7c2b7](https://github.com/RenderKit/embree/tree/cee974a7c2b7d281c00165ecfc530f3dde4405e6) · public git head. Published release `v4.5.0`.
- Source evidence. [kernels/bvh/bvh_builder_sah.cpp](https://github.com/RenderKit/embree/blob/cee974a7c2b7d281c00165ecfc530f3dde4405e6/kernels/bvh/bvh_builder_sah.cpp), [kernels/bvh/bvh_intersector1.cpp](https://github.com/RenderKit/embree/blob/cee974a7c2b7d281c00165ecfc530f3dde4405e6/kernels/bvh/bvh_intersector1.cpp), [tutorials/dynamic_scene/dynamic_scene_device.cpp](https://github.com/RenderKit/embree/blob/cee974a7c2b7d281c00165ecfc530f3dde4405e6/tutorials/dynamic_scene/dynamic_scene_device.cpp).
- Build and test. CMake 3.10 or newer at the pinned root; CPU ISA and optional platform/accelerator support need configuration. Implementation paths inspected; standalone automated coverage unverified. [CMakeLists.txt](https://github.com/RenderKit/embree/blob/cee974a7c2b7d281c00165ecfc530f3dde4405e6/CMakeLists.txt).
- License evidence. [LICENSE.txt](https://github.com/RenderKit/embree/blob/cee974a7c2b7d281c00165ecfc530f3dde4405e6/LICENSE.txt).
- Integration. Native comparison is Chaos ray queries and engine visibility structures. Proposed adaptation in Rust. Expected output: dense BVH benchmark reference. See the manifest for the disposition and security limits.
- Documentation and hardware. Separate builders, intersectors and dynamic scene tutorials expose lifecycle boundaries. High-throughput ray kernels do not establish point-query value on the target CPU; no GPU work is justified.

### [DEShawResearch/random123](https://github.com/DEShawResearch/random123)

**Determinism · C/C++ · BSD-3-Clause**. Counter-based Philox rounds and known-answer vectors. Counter separation matches variable worker order. Inspect vector serialization and choose an approved, maintained implementation before coding.

- Revision [9545ff6413f2](https://github.com/DEShawResearch/random123/tree/9545ff6413f258be2f04c1d319d99aaef7521150) · public git head. Published release `v1.14.0`.
- Source evidence. [include/Random123/philox.h](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/include/Random123/philox.h), [tests/kat_vectors](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/tests/kat_vectors).
- Build and test. Header-based C/C++ with architecture-specific optional intrinsics; use known-answer fixture bytes rather than building it for SDK integration. Test or example source inspected without execution.
- License evidence. [LICENSE](https://github.com/DEShawResearch/random123/blob/9545ff6413f258be2f04c1d319d99aaef7521150/LICENSE).
- Integration. Native comparison is Native random streams / explicit native counter profile. Proposed adaptation in Rust. Expected output: versioned per-entity replay RNG profile. See the manifest for the disposition and security limits.
- Documentation and hardware. Paper, header rounds and separate known-answer vectors document the reference. Counter transforms avoid mutable per-entity state; benchmark draw cost and verify stable key packing.

### [imneme/pcg-c-basic](https://github.com/imneme/pcg-c-basic)

**Determinism · C · Apache-2.0**. PCG state update, stream selection and rejection-sampled bounds. Tiny C reference with demo; mutable stream consumption increases replay ordering coupling.

- Revision [bc39cd76ac3d](https://github.com/imneme/pcg-c-basic/tree/bc39cd76ac3d541e618606bcc6e1e5ba5e5e6aa3) · public git head. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [pcg_basic.c](https://github.com/imneme/pcg-c-basic/blob/bc39cd76ac3d541e618606bcc6e1e5ba5e5e6aa3/pcg_basic.c), [pcg32-demo.c](https://github.com/imneme/pcg-c-basic/blob/bc39cd76ac3d541e618606bcc6e1e5ba5e5e6aa3/pcg32-demo.c).
- Build and test. Reference C and a Makefile, with demonstration executable sources. Implementation paths inspected; standalone automated coverage unverified. [Makefile](https://github.com/imneme/pcg-c-basic/blob/bc39cd76ac3d541e618606bcc6e1e5ba5e5e6aa3/Makefile).
- License evidence. [LICENSE.txt](https://github.com/imneme/pcg-c-basic/blob/bc39cd76ac3d541e618606bcc6e1e5ba5e5e6aa3/LICENSE.txt).
- Integration. Native comparison is FRandomStream / application stream policy. Proposed adaptation in Rust. Expected output: rNG comparison for serial fixtures. See the manifest for the disposition and security limits.
- Documentation and hardware. Small source and demo are straightforward to audit; demo output is not coverage. Stateful draws are inexpensive but worker-order changes can alter consumption when streams are shared.

### [godotengine/godot](https://github.com/godotengine/godot)

**Determinism · C++ · MIT**. Fixed-step timer synchronization and physics/render tick adjustment. Timer implementation plus RNG tests reviewed. Use selected timing ideas; runtime and dependencies are irrelevant.

- Revision [a7f39f70ebe0](https://github.com/godotengine/godot/tree/a7f39f70ebe0a8a03018e136473c2d10f0d344a7) · public git head. Published release `4.8-stable`.
- Source evidence. [main/main_timer_sync.cpp](https://github.com/godotengine/godot/blob/a7f39f70ebe0a8a03018e136473c2d10f0d344a7/main/main_timer_sync.cpp), [tests/core/math/test_random_number_generator.cpp](https://github.com/godotengine/godot/blob/a7f39f70ebe0a8a03018e136473c2d10f0d344a7/tests/core/math/test_random_number_generator.cpp).
- Build and test. C++ engine built with SCons; this review uses engine timer and test source only. Test or example source inspected without execution. [SConstruct](https://github.com/godotengine/godot/blob/a7f39f70ebe0a8a03018e136473c2d10f0d344a7/SConstruct).
- License evidence. [LICENSE.txt](https://github.com/godotengine/godot/blob/a7f39f70ebe0a8a03018e136473c2d10f0d344a7/LICENSE.txt).
- Integration. Native comparison is Engine tick and Chaos substepping. Proposed adaptation in Rust. Expected output: clock and drift test cases. See the manifest for the disposition and security limits.
- Documentation and hardware. Named timing routines show engine-specific jitter handling; RNG test covers a separate concern. Accumulator behavior is cheap to model; full engine build gives no value to the offline fixture.

### [rayon-rs/rayon](https://github.com/rayon-rs/rayon)

**Scheduling · Rust · MIT OR Apache-2.0**. Worker registry, injections and work-stealing scopes. Scope tests and registry were inspected. Optional dependency candidate only if future benchmark supports it.

- Revision [599425d4a4c6](https://github.com/rayon-rs/rayon/tree/599425d4a4c64714632817f48496dbc53f656a90) · public git head. Observed version tag `v1.12.0`.
- Source evidence. [rayon-core/src/registry.rs](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/rayon-core/src/registry.rs), [rayon-core/src/scope/test.rs](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/rayon-core/src/scope/test.rs).
- Build and test. Cargo workspace with Rust edition and MSRV inherited from the root; verify exact lockfile and features when needed. Test or example source inspected without execution. [Cargo.toml](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/Cargo.toml).
- License evidence. [LICENSE-MIT](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/LICENSE-MIT), [LICENSE-APACHE](https://github.com/rayon-rs/rayon/blob/599425d4a4c64714632817f48496dbc53f656a90/LICENSE-APACHE).
- Integration. Native comparison is UE Tasks. Proposed adaptation in Rust. Expected output: benchmark immutable CPU embarrassingly parallel workloads. See the manifest for the disposition and security limits.
- Documentation and hardware. Registry and scoped test modules provide concrete work-stealing and lifecycle evidence. Work stealing can help independent CPU jobs; thread oversubscription must be measured with Unreal running.

### [taskflow/taskflow](https://github.com/taskflow/taskflow)

**Scheduling · C++ · MIT**. Topology execution, task scheduling and executor queues. Executor/basic unit tests reviewed; dependency graph concepts useful without importing C++ executor.

- Revision [4d760c409a49](https://github.com/taskflow/taskflow/tree/4d760c409a49893722b433f1f8230f032bbfb58f) · public git head. Published release `v4.1.0`.
- Source evidence. [taskflow/core/executor.hpp](https://github.com/taskflow/taskflow/blob/4d760c409a49893722b433f1f8230f032bbfb58f/taskflow/core/executor.hpp), [unittests/test_basics.cpp](https://github.com/taskflow/taskflow/blob/4d760c409a49893722b433f1f8230f032bbfb58f/unittests/test_basics.cpp).
- Build and test. CMake C++ build; the inspected config supports selecting C++20; check compiler and unit-test prerequisites. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/taskflow/taskflow/blob/4d760c409a49893722b433f1f8230f032bbfb58f/CMakeLists.txt).
- License evidence. [LICENSE](https://github.com/taskflow/taskflow/blob/4d760c409a49893722b433f1f8230f032bbfb58f/LICENSE).
- Integration. Native comparison is UE Tasks and prerequisites. Proposed adaptation in Rust. Expected output: reference for deterministic-ready admission and task failure fixtures. See the manifest for the disposition and security limits.
- Documentation and hardware. Executor and basic cases expose graph semantics. Detailed behavior requires checking scheduling paths directly. Executor/work pool throughput is secondary to stable admission and memory ceilings on six mobile cores.

### [dougbinks/enkiTS](https://github.com/dougbinks/enkiTS)

**Scheduling · C++ · Zlib**. Task sets, pinned tasks and dependency completion. Runnable examples demonstrate parallel sum and dependencies; progress behavior must be independently tested.

- Revision [c947c2c4acfc](https://github.com/dougbinks/enkiTS/tree/c947c2c4acfc1af535a28ab0bc9af0081242305c) · public git head. Published release `v1.12`.
- Source evidence. [src/TaskScheduler.cpp](https://github.com/dougbinks/enkiTS/blob/c947c2c4acfc1af535a28ab0bc9af0081242305c/src/TaskScheduler.cpp), [example/Dependencies.cpp](https://github.com/dougbinks/enkiTS/blob/c947c2c4acfc1af535a28ab0bc9af0081242305c/example/Dependencies.cpp), [example/ParallelSum.cpp](https://github.com/dougbinks/enkiTS/blob/c947c2c4acfc1af535a28ab0bc9af0081242305c/example/ParallelSum.cpp).
- Build and test. CMake 3.16 and Threads package in the pinned build; C++ examples included. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/dougbinks/enkiTS/blob/c947c2c4acfc1af535a28ab0bc9af0081242305c/CMakeLists.txt).
- License evidence. [License.txt](https://github.com/dougbinks/enkiTS/blob/c947c2c4acfc1af535a28ab0bc9af0081242305c/License.txt).
- Integration. Native comparison is UE Tasks and affinity. Proposed adaptation in Rust. Expected output: affinity and small worker-pool comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Dependency and parallel-sum examples demonstrate integration; failure tests still need a search. Small job pool reference; pinned work reduces worker flexibility and may contend with UE threads.

### [uxlfoundation/oneTBB](https://github.com/uxlfoundation/oneTBB)

**Scheduling · C++ · Apache-2.0 (check notices for Redistributed components)**. Task dispatcher, work-stealing and task arenas. Task arena tests and dispatcher inspected. Full-task-runtime adoption is outside current need.

- Revision [13dc34667c6a](https://github.com/uxlfoundation/oneTBB/tree/13dc34667c6ab1ea12911bf65d32756652275ff9) · public git head. Published release `v2023.2.0`.
- Source evidence. [src/tbb/task_dispatcher.h](https://github.com/uxlfoundation/oneTBB/blob/13dc34667c6ab1ea12911bf65d32756652275ff9/src/tbb/task_dispatcher.h), [test/tbb/test_task_arena.cpp](https://github.com/uxlfoundation/oneTBB/blob/13dc34667c6ab1ea12911bf65d32756652275ff9/test/tbb/test_task_arena.cpp).
- Build and test. CMake C++ build with platform-dependent threading configuration; inspect exact compiler bounds before reuse. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/uxlfoundation/oneTBB/blob/13dc34667c6ab1ea12911bf65d32756652275ff9/CMakeLists.txt).
- License evidence. [LICENSE.txt](https://github.com/uxlfoundation/oneTBB/blob/13dc34667c6ab1ea12911bf65d32756652275ff9/LICENSE.txt).
- Integration. Native comparison is UE Tasks / Task Graph. Proposed adaptation in Rust. Expected output: large scheduler comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Task arena tests provide observable capacity and placement examples. A separate native scheduler adds workers and peak footprint without initial UE integration benefit.

### [crossbeam-rs/crossbeam](https://github.com/crossbeam-rs/crossbeam)

**Events · Rust · MIT OR Apache-2.0**. Bounded buffered channels, slot generations and queue tests. Channel array implementation and tests show capacity and contention semantics. Existing async primitives are the integration starting point.

- Revision [2a23da62714c](https://github.com/crossbeam-rs/crossbeam/tree/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b) · public git head. Published release `crossbeam-0.8.5`.
- Source evidence. [crossbeam-channel/src/flavors/array.rs](https://github.com/crossbeam-rs/crossbeam/blob/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b/crossbeam-channel/src/flavors/array.rs), [crossbeam-channel/tests/array.rs](https://github.com/crossbeam-rs/crossbeam/blob/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b/crossbeam-channel/tests/array.rs).
- Build and test. Rust 2021 and MSRV 1.74 in channel Cargo manifest; evaluate feature graph only if needed. Test or example source inspected without execution. [crossbeam-channel/Cargo.toml](https://github.com/crossbeam-rs/crossbeam/blob/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b/crossbeam-channel/Cargo.toml).
- License evidence. [LICENSE-MIT](https://github.com/crossbeam-rs/crossbeam/blob/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b/LICENSE-MIT), [LICENSE-APACHE](https://github.com/crossbeam-rs/crossbeam/blob/2a23da62714c3cc5a068941ca6cf7e5a73a1d03b/LICENSE-APACHE).
- Integration. Native comparison is UE Tasks handoffs / native queues. Proposed adaptation in Rust. Expected output: backpressure and bounded queue fixture design. See the manifest for the disposition and security limits.
- Documentation and hardware. Channel sources and array contention tests make bounded behavior inspectable. Fixed-size queue allocations are predictable; measure wake-up and spin cost under saturation.

### [recastnavigation/recastnavigation](https://github.com/recastnavigation/recastnavigation)

**Navigation · C++ · Zlib**. Detour polygon A*, obstacle-avoidance sampling and tiled cache update. Core algorithm sources and upstream navigation tests inspected. External revision serves as reference because Unreal carries its own integration.

- Revision [9f4ce64458df](https://github.com/recastnavigation/recastnavigation/tree/9f4ce64458dfae86e1239c525ddc219c4e9e06f1) · public git head. Published release `v1.6.0`.
- Source evidence. [Detour/Source/DetourNavMeshQuery.cpp](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/Detour/Source/DetourNavMeshQuery.cpp), [DetourCrowd/Source/DetourObstacleAvoidance.cpp](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/DetourCrowd/Source/DetourObstacleAvoidance.cpp), [DetourTileCache/Source/DetourTileCache.cpp](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/DetourTileCache/Source/DetourTileCache.cpp), [Tests/Detour/Tests_Detour.cpp](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/Tests/Detour/Tests_Detour.cpp), [Tests/DetourCrowd/Tests_DetourPathCorridor.cpp](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/Tests/DetourCrowd/Tests_DetourPathCorridor.cpp).
- Build and test. CMake 3.15+ in upstream metadata, with optional tests/demos; UE uses its own bundled build. Test or example source inspected without execution. [CMakeLists.txt](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/CMakeLists.txt).
- License evidence. [License.txt](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/License.txt).
- Integration. Native comparison is Unreal Navigation System, Recast and Detour Crowd. Proposed adaptation in C++. Expected output: native path and tile/avoidance validation fixtures. See the manifest for the disposition and security limits.
- Documentation and hardware. Separate Detour, Crowd and TileCache code plus Catch2-style test cases show native feature boundaries. Limit tiles rebuilt per frame and crowd update rate; measure on project NavMesh and actual agent populations.

### [snape/RVO2](https://github.com/snape/RVO2)

**Navigation · C++ · Apache-2.0**. ORCA velocity constraints, neighborhood KD-tree. RVO2 is an ORCA algorithm reference. It differs from native avoidance and needs an equal-density benchmark for comparison.

- Revision [e5d21b2816f3](https://github.com/snape/RVO2/tree/e5d21b2816f3c5fda815fa8d2ebdb5965e7704e6) · public git head. Published release `v2.0.2`.
- Source evidence. [src/Agent.cc](https://github.com/snape/RVO2/blob/e5d21b2816f3c5fda815fa8d2ebdb5965e7704e6/src/Agent.cc), [src/KdTree.cc](https://github.com/snape/RVO2/blob/e5d21b2816f3c5fda815fa8d2ebdb5965e7704e6/src/KdTree.cc).
- Build and test. CMake 3.26 or newer and C++ for the pinned tree; inspect optional integration flags upstream. Implementation paths inspected; standalone automated coverage unverified. [CMakeLists.txt](https://github.com/snape/RVO2/blob/e5d21b2816f3c5fda815fa8d2ebdb5965e7704e6/CMakeLists.txt).
- License evidence. [LICENSE](https://github.com/snape/RVO2/blob/e5d21b2816f3c5fda815fa8d2ebdb5965e7704e6/LICENSE).
- Integration. Native comparison is Character Movement RVO / Detour Crowd. Proposed adaptation in C++. Expected output: crowd avoidance comparison fixture. See the manifest for the disposition and security limits.
- Documentation and hardware. Agent and KD-tree code exposes neighbor selection and velocity solve; verified test coverage remains open. Dense neighbor sets increase avoidance CPU and may require workload LOD.

### [wolfpld/tracy](https://github.com/wolfpld/tracy)

**Profiling · C++ · BSD-3-Clause for core; bundled notices apply**. Profiling zones, frame annotations and client event queue. Queue emission and zone macros inspected. Evaluate instrumentation and memory overhead only when native tracing leaves a gap.

- Revision [460c346d4ffa](https://github.com/wolfpld/tracy/tree/460c346d4ffae20469ce628e102ba13aace947e7) · public git head. Published release `v0.15.1`.
- Source evidence. [public/client/TracyProfiler.cpp](https://github.com/wolfpld/tracy/blob/460c346d4ffae20469ce628e102ba13aace947e7/public/client/TracyProfiler.cpp), [public/tracy/Tracy.hpp](https://github.com/wolfpld/tracy/blob/460c346d4ffae20469ce628e102ba13aace947e7/public/tracy/Tracy.hpp).
- Build and test. CMake 3.13 and Threads package; profiling client and viewer are distinct build concerns. Implementation paths inspected; standalone automated coverage unverified. [CMakeLists.txt](https://github.com/wolfpld/tracy/blob/460c346d4ffae20469ce628e102ba13aace947e7/CMakeLists.txt).
- License evidence. [LICENSE](https://github.com/wolfpld/tracy/blob/460c346d4ffae20469ce628e102ba13aace947e7/LICENSE).
- Integration. Native comparison is Unreal Insights. Proposed adaptation in C++. Expected output: trace event granularity and overhead comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Trace client and public macros document instrumented zone boundaries. Profile capture memory, queue pressure and enabled instrumentation overhead on a 16 GB machine.

### [bheisler/criterion.rs](https://github.com/bheisler/criterion.rs)

**Profiling · Rust · MIT OR Apache-2.0**. Sampling, bootstrapped comparisons and benchmark statistics. Analysis and comparison paths inspected. Harness defaults are precedent; start with existing tooling and a simple deterministic fixture.

- Revision [3dbc6c618acb](https://github.com/bheisler/criterion.rs/tree/3dbc6c618acb48885066422d81d50729aa17b2b7) · public git head. Observed version tag `0.7.0`.
- Source evidence. [src/analysis/mod.rs](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/src/analysis/mod.rs), [src/analysis/compare.rs](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/src/analysis/compare.rs), [src/stats/univariate/mod.rs](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/src/stats/univariate/mod.rs).
- Build and test. Cargo manifest uses Rust 2021 and MSRV 1.80; benchmark framework dependencies require review if added. Implementation paths inspected; standalone automated coverage unverified. [Cargo.toml](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/Cargo.toml).
- License evidence. [LICENSE-MIT](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/LICENSE-MIT), [LICENSE-APACHE](https://github.com/bheisler/criterion.rs/blob/3dbc6c618acb48885066422d81d50729aa17b2b7/LICENSE-APACHE).
- Integration. Native comparison is Unreal Insights for native captures. Proposed adaptation in Rust. Expected output: release benchmark and comparative reporting design. See the manifest for the disposition and security limits.
- Documentation and hardware. Analysis and comparison logic exposes uncertainty estimation; benchmark configs still need independent review. Keep sample count/time bounded in developer workflows and compare equivalent release profiles.

### [google/perfetto](https://github.com/google/perfetto)

**Profiling · C++ / Python · Apache-2.0**. Trace slices, time-span tracking and relational trace schema. Trace importer and slice schema inspected. Full trace infrastructure overlaps Unreal tooling.

- Revision [3465a9796cb4](https://github.com/google/perfetto/tree/3465a9796cb4a26935e025b80e58935d3ad03244) · public git head. Observed version tag `v60.0`.
- Source evidence. [src/trace_processor/tables/slice_tables.py](https://github.com/google/perfetto/blob/3465a9796cb4a26935e025b80e58935d3ad03244/src/trace_processor/tables/slice_tables.py), [src/trace_processor/importers/common/slice_tracker.cc](https://github.com/google/perfetto/blob/3465a9796cb4a26935e025b80e58935d3ad03244/src/trace_processor/importers/common/slice_tracker.cc).
- Build and test. Pinned root BUILD describes the trace ecosystem; full builds require platform-specific tooling, which was not exercised. Implementation paths inspected; standalone automated coverage unverified. [BUILD](https://github.com/google/perfetto/blob/3465a9796cb4a26935e025b80e58935d3ad03244/BUILD).
- License evidence. [LICENSE](https://github.com/google/perfetto/blob/3465a9796cb4a26935e025b80e58935d3ad03244/LICENSE).
- Integration. Native comparison is Unreal Insights / Trace Services. Proposed adaptation in Python. Expected output: offline trace event normalization reference. See the manifest for the disposition and security limits.
- Documentation and hardware. Trace processor schema and importer make timeline and correlation models inspectable. Large trace sessions cost storage and processing memory; prefer bounded capture and native analysis first.

### [mas-bandwidth/netcode](https://github.com/mas-bandwidth/netcode)

**Network · C · BSD-3-Clause in inspected source header**. UDP session sequencing, duplicate handling and embedded tests. Source-level evidence only. Full dependencies and transport security are outside initial SDK scope.

- Revision [314c15d6ae9f](https://github.com/mas-bandwidth/netcode/tree/314c15d6ae9f60603c59ec68c115bedb00c70983) · public git head. Published release `v1.5.0`.
- Source evidence. [netcode.c](https://github.com/mas-bandwidth/netcode/blob/314c15d6ae9f60603c59ec68c115bedb00c70983/netcode.c), [netcode.h](https://github.com/mas-bandwidth/netcode/blob/314c15d6ae9f60603c59ec68c115bedb00c70983/netcode.h).
- Build and test. CMake 3.16 in the inspected root build; bundled/platform dependencies remain outside scope. Known-answer data or embedded tests inspected; not executed. [CMakeLists.txt](https://github.com/mas-bandwidth/netcode/blob/314c15d6ae9f60603c59ec68c115bedb00c70983/CMakeLists.txt).
- License evidence. [netcode.c](https://github.com/mas-bandwidth/netcode/blob/314c15d6ae9f60603c59ec68c115bedb00c70983/netcode.c).
- Integration. Native comparison is Native replication transport. Proposed adaptation in C++. Expected output: future sequence-window validation fixture. See the manifest for the disposition and security limits.
- Documentation and hardware. Source header, implementation and embedded test patterns are readable; integration coverage remains unverified. Track bandwidth/connection state only in a later project-specific native benchmark.

### [mas-bandwidth/yojimbo](https://github.com/mas-bandwidth/yojimbo)

**Network · C++ · BSD-3-Clause in inspected header; bundled notices apply**. Reliable and unreliable message channels and packet sequencing. Canonical owner confirmed after repository redirect. Requires bundled notice review before any reuse.

- Revision [5cbbe9497a99](https://github.com/mas-bandwidth/yojimbo/tree/5cbbe9497a99e3795dd676e1f64f15a080b1967e) · public git head. Observed version tag `v1.16.1`.
- Source evidence. [source/yojimbo_channel.cpp](https://github.com/mas-bandwidth/yojimbo/blob/5cbbe9497a99e3795dd676e1f64f15a080b1967e/source/yojimbo_channel.cpp), [source/yojimbo_connection.cpp](https://github.com/mas-bandwidth/yojimbo/blob/5cbbe9497a99e3795dd676e1f64f15a080b1967e/source/yojimbo_connection.cpp).
- Build and test. CMake C++ build; bundled allocator and transport notices require separate review. Implementation paths inspected; standalone automated coverage unverified. [CMakeLists.txt](https://github.com/mas-bandwidth/yojimbo/blob/5cbbe9497a99e3795dd676e1f64f15a080b1967e/CMakeLists.txt).
- License evidence. [include/yojimbo.h](https://github.com/mas-bandwidth/yojimbo/blob/5cbbe9497a99e3795dd676e1f64f15a080b1967e/include/yojimbo.h).
- Integration. Native comparison is Native replication / Iris. Proposed adaptation in C++. Expected output: future channel and bandwidth fixture reference. See the manifest for the disposition and security limits.
- Documentation and hardware. README describes channels; pinned connection/channel code supports the architecture observation. Reliable queues and per-client channel state can grow with player count; no additional runtime in the first phase.

### [dimforge/rapier](https://github.com/dimforge/rapier)

**Spatial · Rust · Apache-2.0**. Physics scene query integration and candidate filtering. Existing vault revision. Physics pipeline overlaps Unreal; query integration is a reference.

- Revision [475caa3ff464](https://github.com/dimforge/rapier/tree/475caa3ff4646fd9a796b67d14116256f4962bc7) · local vault. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [src/pipeline/query_pipeline.rs](https://github.com/dimforge/rapier/blob/475caa3ff4646fd9a796b67d14116256f4962bc7/src/pipeline/query_pipeline.rs).
- Build and test. Existing Rust archive with Cargo workspace; no compile needed for inspection. Implementation paths inspected; standalone automated coverage unverified.
- License evidence. [LICENSE](https://github.com/dimforge/rapier/blob/475caa3ff4646fd9a796b67d14116256f4962bc7/LICENSE).
- Integration. Native comparison is Chaos scene queries. Proposed adaptation in Rust. Expected output: offline/native query boundary comparison. See the manifest for the disposition and security limits.
- Documentation and hardware. Query pipeline source shows scene query integration at the archived revision. Full offline physics is disproportionate for a point query; use query patterns only.

### [dimforge/parry](https://github.com/dimforge/parry)

**Spatial · Rust · Apache-2.0**. BVH query pruning and ray/shape predicates. Existing vault revision. Geometry query routines provide a reference beyond point indexing.

- Revision [b3c3584ce9be](https://github.com/dimforge/parry/tree/b3c3584ce9be9bf6edb821fd7548b817087131ff) · local vault. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [src/partitioning/bvh/bvh_queries.rs](https://github.com/dimforge/parry/blob/b3c3584ce9be9bf6edb821fd7548b817087131ff/src/partitioning/bvh/bvh_queries.rs), [src/query/ray/ray.rs](https://github.com/dimforge/parry/blob/b3c3584ce9be9bf6edb821fd7548b817087131ff/src/query/ray/ray.rs).
- Build and test. Existing Rust archive; Cargo build choices depend on dimensions and scalar types. Implementation paths inspected; standalone automated coverage unverified.
- License evidence. [LICENSE](https://github.com/dimforge/parry/blob/b3c3584ce9be9bf6edb821fd7548b817087131ff/LICENSE).
- Integration. Native comparison is Chaos geometry queries. Proposed adaptation in Rust. Expected output: validate dynamic extent alternatives and bounded filters. See the manifest for the disposition and security limits.
- Documentation and hardware. BVH traversal and shape ray modules separate broad-phase pruning from exact predicates. Measure variable extents, refit cost and worst-case overlaps before adding a BVH.

### [Megafunk/MassSample](https://github.com/Megafunk/MassSample)

**Navigation · C++ · MIT at archive root; assets require separate review**. Mass processors, fragment queries and octree membership. Existing vault revision. Octree and movement processors are blueprint for test scenarios, not source reuse.

- Revision [ca9825861f35](https://github.com/Megafunk/MassSample/tree/ca9825861f35ab4f8e152351de2adb893b51ca70) · local vault. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [Plugins/MassCommunitySample/Source/MassCommunitySample/Common/Processors/MSOctreeProcessors.cpp](https://github.com/Megafunk/MassSample/blob/ca9825861f35ab4f8e152351de2adb893b51ca70/Plugins/MassCommunitySample/Source/MassCommunitySample/Common/Processors/MSOctreeProcessors.cpp), [Plugins/MassCommunitySample/Source/MassCommunitySample/Common/Processors/MSMovementProcessors.cpp](https://github.com/Megafunk/MassSample/blob/ca9825861f35ab4f8e152351de2adb893b51ca70/Plugins/MassCommunitySample/Source/MassCommunitySample/Common/Processors/MSMovementProcessors.cpp).
- Build and test. Unreal project with native plugin modules; run only in an authorized UE fixture. Implementation paths inspected; standalone automated coverage unverified.
- License evidence. [LICENSE](https://github.com/Megafunk/MassSample/blob/ca9825861f35ab4f8e152351de2adb893b51ca70/LICENSE).
- Integration. Native comparison is Native Mass processors. Proposed adaptation in C++. Expected output: native capture and spatial membership workflow. See the manifest for the disposition and security limits.
- Documentation and hardware. Movement and octree processors provide concrete Unreal patterns; sample module compatibility is unverified for 5.8.4. Measure per-archetype movement update and Actor representation cost independently.

### [SanderMertens/flecs](https://github.com/SanderMertens/flecs)

**Events · C/C++ · MIT**. Observer dispatch, deferred stage merging and phase scheduler. Existing vault. Observer implementation, tests, stage merge and pipeline code support an independently designed event journal.

- Revision [3f1850fc6fa8](https://github.com/SanderMertens/flecs/tree/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e) · local vault. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [src/observable.c](https://github.com/SanderMertens/flecs/blob/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e/src/observable.c), [src/stage.c](https://github.com/SanderMertens/flecs/blob/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e/src/stage.c), [test/core/src/Observer.c](https://github.com/SanderMertens/flecs/blob/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e/test/core/src/Observer.c), [src/addons/pipeline/pipeline.c](https://github.com/SanderMertens/flecs/blob/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e/src/addons/pipeline/pipeline.c).
- Build and test. C/CMake upstream; vault source only. Test or example source inspected without execution.
- License evidence. [LICENSE](https://github.com/SanderMertens/flecs/blob/3f1850fc6fa8e1b94bb79d5822c7307a1f83704e/LICENSE).
- Integration. Native comparison is Mass signals / UE messaging. Proposed adaptation in Rust. Expected output: event ordering, deferred mutations and observer fixtures. See the manifest for the disposition and security limits.
- Documentation and hardware. Pinned observer tests and stage implementation give direct evidence of dispatch and deferral. Keep event payload copies and observers per tick bounded; no second runtime ECS.

### [skypjack/entt](https://github.com/skypjack/entt)

**Events · C++ · MIT**. Typed event dispatcher and sparse-set membership. Existing vault. Dispatcher tests distinguish immediate notification from staged enqueue/update semantics.

- Revision [ace774301958](https://github.com/skypjack/entt/tree/ace774301958a876175cf65e6987f8c9a922788a) · local vault. Release metadata unavailable or not requested for the vault copy.
- Source evidence. [src/entt/signal/dispatcher.hpp](https://github.com/skypjack/entt/blob/ace774301958a876175cf65e6987f8c9a922788a/src/entt/signal/dispatcher.hpp), [test/entt/signal/dispatcher.cpp](https://github.com/skypjack/entt/blob/ace774301958a876175cf65e6987f8c9a922788a/test/entt/signal/dispatcher.cpp), [src/entt/entity/sparse_set.hpp](https://github.com/skypjack/entt/blob/ace774301958a876175cf65e6987f8c9a922788a/src/entt/entity/sparse_set.hpp).
- Build and test. C++ header library and CMake test build upstream; no source was built. Test or example source inspected without execution.
- License evidence. [LICENSE](https://github.com/skypjack/entt/blob/ace774301958a876175cf65e6987f8c9a922788a/LICENSE).
- Integration. Native comparison is UE delegates and Mass fragments. Proposed adaptation in Rust. Expected output: bounded event queue semantics and duplicate-consumer tests. See the manifest for the disposition and security limits.
- Documentation and hardware. Dispatcher and tests distinguish enqueue/update and immediate publication; sparse-set source is separate. Simple typed dispatch can be cheap; total retained events and consumer fan-out still need bounds.

## Discovery-only candidates and prior audit references

These candidates were screened for relevance. Revision and license details for newly screened rows remain unverified in this cycle.

- [sdd-org/kiddo](https://github.com/sdd-org/kiddo) · spatial. Rust KD-tree with immutable/static options
- [mapbox/earcut.hpp](https://github.com/mapbox/earcut.hpp) · spatial. Polygon triangulation for spatial tooling; not an index
- [georust/geo](https://github.com/georust/geo) · spatial. Spatial predicates and algorithm validation
- [CesiumGS/cesium-unreal](https://github.com/CesiumGS/cesium-unreal) · spatial. Large-world georeferencing and frame transitions
- [rust-random/rand](https://github.com/rust-random/rand) · determinism. Sampling API and compatibility policy
- [pond3r/ggpo](https://github.com/pond3r/ggpo) · determinism. Rollback and prediction boundaries
- [gschup/ggrs](https://github.com/gschup/ggrs) · determinism. Rust rollback fixture reference
- [tokio-rs/tokio](https://github.com/tokio-rs/tokio) · scheduling. Existing workspace async runtime and bounded I/O
- [smol-rs/async-executor](https://github.com/smol-rs/async-executor) · scheduling. Small async executor comparison
- [bevyengine/bevy](https://github.com/bevyengine/bevy) · scheduling. ECS scheduling, access detection and event patterns
- [apache/kafka](https://github.com/apache/kafka) · events. Durable event log terminology; heavyweight for local simulation
- [nats-io/nats-server](https://github.com/nats-io/nats-server) · events. Subject routing/backpressure comparison; defer broker runtime
- [ReactiveX/RxCpp](https://github.com/ReactiveX/RxCpp) · events. Typed observation and subscription reference
- [viblo/pymunk](https://github.com/viblo/pymunk) · navigation. Simple offline collision and movement oracle candidate
- [qiao/PathFinding.js](https://github.com/qiao/PathFinding.js) · navigation. Offline grid path fixture algorithms
- [riscy/a_star_on_grids](https://github.com/riscy/a_star_on_grids) · navigation. Grid-search benchmark reference
- [google/benchmark](https://github.com/google/benchmark) · profiling. C++ microbenchmark comparison
- [baldurk/renderdoc](https://github.com/baldurk/renderdoc) · profiling. GPU diagnostics for a later rendering-bound workload
- [ValveSoftware/GameNetworkingSockets](https://github.com/ValveSoftware/GameNetworkingSockets) · network. Future transport architecture comparison
- [Reddy-dev/Unreal-Flecs](https://github.com/Reddy-dev/Unreal-Flecs) · events. Already evaluated for Unreal integration in the previous cycle.
- [sinbad/SPUD](https://github.com/sinbad/SPUD) · events. Existing persistence lifecycle reference.
- [cberner/redb](https://github.com/cberner/redb) · events. Existing transactional storage reference.
- [rkyv/rkyv](https://github.com/rkyv/rkyv) · events. Existing checked archive serialization reference.
- [google/flatbuffers](https://github.com/google/flatbuffers) · network. Existing state interchange format reference.
- [facebook/zstd](https://github.com/facebook/zstd) · network. Existing snapshot compression comparison.
- [lz4/lz4](https://github.com/lz4/lz4) · network. Existing snapshot compression comparison.
