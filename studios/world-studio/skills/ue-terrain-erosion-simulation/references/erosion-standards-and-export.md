# Erosion Standards and 16-bit Heightmap Export

## Units and grid conventions

- `heights` is row-major: index `y * width + x`, `x` from 0 to `width-1`, `y` from 0 to `height-1`.
- Heights and `cell_size` are in metres; do not feed centimetre values unless the whole scene is intentionally scaled and documented.
- Kernel grid limits: `width` and `height` each `2..=257`, total cells `<= 66,049`. Plan offline patches accordingly; keep overlap margins if tiling.
- Row/column meaning must stay consistent between kernel run, PNG writer, and Landscape orientation (image top row vs world Y). Record orientation in evidence; mirroring a heightmap is a common import bug.

## Erosion pass guidance

| Stage | Typical hydraulic settings | Typical thermal settings | Intent |
| --- | --- | --- | --- |
| Quick preview | `droplets: 2000`, `erosion_radius: 2`, `max_lifetime: 24`, seed fixed | `iterations: 8`, `rate: 0.4`, `talus_angle_deg: 35` | Check cost and direction before long runs |
| Standard terrain | `droplets: 10000-30000`, `erosion_radius: 3`, `max_lifetime: 30-48`, `inertia: 0.05-0.15` | `iterations: 15-30`, `rate: 0.4-0.6`, `talus_angle_deg: 32-38` | Gullies, fans, relaxed slopes |
| Mountains/cliffs | `droplets: 20000-60000`, `erosion_radius: 2-4`, `max_lifetime: 40-64` | Light thermal `iterations: 5-12`, `rate: 0.2-0.35`, `talus_angle_deg: 38-45` | Preserve cliffs while cutting rills |
| Rolling hills | `droplets: 5000-15000`, `erosion_radius: 4-5`, low `gravity` | `iterations: 20-40`, `rate: 0.5`, `talus_angle_deg: 30-35` | Soft swales, minimal spikes |

Budget formula: hydraulic work is `droplets * max_lifetime` (max 2,000,000), thermal work is `cells * iterations * 8` (max 20,000,000). On the target i5-11400H / 16 GB laptop keep one request at a time and preview with smaller droplets before a 100k-droplet run.

## Interpreting report metrics

- `total_eroded` and `total_deposited` are sums of negative/positive cell changes in metres across the grid. They are not normalized averages; compare against `cells` to judge mean change.
- `max_abs_change` catches single-cell spikes or pits; `mean_abs_change` shows overall change. A run with huge `max_abs_change` but tiny `mean_abs_change` is usually spiky/over-localized.
- `fingerprint_sha256` covers dimensions and final heights (little-endian f64 bits). Same inputs -> same fingerprint; record it in evidence.
- Hydraulic final heights are clamped to initial min/max. Thermal moves mass between cells and may produce values slightly outside the initial range at local peaks/valleys.

## 16-bit grayscale PNG for Unreal Landscape

Use `templates/heightmap_png.py` (standard library only):

```text
python heightmap_png.py erosion-report.json out/terrain.png --normalize
python heightmap_png.py erosion-report.json out/tile_00.png --min-height 0 --max-height 420
```

- `--normalize` (default) maps the min/max height in that report to 0..65535.
- `--min-height M --max-height M` uses a fixed range shared across tiles; values outside are clipped and reported, so choose range from pre-erosion/pre-tile global bounds.
- The PNG is 16-bit grayscale color type 0, big-endian samples, no interlace, with CRC and zlib compression written deterministically. It includes no extra text metadata (keeps files reproducible).
- The script prints/writes a sidecar JSON mapping if `--map-out` is given: width, height, mode, min_height_m, max_height_m, height_span_m, orientation `"row-major top-left origin"`, and clipped cell count.
- Verify after writing with any trusted PNG decoder or the script's built-in round-trip check (`--verify`). For Unreal import, the heightmap dimensions must align with Landscape component/subsection sizing rules (for example, a component of N quads requires corresponding vertices; check your project's Landscape settings).

## Quality checklist before native import

1. Grid dimensions and orientation documented.
2. Erosion report fingerprint recorded; hydraulic/thermal pass logs saved.
3. `terrain_hydrology_analyze` shows acceptable depression filling and river network for the intended water design.
4. PNG bit depth 16, grayscale, dimensions match expected; fixed vs normalized mapping recorded.
5. Landscape Z scale and actor location account for `(max-min)` metres; a small test patch imported first proves scale/orientation.
6. Material layers, collision and foliage are authored natively after heightmap import; erosion only changes heights.
