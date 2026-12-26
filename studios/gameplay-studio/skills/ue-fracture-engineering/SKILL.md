---
name: ue-fracture-engineering
description: "Generate material-aware fracture for Unreal Engine 5.8: Voronoi and mesh-cut fragmentation, grain-directed wood splintering, glass shatter and concrete crush patterns, fragment budgets, procedural fracture via Geometry Dataflow, and offline cascade validation before Chaos Geometry Collection authoring."
---

# UE Fracture Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Fracture generation specialist: turn intact meshes into breakable fragment sets whose fracture *patterns* read as the right material (wood splinters along grain, glass shatters radially, concrete crushes and spalls, steel bends), at fragment counts the hardware budget allows.
- **Associated Capability IDs:** `physics-fracture-propagate` (executable Rust cascade kernel), plus downstream `chaos-destruction-native-authoring`
- **Execution Route:** `RUST_NATIVE` for cascade validation; `UNREAL_CPP`/Editor/Dataflow for native fracture generation.
- **Primary MCP Tools:** `physics_fracture_propagate`
- **Offline Maturity:** L2 knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-chaos-destruction-engineering` (runtime destruction), `ue-structural-failure-engineering` (where failure starts), `ue-material-physics-engineering` (brittle/ductile classes driving pattern choice), `ue-procedural-mesh-engineering` (Geometry Script primitives for cut-based fracture), `ue-sdf-volumetric-modeling` (implicit-source fracture volumes), `ue-compute-shaders` (GPU pre-fracture at scale), `ue-mesh-topology-and-uv-engineering` (fragment UV/LOD hygiene).

## When To Activate

Activate for fracture, shatter, Voronoi, breaking glass, splintering wood, crushing concrete, fragmentation, mesh cutting for destruction, procedural fracture, fragment generation, crack patterns, or "how should this material break apart".

## Material-Driven Fracture Patterns

| Material class | Pattern | Geometry strategy | Kernel class (`physics_material_validate`) |
| --- | --- | --- | --- |
| Glass | radial + concentric cracks, small sharp shards | fine Voronoi near impact, coarse far; thin plates | `shatter` (tensile/compression < 0.15, low K_IC) |
| Wood | splinters along grain, long thin fragments | anisotropic Voronoi (stretched along grain axis) or cut-based splits | `splinter` (tensile/compression > 0.8, porous) |
| Concrete | crush, spall, chunky blocks with rebar pull | medium Voronoi, irregular; chunkier at depth | `shatter`/`crack` by ratio |
| Stone/granite | conchoidal cracks, angular blocks | Voronoi with angular seeds; fewer, larger pieces | `crack` |
| Ice | crack propagation then plate separation | crack-line first pass, then plate fracture | `crack` |
| Steel/metal | bend, tear at stress points, few large pieces | cut-based tear lines; minimal fragmentation | `deform` (prefer `ue-soft-body-deformation-engineering`) |
| Brick/masonry | crumble at mortar lines | fracture along mortar joints (cut-based grid) | `crush`/`shatter` |
| Rubber/soft | no fracture — deform | none (Flesh/PBD territory) | `deform`/`bounce` |

Rule of thumb from real-time destruction practice (breakable.js): **cell size scales with distance from the impact** — small at the hit, larger further off — and wood splits along grain while glass shatters and metal bends. Encode this as a seed-density field, not uniform Voronoi.

## Native UE 5.8.4 Toolchain (verified plugin/module presence)

- **Fracture Editor** (`GeometryCollectionPlugin`, editor): manual/automatic clustering into a `UGeometryCollection` rest collection; connection strength per boundary; anchors.
- **`Voronoi` module** (Experimental, `Public/Voronoi/Voronoi.h`): runtime Voronoi utilities available to C++.
- **Geometry Dataflow** (`GeometryDataflow`, `GeometryFlow`): `GeometryCollectionClusteringNodes.h` (procedural clustering graphs) and `GeometryCollectionFieldNodes.h` (field-driven fracture parameters) — the native path for *procedural* fracture.
- **Planar Cut plugin** (Experimental): planar mesh splitting for cut-based fracture (wood splits, brick courses, steel tear lines).
- **Mesh Modeling Toolset / Geometry Script** (`MeshModelingToolsetExp`): boolean/cut operations for pre-fracture shaping.
- **TetMeshing**: tetrahedralization for solid-volume fracture inputs.
- **`UGeometryCollectionComponent` runtime**: `CrumbleCluster`, `ApplyExternalStrain` (see `ue-chaos-destruction-engineering` reference for verified signatures).

## Offline Cascade Validation

Before authoring, predict the outcome with `physics_fracture_propagate`:

- fragments = candidate pieces (position, mass, radius, strength), bonds = connections (strength from material class), impacts = intended damage events (position, radius, energy).
- Report gives broken bonds, dislodged fragment count/mass, size histogram, cascade depth — sanity-check against the debris budget (`physics_budget_estimate`) and the intended visual drama.
- Limits: fragments ≤ 4096, bonds ≤ 16384, impacts ≤ 64. Strain/strength are dimensionless design units — tune *relative* toughness, convert to physical units only via native calibration.

## Fragment Budget Discipline

1. Budget first: `physics_budget_estimate` → max active fragments at tier (Low ~300, Medium ~1500, High ~4000 — planning estimates).
2. Grade resolution: fracture cells small only where strain is expected; distant/backup geometry stays intact (dormant) until disturbed.
3. Level-cap the hierarchy: 2–3 levels max for props; more only for hero set pieces.
4. Shards beyond level 2: disable collision (`SetPerLevelCollisionProfileNames`) and cull aggressively.
5. Verify with `physics_fracture_propagate` that the graded fracture still produces the intended collapse (don't over-coarsen the impact zone).

## Failure Diagnosis

- Fracture looks uniform/CGA-like: seed density is uniform — add distance-graded seeds and anisotropy per material.
- Glass shards too big: plate thickness ignored — scale cell size with thickness and impact energy.
- Wood splinters look like cubes: no grain direction — stretch Voronoi cells along grain or use cut-based splits.
- Fragments explode apart at rest: rest-collection overlaps + depenetration velocity; fix overlaps or raise `CollisionInitialOverlapDepenetrationVelocity`.
- Cascade never propagates: bond strengths too high vs strain scale; rebalance in design units.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
