# Erode a Heightfield and Export a 16-bit PNG

## 1. Prepare the heightfield

- Source grid must be row-major `width * height` values, `2..=257` per side, `<= 66,049` cells, finite heights in **metres**. If your Landscape heightmap is larger, run a representative patch or tile it with overlap.
- Establish a global elevation range across tiles (`min_height_m`, `max_height_m`) before running if tiles must match after import.
- Avoid changing `width`/`height`/`heights` ordering between passes; every report echoes the same layout.

## 2. Preview hydraulic erosion

Call `terrain_erosion_simulate` with a bounded request such as `templates/erosion-request.json` (hydraulic, seed 7, 200 droplets for a quick smoke test):

```json
{"kind":"hydraulic","width":11,"height":11,"heights":[...],"seed":7,"droplets":200,"erode_speed":0.3,"deposit_speed":0.3}
```

Then scale up gradually: `droplets` 2,000 -> 10,000 -> 30,000 while keeping `droplets * max_lifetime <= 2,000,000`. Check:
- `fingerprint_sha256` changes between distinct parameter sets and repeats for the same request.
- `max_abs_change` is reasonable relative to local relief (spikes > a few percent of relief deserve inspection).
- `total_eroded` / `total_deposited` are both non-zero for strong runs (deposition occurs downstream).

## 3. Add thermal relaxation

Send a second request with the eroded `heights` output and `"kind":"thermal"`:

```json
{"kind":"thermal","width":11,"height":11,"heights":[eroded heights],"cell_size":1.0,"talus_angle_deg":35.0,"iterations":20,"rate":0.5}
```

Tune: lower `talus_angle_deg` or increase `iterations`/`rate` for softer slopes; raise angle / lower rate to preserve cliffs. Keep `cells * iterations * 8 <= 20,000,000`.

## 4. Validate hydrology downstream

Pass the final heights to `terrain_hydrology_analyze` (see `ue-geological-terrain-authoring`) with `include_accumulation: true` for basin-level checks. Expect reduced depression filling and a coherent top-accumulation network; if not, revisit erosion or hand-author rivers.

## 5. Export 16-bit PNG

```text
python studios/world-studio/skills/ue-terrain-erosion-simulation/templates/heightmap_png.py eroded-report.json terrain.png --normalize --verify --map-out terrain.map.json
```

For tiled fixed-range export:

```text
python .../heightmap_png.py eroded-report.json tile_00.png --min-height 0 --max-height 420 --verify --map-out tile_00.map.json
```

The writer uses only the Python standard library and writes deterministic 16-bit grayscale PNG (big-endian samples, filter 0). `--verify` re-decodes the PNG and checks quantized values. Compare `map.json` with your Unreal Landscape Z scale:
`height_cm = (pixel / 65535) * (max_height_m - min_height_m) * 100`.

## 6. Import into native Unreal Landscape

1. Open an operator-approved SDK-owned test project/map; do not modify user maps.
2. Use Landscape mode New/Import, select the PNG, set section/component settings matching the project, and set Z scale from the mapping height range. For tiled landscapes use a shared Z scale and actor offset.
3. Alternatively use an editor commandlet/C++ fixture calling `ALandscapeProxy::Import` with the same uint16 values and landscape component layout (see native API reference).
4. Save, reopen the Landscape, and record readback bounds, component count, height range and material layers in evidence JSON.

## 7. Record evidence

Save request JSONs, response fingerprints, pass sequence, PNG mapping sidecars, SHA-256 of PNG files, Unreal project/asset path, landscape dimensions, Z scale, readback bounds and command log. Do not claim live Unreal certification unless the editor fixture actually ran and its evidence is attached.
