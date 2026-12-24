# Algorithms, Numeric Definitions and Limits

## Inspection (`geometry_mesh_inspect`)

- Input: `{"vertices": [[x,y,z], ...], "triangles": [[i0,i1,i2], ...]}` in metres; all coordinates finite; indices in range.
- Degenerate test: repeated index or triangle area `<= 1e-14 m²`.
- Duplicate face test: sorted index triple already seen.
- Edge half-edges: for each triangle `(a,b,c)` record `(a,b)`, `(b,c)`, `(c,a)` as forward when `u < v`, backward otherwise.
- Signed volume: `sum(dot(a, cross(b, c)) / 6)` over non-degenerate triangles (origin-based divergence theorem).
- Surface area: `0.5 * |cross(b-a, c-a)|` summed over non-degenerate triangles.
- Centroid: `sum(((a+b+c)/3) * area) / sum(area)`; vertex mean fallback when total area is zero.
- `closed = boundary_edges == 0 && non_manifold_edges == 0 && inconsistent_winding_edges == 0 && degenerate_triangles == 0 && non_degenerate_triangles > 0`.
- `watertight = closed && connected_components >= 1`.
- `total_genus = (2*components - euler) / 2` only when closed and the numerator is even and non-negative.

## Welding (`optimize` step 1)

- `epsilon == 0.0`: exact-bit merge, normalising `-0.0` to `+0.0`.
- `epsilon > 0`: quantise each axis with `floor(coord / epsilon)`; each occupied cell becomes one vertex at the arithmetic mean of its members.
- Triangles that collapse to repeated cluster indices or zero area are dropped; unreferenced vertices are compacted.
- Weld report exposes `merged_vertices`, `removed_unreferenced_vertices`, `dropped_triangles`.

## Simplification (`optimize` step 2)

- Grid clustering in normalised bounding-box coordinates: cell index per axis is `floor((p - min) / span * resolution)`, clamped to `0..resolution-1`; cell representative is the cell mean.
- Candidate resolutions are tested from `1` up to `2 * ceil(cbrt(vertex_count))` clamped to `2..=64`.
- Target triangles: `ceil(triangles * ratio)` clamped to at least `4` and at most `triangle_count - 1`.
- Selection: densest candidate at or below target; otherwise sparsest candidate above target (plain cubes never subdivide partially). Report includes `grid_resolution`, `target_triangles`, `achieved_ratio`.
- Limitation: no attribute (UV/normal) seams or topology preservation. Use for distant LOD/blockout, not hero silhouettes.

## Vertex-Cache Reorder (`optimize` step 3)

- Simulates an LRU cache of `cache_size` vertices; a miss occurs when a referenced vertex is not resident.
- Greedy priority queue keyed by `(number of triangle vertices already cached, triangle index)`, starting from triangle index order; after each emitted triangle, neighbours of its vertices are re-scored.
- Report: `misses_before`, `misses_after`, `acmr_before`, `acmr_after` (misses per triangle; ACMR = average cache miss rate).
- Does not reorder vertex indices; keep positions/skinning indices stable.

## Hard Caps

- `MAX_MESH_VERTICES = 120_000`, `MAX_MESH_TRIANGLES = 240_000`.
- MCP `KernelDocument.document` is limited to 4 MiB of JSON text.
- Triangle indices are `u32`; integer overflow-free index conversion is validated before topology work.
- All loops are single-threaded and deterministic; there is no randomness or floating-point time dependence in this module.
