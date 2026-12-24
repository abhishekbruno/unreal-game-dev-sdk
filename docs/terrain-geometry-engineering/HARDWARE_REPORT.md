# ARC 02 hardware and performance report

Target machine profile (existing SDK baseline): Intel Core i5-11400H (6 performance cores / 12 threads), NVIDIA GeForce RTX 2050 with 4 GB VRAM, 16 GB RAM, Windows 10/11 x64, Unreal Engine 5.8.4 target. Cost budget: ₹0 (no paid APIs or cloud services).

## Execution model

- The seven ARC 02 kernel tools run **CPU-only in Rust** through the existing `uesdk`/`sdk-mcp` process. They use **no GPU, no VRAM**, and no network access. The RTX 2050 4 GB is therefore not a constraint for the offline kernel; it remains the constraint for any later Unreal editor/rendering validation.
- Inputs/outputs are bounded JSON documents (decoded from the MCP `document` field, ≤4 MiB decoded). Worst-case memory is dominated by the returned JSON arrays and is modest for 16 GB systems:
  - Mesh: ≤120,000 vertices and ≤240,000 triangles.
  - Heightfield: ≤66,049 cells (257×257).
  - SDF grid: ≤96³ = 884,736 samples before Surface Nets.
  - UV pack: ≤4,096 rectangles.

## Deterministic workload budgets

| Kernel | Hard guards | Worst-case work character |
| --- | --- | --- |
| Mesh inspect | 120k vertices / 240k triangles | Linear in vertices + triangles |
| Mesh optimize | Same mesh caps; cache size 4..=128; simplify ratio in (0,1) | Weld hash pass + deterministic simplification + cache reorder; superlinear only in candidate cluster cells |
| UV pack | 1..=4096 islands; padding 0..=0.25; min atlas size in (0,65536] | Candidate atlas-size search × shelf packing; small constant per island |
| SDF mesh | Resolution 4..=96 per axis; ≤128 graph nodes; depth ≤12; children 1..=64 | Cubic in resolution (≤884,736 field samples), linear in graph nodes per sample |
| Hydraulic erosion | Width/height 2..=257; droplets 1..=100,000; droplets × lifetime ≤2,000,000; radius 1..=8; lifetime 4..=128 | Bounded droplet-step budget 2,000,000 × local brush radius work |
| Thermal erosion | Width/height 2..=257; iterations 1..=200; cells × iterations × 8 ≤20,000,000 | Bounded neighbor relaxation budget |
| Hydrology | Width/height 2..=257; top_k 0..=64 | Priority-flood heap + D8 pass; O(cells log cells) |

The guards keep each call within interactive offline budgets on the i5-11400H for typical skill usage (for example, 257×257 grids, SDF grids up to ~48³–64³, and meshes up to tens of thousands of triangles). The full 96³ SDF and 120k×240k mesh caps are finite safety ceilings, not routine artist-interactive targets; the skills instruct starting coarse and refining.

## Not benchmarked / not claimed

- No wall-clock benchmark was recorded for the ARC 02 kernels on the target laptop; the verification run is functional/deterministic, not a performance certification.
- No live UE 5.8.4 Blueprint/Geometry Script/Landscape execution timing was measured. Native authoring costs (Geometry Script booleans/bevels, Landscape import, Nanite build, shader compilation) depend on that authorized editor fixture and remain unbenchmarked in L5.
- The earlier ARC compute benchmark and hardware evidence in `docs/advanced-engineering/` are unchanged by ARC 02.

## Guidance encoded in skills

- Prefer coarse-to-fine iteration (e.g. 32³ SDF blockout → 64³ → native remesh; 257×257 height patches tiled for large landscapes).
- Keep UV island counts moderate and consistent in units; power-of-two atlases only when streaming/console policy requires it.
- Mesh optimization is a diagnostic/LOD pre-pass; do not rely on cluster simplification as final artist retopology.
- Native Landscape/PCG/Water/Nanite budgets and VRAM caution (4 GB target) are documented in the terrain/architecture skills; final acceptance must be measured in an authorized project.
