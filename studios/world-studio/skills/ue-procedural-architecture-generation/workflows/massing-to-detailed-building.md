# Massing to Detailed Native Building Asset

## 1. Pick the massing and detail level

Start from `templates/building-spec.json`. All fields are metres; mesh coordinates are centre-origin on X/Y with ground at `Z=0`.

- `detail: "massing"` — one solid perimeter block per building (plus plinth and roof). Use for skyline proxies, LOD1/LOD2, and quick scale checks.
- `detail: "facade"` — piers, spandrels (sill + lintel zones), optional glazing panes, optional mullions and intermediate cornice bands. Use as blockout for a hero or kit source.

Check `bays_x`/`bays_y`: `0` auto-selects `round(dimension / 3.0)` clamped `1..=24`. Work budget is `storeys * 2 * (bays_x + bays_y) <= 2400`.

## 2. Generate and inspect

Call `geometry_architecture_generate` with the JSON string as `document`.

Check report:
- `footprint_area_m2 == width * depth`; `gross_floor_area_m2 == footprint * storeys`.
- `total_height_m == plinth_height + storeys * storey_height + roof_height` where roof height is `rise` for gable/hip or `0.15 + parapet_height` for flat.
- In facade mode with defaults, `window_openings == storeys * 2 * (bays_x + bays_y)` (two facades along each axis share bay counts: X-normal facades use `bays_y`, Y-normal use `bays_x`).
- `component_shells` includes plinth (if `plinth_height > 0`), wall bay boxes, glazing/mullion/cornice boxes and roof pieces. `inspection.closed == true`, `outward_orientation == true`, no boundary or non-manifold edges, no degenerate triangles.
- For massing mode compare triangle count against `2 (plinth) + 1 (block) + roof` shells; facade mode will be thousands of triangles, still small for a blockout.

## 3. Add the native detail pass

1. Reopen an operator-approved SDK-owned test project/map; create `/Game/SDK/Architecture/...` folders only there.
2. In an editor utility / C++ fixture, build `UDynamicMesh` from report `mesh`, scaling every vertex by `100.0` (m -> cm), via `FGeometryScriptSimpleMeshBuffers` + `AppendBuffersToMesh`. Use the single-mesh skeleton in `templates/facade_detail_handoff.cpp` as a starting point.
3. Add entry doors/storefronts: subtract door-sized boxes with `ApplyMeshBoolean(..., Subtract)`; keep cutters overlapping cleanly. Add door frame and leaf pieces.
4. Add depth: window frames/reveals, sills, shutters, pilasters, cornice moldings, brackets, eaves/soffit/fascia, gutters/downpipes, balconies with rail >= 1.0 m. Use native primitives, extrusions and open-profile sweeps; bevel edges with `ApplyMeshBevelSelection` for edge highlights.
5. Add roofscape: chimney, vents, dormers, skylights, roof ladder/hatch; ensure roof solid/wall top contact has no gaps.
6. Furniture and ornament: follow `ue-procedural-mesh-engineering` (`templates/furniture-ornament-spec.json`); place furniture at human scale, separate reusable props, ornaments in 5-30 mm relief or bake to normal maps. For repeated items consider HISM/instances.
7. UVs/materials: assign material slots per shell family (wall/plinth/glass/roof/trim); UV0 trim-sheet/atlas layout (`geometry_uv_pack` for rectangular sets or XAtlas/box projection natively), UV1 non-overlapping lightmap if baked lighting. Verify texel density consistency across modules.
8. Save with `CreateNewStaticMeshAssetFromMesh` or `CreateNewStaticMeshAssetFromMeshLODs`; pass `bEnableRecomputeTangents = true` and collision as appropriate; set Nanite per asset class/size.
9. Reopen the saved `.uasset`, confirm bounds, triangles, material slots, collision, lightmap/UVs; place in a small SDK test map and review screenshots/profile on the target hardware. Record evidence paths and timings.

## 4. Modular kit expansion

Convert the detailed result into a kit:
- Extract reusable bays: window bay, blank bay, door bay, corner bay, plinth/cornice strips, eave/roof pieces, balcony, column/pier, ornament panel.
- Snap modules to a fixed grid (bay X/Y, storey Z, wall thickness). Verify corners overlap cleanly without coplanar faces.
- Assemble districts with Blueprints/PCG/HISM and vary with materials/decals/props; do not merge repeated ornaments into every wall mesh.
- Produce LOD1/LOD2 with `ApplySimplifyToTolerance` or by re-running `geometry_architecture_generate` in `massing` mode at a coarser bay count. Profile 4 GB VRAM target with representative camera views.

## 5. Structural and functional cross-check

Before treating a blockout as usable architecture, run the checks in `ue-architectural-intelligence` and `ue-structural-engineering`:
- load paths through walls/columns/roof, realistic thickness and lintels;
- doors, circulation, stairs, balconies and roof access;
- human-scale storey heights, sill/head heights, railings, ceiling clearance.
The kernel only guarantees deterministic solid-shell geometry, not architectural or structural correctness.

## 6. Evidence package

Save: building JSON + SHA-256, report metrics, `inspection` summary, native fixture logs, `.uasset` paths, bounds/triangles/material slots/collision, UV/lightmap checks, LOD/Nanite settings, screenshots, and target-hardware profile numbers. State explicitly whether native Unreal asset creation was actually run/verified or only offline kernel execution was tested.
