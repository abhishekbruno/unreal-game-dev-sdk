# OpenDroneMap split-merge processing notes (external tool)

ODM is AGPL-3.0; use only as an external CLI tool where acceptable and do not copy its source. No paid/cloud WebODM/ODM cloud services.

## Recommended invocation shape

```text
python run.py --project-path <local_work_dir> <images_dir> ^
  --pc-classify --dsm --dtm --pc-las --orthophoto-resolution 2 ^
  --gcp <gcp_list.txt> --split 100 --split-overlap 10 --merge all ^
  --max-concurrency 4 --fast-orthophoto
```

- Use `--fast-orthophoto` for quick terrain context, drop it for final full orthophoto.
- `--split 100 --split-overlap 10 --merge all` limits memory for large image sets on 16 GB RAM; verify overlap coverage and seam blends in outputs.
- `--max-concurrency` should respect CPU/RAM (i5-11400H/16 GB: start 4; reduce if swapping).
- GCP file format (ODM docs): each line `geo_x geo_y geo_z im_x im_y image_name [gcp_name] [extra]`; use RTK/GCP coordinates in target projected CRS (record EPSG/vertical datum).
- Avoid `--use-3dmesh`/`--pc-ept` cloud upload options and any `--orthophoto-cutline`/cloud services; confirm no network upload occurs.
- If GPU/CUDA is unavailable or unreliable on laptop RTX 2050 (4 GB), keep SfM/dense matching CPU-bound or prefer a smaller block; watch thermal throttling.

## Check outputs

- `odm_orthophoto/odm_orthophoto.tif`: resolution/CRS, seam lines, blur patches.
- `odm_dem/dsm.tif` and `odm_dem/dtm.tif`: DTM must be bare earth; check holes under dense canopy/water.
- `odm_georeferencing/odm_georeferenced_model.laz`: classification, CRS; inspect with PDAL/QGIS/CloudCompare if available.
- `odm_report/`/logs: GCP residuals, camera count, processing errors. Record image count, GSD, overlap, GCP count and residual stats in the processing manifest.
- Merge blocks may produce seams; verify overlap and blend regions, or tile Unreal import per block with shared edges.
