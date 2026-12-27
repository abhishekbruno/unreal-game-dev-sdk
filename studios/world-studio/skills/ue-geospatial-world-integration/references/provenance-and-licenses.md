# Provenance and licenses

- Original SDK guidance, `scripts/wgs84_enu.py`, schema and templates.
- Research references (no code or text copied):
  - CesiumGS/cesium-unreal (Apache-2.0; plugin option, not bundled; Cesium ion commercial service not used).
  - tordanik/OSM2World (MIT; OSM -> glTF/OBJ/3D Tiles converter, not bundled; OSM data ODbL attribution required).
  - OSGeo/gdal (README inspected; LICENSE.TXT indicates MIT-style licence; external optional tool, not bundled).
  - PDAL/PDAL (BSD-3-Clause from LICENSE.txt; external optional tool, not bundled).
  - OpenDroneMap/ODM (AGPL-3.0; external optional tool, not bundled; see photogrammetry skill).
- WGS84 constants are public geodesy definitions (NGA/standard); template uses them directly.
- Native API notes from UE 5.8.4 headers: `LandscapeProxy.h`, `InstancedStaticMeshComponent.h`, `RuntimeVirtualTextureVolume.h`, `WorldPartitionSubsystem.h`.
- Dataset licences (OSM ODbL, imagery/DEM providers) must be tracked per project; no raw data included.
