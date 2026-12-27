# Provenance and licenses

- Original SDK guidance, JSON templates, Markdown notes and `ground_height_test.py`.
- Research references (no code or text copied):
  - OpenDroneMap/ODM README (AGPL-3.0; external CLI tool only if used; no cloud/paid services; no code copied into SDK).
  - PDAL/PDAL README and `filters.litree.md` (BSD-3-Clause from LICENSE.txt; optional external tool; pipeline JSON is original configuration, not copied).
  - OSGeo/gdal README (LICENSE.TXT indicates MIT-style licence; optional external tool).
  - CesiumGS/cesium-unreal (Apache-2.0; optional plugin alternative for geospatial context).
- Native API notes from UE 5.8.4 `LandscapeProxy.h` (ALandscapeProxy, LandscapeMaterial, import-related declarations) and `InstancedStaticMeshComponent.h`; exact import functions must be verified in installed headers before coding.
- No drone photos, LiDAR data, meshes or textures bundled. Users must ensure rights/privacy for captured sites.
