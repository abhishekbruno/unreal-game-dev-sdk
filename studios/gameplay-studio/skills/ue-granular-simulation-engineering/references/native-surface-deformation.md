# Native Surface Deformation Recipes (UE 5.8.4)

Techniques verified against the local engine install (ARC 02 + ARC 03 header passes) and standard UE 5.8 practice. No engine source copied.

## 1. Deformation render target + material displacement (primary technique)

- Create a tiled `UTextureRenderTarget2D` (RGBA16f or R16G16B16A16) per ground region (World Partition cell or splined region).
- Write stamps from C++/Blueprint: `UTextureRenderTarget2D::UpdateResourceRect` / canvas-based blend for accumulate+fade.
- Material: sample RT → World Position Offset along normal (depth channel), tangent-space normal from depth gradient (rim), roughness/AO blend (compaction), base color darkening (moisture/absorption).
- Collision: pair with landscape heightfield adjustment for deep deformation, or accept visual-only for shallow tracks (document the choice).
- Cost: RT memory dominates — tile, clamp depth, age out.

## 2. Vertex animation / custom vertex factory

- `UVertexFactory`-based displacement sampling a displacement texture; GPU evaluation, no CPU per-vertex cost.
- Good for hero ground patches that need real mesh deformation (footprints that occlude correctly against grass).
- Pair with grass/foliage hiding (depression mask) via `ue-landscape-and-foliage`/PCG patterns.

## 3. Runtime Landscape heightfield edit

- `ALandscapeProxy` height access/update APIs (ARC 02 verified the import/export side: `Import`, heightmap PNG/RAW tooling).
- Use for persistent large deformation: craters, deep ruts, snow accumulation volume.
- Batch edits; rebuild collision only for affected sections; stream via World Partition.
- Cross-reference: `ue-terrain-erosion-simulation` (heightmap kernels, 16-bit export), `ue-geological-terrain-authoring` (import pipeline).

## 4. Geometry Script / DynamicMesh

- `UDynamicMesh` (MeshModelingToolsetExp/GeometryCore): procedural displacement of contained volumes (sand piles, snow drifts, mud mounds).
- Runtime mesh edits for hero props; not for terrain-scale.

## 5. Niagara integration

- `Niagara` particle effects: snow puffs, mud splatter, gravel pops on contact events.
- `NiagaraSimCaching` plugin: deterministic cached simulation for replay/cutscene.
- `NiagaraFluids` (FX plugin, content-driven): wet mud/water splash bodies; data channels for velocity/depth coupling.
- Niagara data interfaces: sample deformation RT for particle-ground interaction (particles follow ruts).

## 6. Persistence

- Serialize: deformation RTs (compressed PNG/EXR per tile), stamp event log, compaction/moisture state — keyed by cell.
- Use `ue-world-simulation-state` snapshot/delta machinery; delta-encode stamps (sparse event log is far smaller than full RT diffs).
- Restore on load: RT blit + optional replay of recent stamps for smooth catch-up.

## 7. Collision/physics coupling

- Vehicle wheels: sample compaction/moisture at contact → adjust friction/rolling resistance (`ue-vehicle-physics-engineering` tuning tables).
- Characters: foot IK target depth from stamp buffer; movement friction per surface class.
- Deep deformation (Landscape rebuild): update collision heightfield so objects settle into ruts.

## Verified plugin/module inventory (5.8)

`Niagara` + `NiagaraFluids` + `NiagaraSimCaching` (FX), `MeshModelingToolsetExp`/`GeometryCore` (Geometry Script), `Landscape` (runtime, height APIs), `Water`/`WaterExtras` (hydrology coupling), `PCG` (scatter response to deformation), `WorldPartition` (tiling), `ChaosCaching` (not granular — listed to avoid confusion).