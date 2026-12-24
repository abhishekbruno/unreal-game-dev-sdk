# Provenance and Licenses — `ue-sdf-volumetric-modeling`

## Original SDK work

The Rust SDF evaluator and Surface Nets extraction in `crates/sdk-geometry/src/sdf.rs`, this skill's guidance, schema and templates are original SDK work. No third-party meshing code is vendored.

## Inspected references and dispositions

| Resource | License | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| `AcademySoftwareFoundation/openvdb` | Apache-2.0 | Sparse volume representation, distance-field evaluation concepts | Reference only; no OpenVDB dependency added |
| `elalish/manifold` | Apache-2.0 | Watertight/manifold guarantees for solid outputs | Concept reference; kernel uses Surface Nets |
| `fakersno/perihelion` | MIT | Noise/volumetric generation skill ideas | Not adapted; no code copied |
| `Stoeoef/spade` | Apache-2.0/MIT | Delaunay/triangulation terminology | Reference only |
| Unreal Engine 5.8.4 installed headers (`MeshVoxelFunctions.h`, `VolumeToMeshTool.h`, `MeshToVolumeTool.h`, `VolumeTextureBakeFunctions.h`) | Epic EULA (not redistributable) | Native voxel/morphology/volume API names and options | API guidance only; no engine source copied |

OpenVDB's optional UE integration was not required and not added; native Geometry Script voxel functions plus the bounded Rust evaluator cover the ARC 02 scope.

Raw clones remain under gitignored `.local/resource-vault/extracted/arc02-research/` and are not committed.
