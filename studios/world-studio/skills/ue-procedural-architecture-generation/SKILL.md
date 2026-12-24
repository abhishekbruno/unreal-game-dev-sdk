---
name: ue-procedural-architecture-generation
description: "Generate deterministic parametric building massing and facade kits with Rust, add doors, balconies, trim, furniture and ornaments using native Unreal Geometry Script, and assemble modular architectural assets and LODs for UE 5.8.4."
---

# UE Procedural Architecture Generation

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Architecture generation hub: deterministic massing/facade blockouts, bay/storey planning, roofs, structural plausibility checks, modular kit assembly, detailed architectural assets, furniture/ornament placement, trim-sheet/UV coordination and LOD strategy.
- **Associated Capability IDs:** `geometry-architecture-generate` (executable Rust tool), `architectural-layout-design` (extended existing skill coordination), `native-geometry-script-authoring` (knowledge-only detail pass)
- **Execution Route:** `RUST_NATIVE` for parametric massing/facade mesh generation; `UNREAL_CPP` / Geometry Script / PCG / HISM for detailed native `.uasset` creation and placement.
- **Primary MCP Tools:** `geometry_architecture_generate`; follow-ups `geometry_mesh_inspect`, `geometry_mesh_optimize`, `geometry_uv_pack`
- **Offline Maturity:** L2 actionable knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-architectural-intelligence` (structural/functional building rules), `ue-structural-engineering` (frames/load concepts), `ue-procedural-mesh-engineering` (window frames, doors, balconies, moldings, furniture, ornaments), `ue-mesh-topology-and-uv-engineering` (UV/lightmaps/LODs), `ue-computational-geometry-core` (mesh QA), `ue-procedural-generation` (placement rules), `ue-environment-storytelling` (district narrative), `ue-hard-surface-modeling` and `blender-hard-surface` (DCC high/low), `ue-asset-detailing`, `ue-asset-import-validation`.

## When To Activate

Activate for procedural architecture, procedural building, building massing, facade generation, bay/storey layout, facade kit, modular building kit, window openings, mullions, cornices, plinth, parapet, gable roof, hip roof, flat roof, architectural detail assembly, facade trim, balconies, doors/storefronts, or placing furniture and architectural ornaments into generated buildings.

## Decision Guide: Kernel Building Generator vs Native Unreal

| Need | Use | Notes |
| --- | --- | --- |
| Deterministic massing/facade blockout from width/depth/storeys/bays/roof parameters | `geometry_architecture_generate` | Fast, reproducible, returns JSON mesh in metres and planning metrics |
| Structural reasoning: load paths, wall thickness, clearances, egress, doors, interiors | `ue-architectural-intelligence` + native Geometry Script | Kernel generator has no interiors, stairs, doors or structural analysis |
| Door/storefront openings, balconies, window frames, sills, pilasters, cornices, brackets, ornaments | Native Geometry Script primitives/booleans/bevels (`ue-procedural-mesh-engineering`) | Add after blockout; booleans/shells/bevels are native strengths |
| Repeating facade modules across many buildings | StaticMesh + HISM / PCG / Level Instances | Build a modular kit once; vary materials/scale modestly |
| Detailed furniture and decorative assets | `ue-procedural-mesh-engineering` + DCC if needed | Kit-bash or instance; keep budgets per prop |
| Final `.uasset` creation | Geometry Script `CreateNewStaticMeshAssetFromMesh` / `...FromMeshLODs` | Kernel never writes assets |
| Whole-city generation | PCG graphs / Houdini-style external pipeline + native instancing | Kernel generates per-building specs offline; placement rules in PCG/Blueprint |

**Units:** kernel spec and mesh are **metres**; Unreal is **centimetres**. Multiply mesh positions by `100.0` on handoff. Building coordinates are centered on X/Y origin with ground at `Z=0`.

## Kernel Generator (`geometry_architecture_generate`)

Input JSON is a `BuildingSpec` object (no wrapper key; send as `document` string):

| Field | Default | Valid range / notes |
| --- | --- | --- |
| `width`, `depth` | required | `1..=200` m |
| `storeys` | `2` | `1..=40` |
| `storey_height` | required | `2..=8` m |
| `bays_x`, `bays_y` | `0` (auto) | `0` = auto `round(dimension/3)` clamped `1..=24`; explicit must be `1..=24`; storeys * perimeter bays `<= 2400` |
| `plinth_height` | `0.45` | `0..=3` m; plinth box extends 0.25 m beyond walls |
| `wall_thickness` | `0.3` | `0.05..=0.6` m; must satisfy `2*wall_thickness < min(width, depth)` |
| `bay_margin_ratio` | `0.16` | `0.05..=0.35`; fraction of bay width/height margin on each side of opening |
| `window_height_ratio` | `0.52` | `0.2..=0.7`; fraction of storey height |
| `sill_ratio` | `0.22` | `0.15..=0.4`; `window_height_ratio + sill_ratio <= 0.9` |
| `detail` | `"facade"` | `"massing"` (solid perimeter box per building, plinth+roof) or `"facade"` (bays/pier/sill/lintel/glazing/mullions + cornice bands) |
| `roof` | `{"kind":"flat","parapet_height":0.9}` | `kind` `"flat"` (`parapet_height` 0.1..=3.0), `"gable"` or `"hip"` (`rise` 0.2..=25.0) |
| `cornice` | `true` | Horizontal band boxes at intermediate storeys (overhang 0.08 m, band 0.12 m) when facade detail enabled |
| `glazing` | `true` | Adds 0.03 m thick glass pane boxes inside openings in facade mode |
| `mullions` | `1` | `0..=4` vertical mullion boxes per opening (facade + glazing only) |

### Output Report

`BuildingReport` fields: `footprint_area_m2`, `gross_floor_area_m2` (footprint * storeys), `total_height_m`, `storeys`, `bays_x`, `bays_y`, `window_openings` (planned openings; with glazing these are filled by glass/mullions), `component_shells`, `triangle_count`, `vertex_count`, `detail`, `inspection` (`MeshReport`), `mesh` (`vertices` metres, `triangles`).

Construction rules and limits:
- The mesh is a set of closed, outward-wound box/roof shells: each box contributes 12 triangles; gable/hip roofs are closed triangulated solids (8 or 6 triangles) counted in `component_shells`. Plinth, roof slab/parapets, glazing panes and mullion boxes also count as shells.
- Maximum 20,000 component shells; storey-bay work limit is `storeys * (2*bays_x + 2*bays_y) <= 2400`. If exceeded, split into blocks or reduce storeys/bays.
- Wall bays in facade mode build piers, spandrels (sill + lintel zones) and glazing panels as adjacent closed boxes; they are **not merged** into one manifold shell. Use native boolean/self-union only if a single welded shell is required.
- No doors, stairs, floors/interiors, balconies, window-frame relief, columns, or ornament geometry are emitted. Add them with native Geometry Script detail passes.

## Detailed Architectural Asset Pass (Native Geometry Script)

After kernel blockout, tailor the building into a finished asset:

1. **Import blockout:** scale mesh by 100 to cm, fill `FGeometryScriptSimpleMeshBuffers`, `AppendBuffersToMesh` on a `UDynamicMesh`. Use material IDs per shell class (wall/plinth/glass/roof) if you split buffers by material.
2. **Openings and doors:** use `AppendBox` cutter + `ApplyMeshBoolean(..., Subtract)` for doors/garages/storefronts; repair with `RepairMeshDegenerateGeometry`, `WeldMeshEdges`, `FillAllMeshHoles` if needed. Door leaf/frame meshes are separate assets/instances.
3. **Facade depth:** add window frames, sills, lintels, shutters, pilasters, cornices, brackets and moldings with `AppendBox`, `AppendSimpleExtrudePolygon`, `AppendSweepPolyline` profiles, or kit meshes. Bevel edge-revealing pieces with `ApplyMeshBevelSelection`.
4. **Roof and roofscape:** eaves/soffit boxes, fascia, ridge caps, gutters/downpipes (swept cylinders), chimneys, vents, dormers; verify gable/hip roof overlaps walls cleanly.
5. **Balconies/stairs/railings:** slab/box platform + railing from swept profiles or instanced balusters; check human-scale clearances.
6. **Furniture and ornaments:** load `ue-procedural-mesh-engineering` and its `templates/furniture-ornament-spec.json`; place furniture with consistent scale (table 0.72-0.78 m high, seats 0.42-0.48 m) and ornaments within 5-30 mm relief on panels/friezes. Use separate static meshes instanced in the level or merged where appropriate; avoid adding millions of ornament triangles to a single repeated facade mesh.
7. **UVs/materials:** UV0 per material trim sheet/atlas; UV1 non-overlapping lightmap if baked lighting is used; keep texel density consistent across modular pieces (e.g., 512-1024 px/m); pack rectangular piecest with `geometry_uv_pack`.
8. **LODs/Nanite:** LOD0 detailed; LOD1/LOD2 via native `ApplySimplifyToTolerance` or pre-validated kernel pre-pass; save with `CreateNewStaticMeshAssetFromMeshLODs` or single mesh. Decide Nanite per asset class and profile on 4 GB VRAM.

Exact native APIs: [native architecture and detail APIs](references/native-architecture-and-detail-api.md).

## Modular Kit and Placement Strategy

- **Grid:** fix module width/depth/height set (for example 3 m bay, 3.2 m storey, 0.3 m wall); all pieces snap to this grid.
- **Kit pieces:** wall bay with window, wall bay blank, door bay, corner piece, floor slab/ceiling, roof kit, plinth, cornice, balcony, stair, column, beam, trim strip, ornament panel, furniture set.
- **Consistency:** same plinth height, floor-to-floor height, wall thickness and material slots so pieces tile without gaps; design overlapping lips/foundations to hide seams.
- **Placement:** blueprints/PCG assemble kits; HISM for repeated balusters/furniture/window frames; keep variation via material instances, decals, props and selective unique hero buildings.
- **Structure:** verify load paths, minimum wall thickness >=0.2 m for load-bearing masonry/0.15 m for light frame + cladding, lintels over openings, foundation/plinth contact, roof overhang/drainage. Coordinate with `ue-architectural-intelligence` and `ue-structural-engineering`.

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Deterministic spec | Same JSON -> identical report/mesh; dimensions/areas match analytic footprint * storeys |
| Shell integrity | `inspection.closed == true`; check `non_manifold_edges == 0`, `degenerate_triangles == 0`, `outward_orientation == true` for generated shells |
| Openings sanity | `window_openings == storeys * 2 * (bays_x + bays_y)` when facade+glazing enabled; panes inside openings; no z-fighting between glass and walls |
| Human scale | Storey height 2.8-4.2 m typical; door openings >=0.9 x 2.1 m; balcony rail >=1.0 m; stairs realistic |
| Structural plausibility | Wall thickness/plinth/lintels/roof overhang/cornice read correctly; no floating trim/roof |
| Materials/UVs | UV0 on all visible surfaces; lightmap UV1 non-overlap; consistent texel density across kit; material slot count controlled |
| Performance | Modular pieces instanced/HISM; total triangles/LODs/material slots within target; VRAM/CPU frame budget tested in engine |

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `building specification is outside valid ranges` | Out-of-range dims/thickness/ratios | Check table ranges; ensure `wall_thickness*2 < min(width,depth)` and `window_height_ratio + sill_ratio <= 0.9` |
| `storeys multiplied by facade bays exceeds budget` | Too many storeys * perimeter bays | Increase bay width (fewer bays), reduce storeys, or split into blocks |
| `bays must be in 1..=24` | Explicit bays 0 handled automatically; >24 invalid | Use 1..=24 or 0 for auto |
| Roofs look thin or disconnected | Flat roof slab/gable/hip generated without eaves/soffit | Add eaves/fascia/soffit boxes natively; check gable rise and wall top contact |
| Facade reads flat | Kernel only pier/sill/lintel/glazing boxes | Add frames, reveals, shadows, cornice profiles, bevels and ornament kits natively |
| Openings vanished after boolean | Cutter not overlapping wall cleanly or wall is multiple boxes | Cut each wall piece separately or apply after self-union; repair and inspect |
| Z-fighting at glass/mullions/walls | Coplanar or overlapping surfaces | Offset glass/mullions slightly from wall faces or cut true recesses; avoid exact coplanar faces |
| Too many draw calls | Each module material slot unique | Consolidate to trim-sheet atlas materials; merge per material in kit pieces; use HISM |
| Single building mesh too heavy | Detailed trims/ornaments merged into repeated module | Separate reusable detail meshes and instance them; LOD/Nanite for hero only |
| Floating trim/balconies | Placement ignores facade margins/bay grid | Place details relative to spec bay coordinates or attach in modular kit; validate bounds/overlap |

## References

- [Native architecture and detail APIs](references/native-architecture-and-detail-api.md)
- [Architectural proportion, kit and ornament standards](references/architecture-and-ornament-standards.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Massing-to-detailed-building workflow](workflows/massing-to-detailed-building.md)
- [Building spec template](templates/building-spec.json)
- [Native detail and LOD template](templates/facade_detail_handoff.cpp)
- [Building spec schema](schemas/building-spec.schema.json)
