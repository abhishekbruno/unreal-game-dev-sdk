# UV Layout and LOD Chain Workflow

## A. Pack rectangular UV islands

1. Extract island rectangles (metres or UV fractions) from the DCC/kit spec.
2. Call `geometry_uv_pack` via MCP (`document` JSON):

```json
{"islands":[{"width":2.0,"height":1.0},{"width":1.0,"height":1.0},{"width":0.5,"height":2.0}],
 "padding":0.008,"allow_rotation":true,"power_of_two":true,"min_atlas_size":1.0}
```

3. Check the report: `atlas_width`, `atlas_height`, `occupied_area_ratio` (aim > 0.55), `placements` sorted by island index.
4. Save the report and preview it:

```
python studios/world-studio/skills/ue-mesh-topology-and-uv-engineering/templates/uv_layout_svg.py pack-report.json atlas.svg
```

5. Hand off: divide placement coordinates by atlas size to get 0–1 UVs; pass per-island UV quads to your mesh builder or Geometry Script `AppendBuffersToMesh` buffers (`UV0`/`UV1`).

## B. Build and validate a LOD chain

1. `geometry_mesh_inspect` on LOD0 — require `closed`, `watertight`, `outward_orientation == true` for hard-surface assets.
2. For each LOD ratio in `[1.0, 0.5, 0.25]`:
   - Call `geometry_mesh_optimize` with `{"mesh": ..., "simplify_ratio": ratio, "cache_size": 16}`.
   - Assert `output_inspection.triangle_count` meets the budget or record the fallback.
   - Assert `cache.acmr_after <= cache.acmr_before`; otherwise drop the reorder.
3. Export each LOD as a `UDynamicMesh` in the editor script, then call `CreateNewStaticMeshAssetFromMeshLODs` with one asset path.
4. Reopen the saved `.uasset`, verify LOD count and triangle counts, and record the fixture evidence JSON.

## C. UV channel checklist before asset approval

- `UV0` present on every triangle; no NaN/out-of-range coordinates on unbaked meshes.
- `UV1` lightmap channel non-overlapping with padding for any asset with static lighting.
- Same material slot count or fewer on LODs.
- Atlas ratio and texture size recorded in asset notes; no texture exceeds the 4 GB-VRAM streaming budget without reason.
- For architectural kits, texel density matches neighbouring modules (see `ue-procedural-architecture-generation`).
