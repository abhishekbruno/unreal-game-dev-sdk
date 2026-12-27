# Site reconstruction workflow

1. **Acquisition brief**: define AOI, resolution/GSD, accuracy needs, capture plan (overlap, GCPs, flight lines, lighting), site permissions/privacy, dataset licence.
2. **Inventory/validate inputs**: count/quality-check images or point cloud; verify GPS/RTK/GCP files, CRS/datum; estimate processing blocks for 16 GB RAM.
3. **Choose pipeline**: photos -> ODM/local SfM; LiDAR -> PDAL; both -> common ground/DSM grid. Keep raw outputs in `.local/` (untracked).
4. **Process offline**: run ODM (with GCPs, `--pc-classify --dsm --dtm --pc-las`, split-merge if large) and/or PDAL JSON pipeline (`templates/pdal_ground_pipeline.json`); convert with GDAL as needed. Record tool versions/parameters/logs; do not use paid cloud services.
5. **Validate outputs**: GCP residuals, point density, DTM/DSM gap masks, height range; run `python templates/ground_height_test.py --self-test` for HAG logic; inspect ground vs canopy profiles.
6. **Derive deliverables**: 16-bit PNG DTM with min/max metadata, orthophoto tiles, HAG/tree cluster masks, building footprints/heights, water/no-data masks; georeference manifest via `ue-geospatial-world-integration`.
7. **Unreal import**: create Landscape tiles sized to 505/1009/2017/4033 verts; set scale Z from height range (document); align orthophoto tiles pixel-accurately; assign layered material/RVT within 4 GB VRAM.
8. **Objects/vegetation**: place simplified buildings with collisions where needed; place trees/foliage via PCG/ISM from HAG clusters and biome rules; add rocks/clutter from clusters; add water from masks/depressions.
9. **Verify**: ground-level human scale, landmark alignment, tile seams, vertical scale, foliage placement, water flow direction; fixed camera captures vs source orthophoto/DSM.
10. **Document/benchmark**: record processing parameters, residuals, memory/import time, in-engine frame time/VRAM across tiers; report gaps/limitations.
