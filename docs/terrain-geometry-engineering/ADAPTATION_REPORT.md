# ARC 02 adaptation report

All adaptations below are original SDK-ORIGINAL writing and code. External repositories and agent skills were read as background references; nothing was copied verbatim. Every new skill follows progressive disclosure: `SKILL.md` (short workflow contract and routing triggers) → `references/` (standards, native API signatures, limits, provenance) → `workflows/` (step-by-step execution) → `templates/` (JSON specs, C++ handoff snippets, stdlib Python tools) → `schemas/` (machine-readable request contracts).

## 1. `ue-computational-geometry-core`

- **References studied:** zeux/meshoptimizer (vertex-cache/ACMR, simplification), elalish/manifold (validity), mapbox/earcut and delaunator/Stoeoef/spade (triangulation concepts), EL4CTEO `blender-retopology-uv`, `blender-hardsurface-modeling`.
- **Original adaptation:** Rust `crates/sdk-geometry/src/mesh.rs` implements bounded mesh validation, structural inspection (closedness, manifoldness, orientation, boundary edges, degenerate/duplicate faces, components, Euler characteristic, signed volume), epsilon welding, deterministic vertex-cache reordering, and cluster simplification with a before/after inspection report. `geometry_mesh_inspect` and `geometry_mesh_optimize` expose it over MCP with a 4 MiB input cap.
- **Why original instead of a binding:** meshoptimizer/manifold are C++ libraries with build/toolchain and license-surface cost; the SDK needs a small deterministic offline diagnostic/LOD pre-pass that runs with existing Rust dependencies and describes limits honestly. It is not an artist retopology engine.
- **Native Unreal handoff:** `references/native-unreal-geometry-boundary.md` and `templates/udynamic_mesh_handoff.cpp` describe how to load verified vertex/triangle buffers into `UDynamicMesh` via `FGeometryScriptSimpleMeshBuffers` (`Vertices`, `Triangles`, `Normals`, `UV0..UV7`, `VertexColors`, `TriGroupIDs`) and create/save a native `UStaticMesh` with `CreateNewStaticMeshAssetFromMeshLODs`/`FGeometryScriptCreateNewStaticMeshAssetOptions` under operator approval. Kernel tools do not write `.uasset` files.

## 2. `ue-mesh-topology-and-uv-engineering`

- **References studied:** jpcy/xatlas (atlas/charting concepts), zeux/meshoptimizer (cache/ACMR), mapbox/earcut, EL4CTEO `blender-retopology-uv`, `blender-geometry-nodes`.
- **Original adaptation:** Rust `uv.rs` shelf-packs rectangles with padding, optional 90° rotation and optional power-of-two atlas sizing; default `min_atlas_size` is `1.0` (UV-space natural floor); `geometry_uv_pack` returns placements, atlas dimensions and fill ratio. `templates/uv_layout_svg.py` renders deterministic SVG previews from raw or MCP-wrapped reports using only stdlib.
- **Native standards added:** UV channel budgets (UV0 surface, UV1 lightmap), texel-density formula, seam/padding rules, Lightmass/streaming considerations, LOD chain order and vertex-cache targets; verified UE 5.8.4 APIs `AutoGenerateXAtlasMeshUVs(...)`, `SetMeshUVsFromBoxProjection(...)`, `ApplyMeshBevelSelection(...)` and `FGeometryScriptSimpleMeshBuffers`.
- **Limits stated in skill:** kernel packs supplied islands only; it does not cut seams or unwrap arbitrary surfaces; final UV baking must happen natively.

## 3. `ue-procedural-mesh-engineering`

- **References studied:** EL4CTEO `blender-geometry-nodes`, `blender-hardsurface-modeling`, `blender-environment-kits`, `kevinpbuckley/Vibe3D` modeling skill, `HumSaw/furngen` (furniture parametrization), `Nyxera0x/blueprint` (graph modeling).
- **Original adaptation:** skill workflow for parametric furniture, ornaments, trim and hard-surface kits; `schemas/furniture-ornament-spec.schema.json` + `templates/furniture-ornament-spec.json` define dimensions, materials, repetition, bevel and LOD intent. `templates/dynamic_mesh_primitives.cpp` uses verified UE 5.8.4 signatures: `AppendRevolvePolygon` (no origin-mode argument), `AppendSweepPolyline` (open profile only, with `StartScale=1.0f`, `EndScale=1.0f`, `RotationAngleDeg=0.0f`, `MiterLimit=1.0f`), extrude/primitive/boolean/bevel calls, and `CreateNewStaticMeshAssetFromMeshLODs` with `bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableNanite`, `NaniteSettings`, `bEnableCollision=true`.
- **Optimization guidance:** bevel width vs. segment count, chamfer-before-subdivision, kit reuse and instancing, LOD chain planning, collision simplification, Nanite appropriateness, and when to run kernel `geometry_mesh_inspect`/`geometry_mesh_optimize` as a pre-pass.
- **Output conversion:** C++ Geometry Script writes a `UStaticMesh` asset; kernel output is JSON and never writes Content files.

## 4. `ue-sdf-volumetric-modeling`

- **References studied:** elalish/manifold (robust boolean context), fakersno/perihelion (SDF/voxel concepts), AcademySoftwareFoundation/openvdb (volume/SDF concepts, consult only).
- **Original adaptation:** Rust `sdf.rs` supports sphere, box, cylinder, torus, union, intersect, subtract and translate nodes (exact min/max hard CSG), evaluated on a bounded grid with Surface Nets isosurface extraction and closedness/manifold diagnostics via `mesh.rs`. `geometry_sdf_mesh` exposes it with deterministic output and guards (≤128 nodes, depth ≤12, 1–64 children, resolution 4–96 per axis).
- **Native handoff:** references verified `ApplyMeshSolidify`/`ApplyMeshMorphology` (`MeshVoxelFunctions.h`), `BakeSignedDistanceToVolumeTexture` (`VolumeTextureBakeFunctions.h`), `AutoGenerateXAtlasMeshUVs`, and Modeling Mode `UVolumeToMeshTool`/`UMeshToVolumeTool`; `templates/sdf_to_static_mesh.cpp` shows buffer→DynamicMesh→StaticMesh handoff.
- **Honest boundary:** hard CSG only (no smooth blends/rotations in the kernel), no materials/UVs/tangents; surface is closed only if the iso-surface stays inside bounds; resolution cost grows cubically.

## 5. `ue-terrain-erosion-simulation`

- **References studied:** SebLague/Hydraulic-Erosion, dandrino/terrain-erosion-3-ways, rj00a/heightmap-erosion, EL4CTEO environment skill analogues.
- **Original adaptation:** Rust `terrain.rs` implements deterministic droplet-based hydraulic erosion (configurable droplets, lifetime, inertia/capacity/erosion/deposition, erosion radius) and thermal talus relaxation (iterations, talus angle, rate) on row-major heightfields (2..=257 per side; ≤66,049 cells; 1..=100,000 droplets; droplets×lifetime ≤2,000,000; radius 1..=8; lifetime 4..=128; thermal iterations 1..=200, cells×iterations×8 ≤20,000,000). Reports include deterministic SHA-256 fingerprint and summary statistics; `terrain_erosion_simulate` exposes both kinds.
- **Export and native handoff:** `templates/heightmap_png.py` writes a 16-bit grayscale PNG with explicit min/max height metadata and optional `--verify` roundtrip, avoiding hidden normalization; references summarize UE 5.8.4 Landscape APIs (`ALandscapeProxy::Import`, `LandscapeImportHeightmapFromRenderTarget`, `ULandscapeLayerInfoObject`, `FLandscapeImportLayerInfo`, `ALandscapeStreamingProxy`) and Landscape erosion/hydrology editor tools by header location. Kernel does not create Landscape actors or `.uasset`.

## 6. `ue-geological-terrain-authoring`

- **References studied:** dandrino/terrain-erosion-3-ways, rj00a/heightmap-erosion, SebLague/Hydraulic-Erosion (drainage/erosion context), regional geology and hydrology conventions.
- **Original adaptation:** Rust `terrain.rs` adds priority-flood depression filling and D8 steepest-descent flow accumulation with river thresholds and top-k hotspot reporting (`terrain_hydrology_analyze`). `templates/terrain_derived_masks.py` converts hydrology reports into normalized planning masks (`slope_deg`, `cliff`, `alluvium`, `river`, `ridge`, `sediment_fan`) using stdlib only.
- **Geology authoring guidance:** strata/differential-erosion reasoning, drainage patterns, karst/coastal/glacial landform checklists, scale and realism standards, and how to map masks to Landscape material layers, PCG filters, material parameters and Water bodies.
- **Native handoff:** `references/native-landscape-layer-and-pcg-api.md` records verified UE 5.8.4 APIs: `ALandscapeProxy::Import`, `EditorApplySpline`, `LandscapeMaterial`, layer info objects/import layers, `UPCGComponent` (`SetGraphLocal`, `SetGraph`, `Generate`, `GenerateLocal`, `CleanupLocal`, `Refresh`, `SetIsPartitioned`, `bActivated`), and Water plugin module locations (`Engine/Plugins/Experimental/Water/Source/{Editor,Runtime}`). Output masks are planning JSON, not `.uasset` weightmaps.

## 7. `ue-procedural-architecture-generation`

- **References studied:** Nyxera0x/blueprint (graph architecture), HumSaw/furngen (furniture), EL4CTEO `blender-environment-kits`, `blender-geometry-nodes`, `blender-hardsurface-modeling`.
- **Original adaptation:** Rust `architecture.rs` deterministically generates parametric building massing/facade meshes from `BuildingSpec` (width/depth 1..=200 m, storeys 1..=40, storey height 2..=8 m, plinth 0..=3 m, wall thickness 0.05..=0.6 m, bays 0..=24 with auto, storeys×perimeter-bays ≤2400, mullions ≤4, parapet, flat/gable/hip roof rise bounds). Returns closed component shells per building element and inspection diagnostics (`geometry_architecture_generate`).
- **Detail workflow:** `workflows/massing-to-detailed-building.md` and `references/architecture-and-ornament-standards.md` move from kernel massing → operator-approved native Geometry Script detailing (doors, balconies, cornices, trim, furniture, ornament), modular kits, facade UVs, LOD chain, collision and material slots. `templates/facade_detail_handoff.cpp` is a reference snippet using verified Geometry Script calls.
- **Honest boundary:** output is massing/facade blockout shells (no doors, stairs, interiors, balconies, ornament, structural analysis or code compliance); facade boxes are not welded into a single manifold; no native `.uasset` written.

## Extended existing skills (18)

Existing skills received only an appended `## Advanced Geometry & Terrain Coordination (ARC 02)` section directing prompts to the new specialists, kernel tools and native API references. Their original content was not replaced. World-studio skills (10): procedural generation, procedural asset generation, architectural intelligence, asset detailing, hard-surface modeling, environment realism, structural detailing, structural engineering, environment storytelling, world-level streaming. Asset-production-studio (4): Blender geometry nodes, retopology, hard-surface, UE asset import validation. Visual-studio (3): surface imperfections, shader engineering, compute shaders. Unreal-core (1): native source intelligence.
