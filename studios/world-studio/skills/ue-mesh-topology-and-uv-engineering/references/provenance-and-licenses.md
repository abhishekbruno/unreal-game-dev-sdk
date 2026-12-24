# Provenance and Licenses — `ue-mesh-topology-and-uv-engineering`

## Original SDK work

Guidance, SVG preview template and the Rust packer (`crates/sdk-geometry/src/uv.rs`) are original SDK work; no third-party code is vendored.

## Inspected references

| Resource | License verified | Knowledge extracted | Disposition |
| --- | --- | --- | --- |
| `jpcy/xatlas` (cloned `f700c7790a`) | MIT | Chart-based unwrap/pack concepts; UE also exposes XAtlas through `AutoGenerateXAtlasMeshUVs` | Reference only; no code copied |
| `zeux/meshoptimizer` (cloned `67a14bf484`) | MIT | Vertex-cache ordering and LOD concepts | Reference only; original LRU implementation |
| `HumSaw/furngen` (cloned `f3d36266aa`) | MIT | Furniture module/UV planning ideas for small prop atlases | Concept reference only |
| `EL4CTEO/blender-skills` (`blender-uv-texturing`, `blender-geometry-nodes`) | MIT (repo root verified) | DCC-side UV workflow taxonomy | Cross-skill reference; no file copied |

## Native UE headers

`MeshUVFunctions.h` and `MeshRepairFunctions.h` in `D:\UE_5.8\Engine\Plugins\Runtime\GeometryScripting\...` were inspected for public API names. Epic engine source is not redistributed.
